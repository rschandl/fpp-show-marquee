import base64
import io
import json
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch

from PIL import Image
import renderer as R
import daemon as D

SONG = {"status": 1, "current_song": "Carol of the Bells - Capital Kings.mp3",
        "current_sequence": "Carol of the Bells - Capital Kings.fseq",
        "seconds_elapsed": "60", "seconds_remaining": "120"}
MODEL = {"Name": "Ticker", "width": 128, "height": 32,
         "ChannelCountPerNode": 3, "isActive": 1}

class RenderTests(unittest.TestCase):
    def test_default_source_and_colors(self):
        c = R.validate_config({})
        self.assertEqual(c["main_fpp"], "")
        self.assertEqual(c["local_fpp"], "http://localhost")
        self.assertEqual(c["color"], "#ffffff")
        with self.assertRaisesRegex(ValueError, "remote FPP address"):
            R.validate_config({"enabled": True})
        with self.assertRaisesRegex(ValueError, "remote FPP address"):
            R.get_status(c)
        self.assertEqual(R.validate_config({"enabled": True, "main_fpp": "http://localhost"})["main_fpp"], "http://localhost")
        self.assertEqual(R.validate_config({"enabled": True, "main_fpp": "http://192.0.2.1", "color": "#d6f2ff"})["color"], "#d6f2ff")

    def test_rgb_payload(self):
        c = R.validate_config({})
        f = Image.new("RGB", (3,1))
        f.putdata([(255,0,0),(0,255,0),(0,0,255)])
        with patch("renderer.api") as api:
            R.send_frame(c, "http://localhost/api/overlays/model/Ticker", f)
            self.assertIn("fmt=rgb", api.call_args.args[0])
            self.assertEqual(api.call_args.kwargs["raw"], bytes([255,0,0,0,255,0,0,0,255]))

    def test_plugin_identity(self):
        root = Path(__file__).resolve().parent.parent
        info = json.loads((root / "pluginInfo.json").read_text())
        name = "fpp-show-marquee"
        self.assertEqual(info["repoName"], name)
        self.assertEqual(info["name"], "ShowMarquee")
        for field in ("homeURL", "srcURL", "bugURL", "documentation"):
            self.assertIn("/rschandl/" + name, info[field])
        for path, expected in [
            ("api.php", "getEndpointsfppshowmarquee"),
            ("api.php", "/run/" + name + "/control.sock"),
            ("js/display.js", "/api/plugin/" + name + "/"),
            ("menu.inc", "plugin=" + name),
            ("scripts/fpp_install.sh", "NAME=" + name),
            ("scripts/fpp_uninstall.sh", "NAME=" + name),
        ]:
            self.assertIn(expected, (root / path).read_text())

    def test_filename(self):
        c = R.validate_config({})
        filename, media = R.song_filename(SONG,c)
        self.assertEqual(R.song_lines(filename,media,{"mediameta":{"title":"Messy"}},c),
                         ("Carol of the Bells","Capital Kings"))
        self.assertEqual(R.song_filename({"status":0},c),("",False))
        self.assertEqual(R.song_filename({"status":1,"current_sequence":"Animation.fseq"},c),("",False))
        self.assertEqual(R.song_filename({"status":1,"current_sequence":"Animation.fseq"},dict(c,show_animations=True)),("Animation.fseq",False))

    def test_tags_and_order(self):
        c = R.validate_config({"metadata_mode":"tags","filename_order":"artist_title"})
        self.assertEqual(R.song_lines("Artist - A Song.mp3",True,{},c),("A Song","Artist"))
        self.assertEqual(R.song_lines("Artist - A Song.mp3",True,{},c,{"title":"Tag","artist":"Artist"}),("Tag","Artist"))

    def test_dimensions_and_bar(self):
        c = R.validate_config({})
        self.assertEqual(R.dimensions(MODEL),(128,32))
        g = R.bar_geometry(c,128,32,R.progress_fraction(SONG))
        self.assertEqual(g,(2,31,124,1,41))
        f=R.render_text(c,c,128,32,"Carol of the Bells","Capital Kings",bar_height=1)
        self.assertEqual(f.size,(128,32))
        self.assertTrue(f.getbbox())
        self.assertEqual(f.crop((0,31,128,32)).getbbox(),None)
        R.add_bar(c,f,g)
        self.assertEqual(f.getpixel((2,31)),(0,154,255))
        self.assertEqual(f.getpixel((43,31)),(17,17,17))
        self.assertEqual(f.getpixel((0,31)),(0,0,0))

    def test_small_and_long(self):
        c=R.validate_config({"auto_size":False,"title_size":5,"artist_size":5})
        for w,h in [(16,16),(64,32),(128,32),(256,64)]:
            f=R.render_text(c,c,w,h,"Really long title "*20,"Long artist "*20)
            self.assertEqual(f.size,(w,h))
        with self.assertRaises(ValueError): R.validate_config({"local_fpp":"http://remote"})
        with self.assertRaises(ValueError): R.validate_config({"poll_interval":0})
        with self.assertRaises(ValueError): R.validate_config({"enabled":"false"})

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d=D.Display(Path(self.tmp.name)/"config.json")
        self.legacy=patch("daemon.legacy_running",return_value="")
        self.legacy.start()
        self.addCleanup(self.legacy.stop)

    def test_disabled_and_config(self):
        with patch("renderer.api") as api:
            self.d.tick()
            api.assert_not_called()
        self.assertFalse(self.d.request({"op":"config"})["config"]["enabled"])
        self.d.update({"main_fpp":"http://192.0.2.1","idle_message":"Hello"})
        self.assertEqual(D.Display(self.d.path).config["idle_message"],"Hello")
        with self.assertRaises(ValueError): self.d.update({"poll_interval":0})
        self.assertEqual(D.Display(self.d.path).config["idle_message"],"Hello")

    def test_conflict(self):
        with patch("daemon.legacy_running",return_value="fpp-now-playing-display.service"):
            with self.assertRaises(ValueError): self.d.update({"enabled":True,"main_fpp":"http://localhost"})
        self.assertFalse(self.d.config["enabled"])

    def test_play_idle_and_disable(self):
        self.d.update({"enabled":True,"main_fpp":"http://192.0.2.1"})
        with patch("renderer.api",return_value=MODEL), patch("renderer.get_status",return_value=SONG) as get, patch("renderer.send_frame") as send, patch("renderer.clear") as clear:
            self.d.tick()
            self.assertEqual(self.d.status["title"],"Carol of the Bells")
            self.assertEqual(self.d.status["artist"],"Capital Kings")
            self.assertEqual(self.d.status["progress"],33)
            image=Image.open(io.BytesIO(base64.b64decode(self.d.status["preview"])))
            self.assertEqual(image.size,(128,32))
            self.d.tick()
            self.assertEqual(send.call_count,1)
            get.return_value={"status":0}
            self.d.tick()
            self.assertEqual(self.d.status["state"],"idle")
            self.assertEqual(send.call_count,2)
            self.d.update({"enabled":False})
            self.d.tick()
            clear.assert_called_once()
            self.assertEqual(self.d.status["state"],"disabled")

    def test_offline(self):
        self.d.update({"enabled":True,"main_fpp":"http://localhost"})
        with patch("renderer.api",return_value=MODEL),patch("renderer.get_status",return_value=SONG) as get,patch("renderer.send_frame"):
            self.d.tick()
            get.side_effect=TimeoutError()
            self.d.tick()
            self.assertEqual(self.d.status["state"],"offline")
            self.assertEqual(self.d.status["title"],"Carol of the Bells")
            self.d.last_good=float("-inf")
            self.d.tick()
            self.assertEqual(self.d.status["title"],self.d.config["idle_message"])

    def test_socket(self):
        path=str(Path(self.tmp.name)/"socket")
        try:
            server = D.Server(path,D.Handler)
        except PermissionError as exc:
            self.skipTest("Environment does not permit Unix sockets: "+str(exc))
        with server:
            server.display=self.d
            t=threading.Thread(target=server.handle_request)
            t.start()
            with socket.socket(socket.AF_UNIX) as client:
                client.connect(path)
                client.sendall(b'{"op":"config"}\n')
                result=json.load(client.makefile("r"))
                self.assertFalse(result["config"]["enabled"])
            t.join(3)

if __name__=="__main__":
    unittest.main()
