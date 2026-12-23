#!/usr/bin/env python3
"""Private Unix-socket service; renderer writes only to a configured FPP model."""
import argparse
import base64
import io
import json
import logging
from logging.handlers import WatchedFileHandler
import os
from pathlib import Path
import signal
import socketserver
import subprocess
import tempfile
import threading
import time

import renderer as R

LOG = logging.getLogger("now-playing")
MAX_REQUEST = 32768


def save_config(path, config):
    # Atomic replacement; no partial settings file on interruption.
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as f:
        temp = Path(f.name)
        try:
            json.dump(config, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def legacy_running():
    for service in ("fpp-now-playing-display.service", "ticker-companion.service", "fpp-now-playing.service"):
        try:
            if subprocess.run(["systemctl", "is-active", "--quiet", service], timeout=2).returncode == 0:
                return service
        except (OSError, subprocess.TimeoutExpired):
            pass
    return ""


def models(c):
    response = R.api(c["local_fpp"] + "/api/overlays/models", c["network_timeout"])
    if not isinstance(response, list):
        raise ValueError("FPP did not return a model list")
    result = []
    for item in response:
        if isinstance(item, str):
            item = R.api(c["local_fpp"] + "/api/overlays/model/" + R.quote(item,safe=""), c["network_timeout"])
        if not isinstance(item,dict):
            continue
        name = item.get("Name") or item.get("name")
        try:
            w,h = R.dimensions(item)
        except (TypeError, KeyError, ValueError):
            continue
        if isinstance(name,str) and name:
            result.append({"name":name,"width":w,"height":h})
    return result


def png_frame(frame):
    buf=io.BytesIO()
    frame.save(buf,format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class Display:
    def __init__(self,path):
        self.path=path
        self.lock=threading.RLock()
        self.stop=threading.Event()
        self.wake=threading.Event()
        self.config=R.load_config(path) if path.exists() else dict(R.DEFAULTS)
        self.revision=0
        self.status={"state":"disabled","message":"Output is disabled","title":"","artist":"","preview":None}
        self.owned=None
        self.key=None
        self.last_status={}
        self.last_source=None
        self.last_good=float("-inf")
        self.tag_key=None
        self.tags={}
        self.last_log=None
        self.base_key=None
        self.base_frame=None
        self.checked_revision=None

    def publish(self, **status):
        with self.lock:
            self.status=status
        # Only log state/error changes; no song names or IP addresses in routine logs.
        log_key=status.get("state")
        if log_key != self.last_log:
            LOG.info("Display state: %s", log_key)
            self.last_log=log_key

    def update(self, values):
        if not isinstance(values,dict):
            raise ValueError("Configuration must be a JSON object")
        with self.lock:
            c=R.validate_config(dict(self.config,**values))
            if c["enabled"] and not self.config["enabled"]:
                legacy=legacy_running()
                if legacy:
                    raise ValueError("Stop the existing "+legacy+" before enabling output.")
            save_config(self.path,c)
            self.config=c
            self.revision+=1
            self.wake.set()
            return dict(c)

    def clear_owned(self):
        if self.owned:
            c,url=self.owned
            R.clear(c,url)
            self.owned=None
            self.key=None

    def tick(self):
        with self.lock:
            c=dict(self.config)
            rev=self.revision
        if not c["enabled"]:
            self.clear_owned()
            self.publish(state="disabled",message="Output is disabled",title="",artist="",preview=None)
            return
        if self.checked_revision != rev:
            legacy=legacy_running()
            if legacy:
                self.clear_owned()
                self.publish(state="error",message="Stop the existing "+legacy+" before enabling output.",title="",artist="",preview=None)
                return
            self.checked_revision=rev
        if self.last_source != c["main_fpp"]:
            self.last_status={}
            self.last_good=float("-inf")
            self.last_source=c["main_fpp"]
            self.tag_key=None
            self.tags={}
        url=R.model_url(c,c)
        if self.owned and self.owned[1]!=url:
            self.clear_owned()
        state=R.api(url,c["network_timeout"])
        w,h=R.dimensions(state)
        offline=False
        try:
            status=R.get_status(c)
            self.last_status=status
            self.last_good=time.monotonic()
        except Exception:
            offline=True
            status=self.last_status if time.monotonic()-self.last_good<=c["offline_timeout"] else {}
        filename,is_media=R.song_filename(status,c)
        if c["metadata_mode"]=="tags" and filename and is_media and self.tag_key!=filename:
            self.tags={}
            if not offline:
                try:
                    self.tags=R.tags_from(R.api(c["main_fpp"]+"/api/media/"+R.quote(filename,safe="")+"/meta",c["network_timeout"]))
                except Exception:
                    pass
                self.tag_key=filename
        elif not filename:
            self.tags={}
            self.tag_key=None
        title,artist=R.song_lines(filename,is_media,status,c,self.tags) if filename else (c["idle_message"],"")
        fraction=R.progress_fraction(status) if filename else None
        geometry=R.bar_geometry(c,w,h,fraction)
        base_key=(rev,url,w,h,title,artist,geometry[3] if geometry else 0)
        key=(base_key,geometry)
        # A stale polling result must not be written after a settings change.
        with self.lock:
            if rev!=self.revision or self.stop.is_set():
                return
            if title or artist:
                if key!=self.key or not state.get("isActive"):
                    if self.base_key!=base_key:
                        self.base_frame=R.render_text(c,c,w,h,title,artist,idle=not filename,bar_height=geometry[3] if geometry else 0)
                        self.base_key=base_key
                    frame=R.add_bar(c,self.base_frame.copy(),geometry)
                    R.send_frame(c,url,frame)
                    self.owned=(c,url)
                    self.key=key
                    preview=png_frame(frame)
                else:
                    preview=self.status.get("preview")
            else:
                self.clear_owned()
                preview=None
        self.publish(state="offline" if offline else ("playing" if filename else "idle"),
                     message="Main FPP unreachable" if offline else ("Playing media" if filename else "Waiting for playback"),
                     title=title,artist=artist,model=c["model"],width=w,height=h,preview=preview,
                     progress=round(fraction*100) if fraction is not None else None)

    def run(self):
        try:
            while not self.stop.is_set():
                self.wake.clear()
                try:
                    self.tick()
                except Exception as exc:
                    # Avoid writing remote URLs or song names into log files.
                    self.publish(state="error",message=str(exc)[:300],title="",artist="",preview=None)
                    self.key=None
                with self.lock:
                    interval=self.config["poll_interval"] if self.config["enabled"] else 2
                self.wake.wait(interval)
        finally:
            try:
                self.clear_owned()
            except Exception:
                LOG.warning("Could not clear the display during shutdown")

    def request(self, obj):
        op=obj.get("op")
        with self.lock:
            c=dict(self.config)
        if op=="config":
            return {"config":c}
        if op=="save":
            return {"config":self.update(obj.get("config"))}
        if op=="status":
            with self.lock:
                return dict(self.status)
        if op=="models":
            return {"models":models(c)}
        if op=="fonts":
            return {"fonts":sorted(p.stem for p in R.FONT_DIR.glob("*.otf")) or ["NimbusSans-Regular","NimbusSans-Bold"]}
        if op=="check":
            test=R.validate_config(dict(c,**obj.get("config",{})))
            w,h=R.dimensions(R.api(R.model_url(test,test),test["network_timeout"]))
            spec=R.api(test["local_fpp"]+"/api/openapi.json",test["network_timeout"])
            if "put" not in spec.get("paths",{}).get("/api/overlays/model/{model}/data",{}):
                raise ValueError("FPP does not advertise the required bulk pixel API")
            R.bar_geometry(test,w,h,0.5)
            R.get_status(test)
            return {"message":f"Both APIs reachable; {test['model']} is {w} × {h}."}
        raise ValueError("Unknown operation")


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(25)
        try:
            raw=self.rfile.readline(MAX_REQUEST+1)
            if len(raw)>MAX_REQUEST or not raw.endswith(b"\n"):
                raise ValueError("Invalid request size")
            obj=json.loads(raw)
            if not isinstance(obj,dict):
                raise ValueError("Expected a JSON object")
            response=self.server.display.request(obj)
        except Exception as exc:
            response={"error":str(exc)[:300]}
        self.wfile.write(json.dumps(response,separators=(",",":")).encode()+b"\n")


class Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads=True


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--socket",type=Path,required=True)
    parser.add_argument("--log",type=Path,required=True)
    args=parser.parse_args()
    logging.basicConfig(handlers=[WatchedFileHandler(args.log)],level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    display=Display(args.data/"config.json")
    # systemd owns the parent directory; socket is accessible only to the FPP user.
    if args.socket.exists():
        args.socket.unlink()
    server=Server(str(args.socket),Handler)
    os.chmod(args.socket,0o600)
    server.display=display
    worker=threading.Thread(target=display.run,daemon=True)
    worker.start()
    server.timeout=0.5
    def stop(*_):
        display.stop.set()
        display.wake.set()
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    try:
        while not display.stop.is_set():
            server.handle_request()
    finally:
        server.server_close()
        worker.join(timeout=23)
        args.socket.unlink(missing_ok=True)


if __name__=="__main__":
    main()
