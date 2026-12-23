#!/usr/bin/env python3
"""Rendering and FPP client for the Now Playing Display plugin."""
import json
import logging
import math
import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageColor, ImageDraw, ImageFont

LOG = logging.getLogger("ticker")
FONT_DIR = Path("/usr/share/fonts/opentype/urw-base35")
DEFAULT_FONT = FONT_DIR / "NimbusSans-Bold.otf"
NARROW_FONT = FONT_DIR / "NimbusSansNarrow-Bold.otf"
FALLBACK_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

DEFAULTS = {
    "main_fpp": "", "local_fpp": "http://localhost", "model": "Ticker",
    "idle_message": "Welcome to our light show!", "enabled": False,
    "font": "NimbusSans-Regular", "color": "#ffffff", "artist_color": None,
    "allow_condensed_font": True, "metadata_mode": "filename",
    "filename_order": "title_artist", "show_animations": False,
    "poll_interval": 2, "network_timeout": 3, "offline_timeout": 10,
    "progress_enabled": True, "progress_height": 1, "progress_margin": 2,
    "progress_color": "#009aff", "progress_track_color": "#111111",
    "layout": "two", "auto_size": True, "title_size": 18, "artist_size": 13,
}


def validate_config(supplied):
    if not isinstance(supplied, dict):
        raise ValueError("Config must be a JSON object.")
    unknown = set(supplied) - set(DEFAULTS)
    if unknown:
        raise ValueError("Unknown config keys: " + ", ".join(sorted(unknown)))
    c = dict(DEFAULTS, **supplied)
    for key in ("main_fpp", "local_fpp"):
        if key == "main_fpp" and c[key] == "":
            if c["enabled"]:
                raise ValueError("Enter the remote FPP address before enabling output")
            continue
        url = str(c[key]).rstrip("/")
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password or parts.path or parts.query or parts.fragment:
            raise ValueError(f"{key} must be a base HTTP(S) URL without credentials or path")
        c[key] = url
    for key, choices in {
        "layout": ("two", "title", "single"),
        "metadata_mode": ("filename", "tags"),
        "filename_order": ("title_artist", "artist_title"),
    }.items():
        if c[key] not in choices:
            raise ValueError(f"Invalid {key}: choose from {choices}")
    for key in ("poll_interval", "network_timeout", "offline_timeout"):
        c[key] = float(c[key])
        if not math.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f"{key} must be positive")
    for key in ("progress_height", "progress_margin"):
        if type(c[key]) is not int or c[key] < 0:
            raise ValueError(f"{key} must be a nonnegative integer")
    for key in ("enabled", "show_animations", "allow_condensed_font", "progress_enabled", "auto_size"):
        if type(c[key]) is not bool:
            raise ValueError(f"{key} must be true or false")
    for key in ("color", "progress_color", "progress_track_color"):
        ImageColor.getrgb(c[key])
    if c["artist_color"] is not None:
        ImageColor.getrgb(c["artist_color"])
    for key in ("model", "font", "idle_message"):
        if not isinstance(c[key], str):
            raise ValueError(f"{key} must be a string")
    if not c["model"].strip():
        raise ValueError("model must not be empty")
    if c["local_fpp"] != "http://localhost":
        raise ValueError("Local FPP must be localhost")
    if not 0.5 <= c["poll_interval"] <= 60 or c["network_timeout"] > 10 or c["offline_timeout"] > 300:
        raise ValueError("Polling or timeout value outside supported range")
    for key in ("title_size", "artist_size"):
        if type(c[key]) is not int or not 4 <= c[key] <= 128:
            raise ValueError(f"{key} must be 4–128")
    if len(c["idle_message"]) > 500 or len(c["model"]) > 200 or len(c["font"]) > 200:
        raise ValueError("Text is too long")
    for key in ("color","progress_color","progress_track_color","artist_color"):
        if c[key] is not None and (not isinstance(c[key],str) or len(c[key]) != 7 or not c[key].startswith("#")):
            raise ValueError("Colors must be #RRGGBB")
    if c["progress_height"] > 16 or c["progress_margin"] > 64:
        raise ValueError("Progress bar height or margin is too large")
    return c


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return validate_config(json.load(f))


def api(url, timeout=3, method="GET", payload=None, raw=None):
    headers = {}
    body = raw
    if raw is not None:
        headers["Content-Type"] = "application/octet-stream"
    elif payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    with urlopen(Request(url, data=body, headers=headers, method=method), timeout=timeout) as response:
        result = response.read()
    result = json.loads(result) if result else {}
    if isinstance(result, dict) and (result.get("error") or str(result.get("Status", "")).lower() == "error"):
        raise RuntimeError(result.get("error") or result.get("Message") or "FPP API error")
    return result


def model_url(c, settings):
    return c["local_fpp"] + "/api/overlays/model/" + quote(settings["model"], safe="")


def dimensions(state):
    w, h = int(state["width"]), int(state["height"])
    if not (16 <= w <= 4096 and 16 <= h <= 512 and w*h <= 262144):
        raise ValueError(f"Unsupported matrix dimensions: {w}x{h}")
    if state.get("ChannelCountPerNode", 3) != 3:
        raise ValueError("An RGB (3 channels per pixel) overlay model is required")
    return w, h


def get_status(c):
    if not c["main_fpp"]:
        raise ValueError("Enter the remote FPP address before testing the connection")
    return api(c["main_fpp"] + "/api/fppd/status", c["network_timeout"])


def clean(value):
    return " ".join(str(value or "").split())


def song_filename(status, c):
    if status.get("status") != 1:
        return "", False
    media = status.get("current_song") or ""
    filename = media or (status.get("current_sequence") if c["show_animations"] else "")
    if not filename or filename == "Global Pause":
        return "", False
    return os.path.basename(unquote(filename)), bool(media)


def tags_from(value):
    if not isinstance(value, dict):
        return {}
    if isinstance(value.get("format"), dict):
        value = value["format"].get("tags", value)
    elif isinstance(value.get("tags"), dict):
        value = value["tags"]
    return {str(k).lower(): clean(v) for k, v in value.items() if isinstance(v, str)}


def song_lines(filename, is_media, status, c, file_tags=None):
    stem = clean(os.path.splitext(filename)[0])
    if not is_media:
        return stem, ""
    if c["metadata_mode"] == "tags":
        merged = tags_from(status.get("mediameta"))
        merged.update({k:v for k,v in (file_tags or {}).items() if v})
        if merged.get("title"):
            return merged["title"], merged.get("artist", "")
    if " - " in stem:
        first, second = stem.rsplit(" - ", 1) if c["filename_order"] == "title_artist" else stem.split(" - ", 1)
        return (first, second) if c["filename_order"] == "title_artist" else (second, first)
    return stem, ""


def progress_fraction(status):
    try:
        elapsed = float(status.get("seconds_elapsed", status.get("seconds_played")))
        remaining = float(status["seconds_remaining"])
    except (KeyError, ValueError, TypeError):
        return None
    if not all(math.isfinite(v) and v >= 0 for v in (elapsed, remaining)) or elapsed + remaining <= 0:
        return None
    return elapsed / (elapsed + remaining)


def bar_geometry(c, w, h, fraction):
    margin, height = c["progress_margin"], c["progress_height"]
    if fraction is None or not c["progress_enabled"] or height == 0:
        return None
    if height >= h - 10 or 2*margin >= w:
        raise ValueError("Progress bar is too large for this matrix")
    width = w - 2*margin
    return margin, h-height, width, height, max(0, min(width, int(width*fraction)))


def font_path(name):
    for suffix in (".otf", ".ttf", ""):
        candidate = FONT_DIR / (os.path.basename(name) + suffix)
        if candidate.is_file():
            return str(candidate)
    for candidate in (DEFAULT_FONT, FALLBACK_FONT):
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError("No suitable font: install fonts-urw-base35 or fonts-dejavu-core")


@lru_cache(maxsize=128)
def font_at(path, size):
    return ImageFont.truetype(path, size)


def bounds(text, font):
    left, top, right, bottom = font.getbbox(text)
    return right-left, bottom-top


def fit(text, font, w, h, max_size, condensed):
    paths = [font]
    if condensed and NARROW_FONT.is_file() and str(NARROW_FONT) not in paths:
        paths.append(str(NARROW_FONT))
    # Allow smaller characters for a 16px-high display, without drawing out of bounds.
    minimum = min(8, max(4, h), max_size)
    maximum = max(minimum, min(max_size, 2*h))
    for size in range(maximum, minimum-1, -1):
        for path in paths:
            f = font_at(path, size)
            a,b = bounds(text, f)
            if a <= w and b <= h:
                return text, f
    for size in range(minimum, 3, -1):
        f = font_at(paths[-1], size)
        shortened = text
        while shortened and not (bounds(shortened+"...", f)[0] <= w and bounds(shortened+"...", f)[1] <= h):
            shortened = shortened[:-1]
        if shortened:
            return shortened+"...", f
        if all(a <= b for a,b in zip(bounds("...",f),(w,h))):
            return "...", f
    return "", font_at(paths[-1], 4)


def draw_line(draw, text, font, color, w, top, h, max_size, condensed):
    if not text or h < 4:
        return
    text = clean(text)
    text, f = fit(text, font, max(1,w-4), max(1,h-2), max_size, condensed)
    l,t,r,b = f.getbbox(text)
    draw.text(((w-r+l)//2-l, top+(h-b+t)//2-t), text, font=f, fill=color)


def balanced(message, font, size):
    if "\n" in message:
        first, rest = message.split("\n", 1)
        return clean(first), clean(rest)
    words = message.split()
    if len(words) < 2:
        return message, ""
    f = font_at(font, size)
    def score(pair):
        a,b = (bounds(value,f)[0] for value in pair)
        return max(a,b)+abs(a-b)*0.15
    return min(((" ".join(words[:i]), " ".join(words[i:])) for i in range(1,len(words))), key=score)


def render_text(c, settings, w, h, title, artist="", idle=False, bar_height=0):
    image = Image.new("RGB",(w,h),"black")
    draw = ImageDraw.Draw(image)
    font = font_path(settings["font"])
    color = settings["color"]
    text_h = h-bar_height
    scale = lambda size: max(4, round(size*h/32)) if c["auto_size"] else (c["artist_size"] if size == 14 else c["title_size"])
    condensed = c["allow_condensed_font"]
    if not idle:
        if c["layout"] == "title":
            artist = ""
        elif c["layout"] == "single" and artist:
            title, artist = title + " - " + artist, ""
    if artist:
        top = min(text_h-4, max(4, round(text_h*0.56)))
        draw_line(draw,title,font,color,w,0,top,scale(21),condensed)
        draw_line(draw,artist,font,c["artist_color"] or color,w,top,text_h-top,scale(14),condensed)
    elif title:
        if "\n" in title or (c["layout"] != "single" or idle) and bounds(title,font_at(font,scale(15)))[0] > w-4:
            a,b = balanced(title,font,scale(15))
        else:
            a,b = title,""
        if b:
            top = text_h//2
            draw_line(draw,a,font,color,w,0,top,scale(19),condensed)
            draw_line(draw,b,font,color,w,top,text_h-top,scale(19),condensed)
        else:
            draw_line(draw,a,font,color,w,0,text_h,scale(21),condensed)
    return image


def add_bar(c, image, geometry):
    if geometry is not None:
        x,y,w,h,filled = geometry
        draw = ImageDraw.Draw(image)
        draw.rectangle((x,y,x+w-1,y+h-1), fill=c["progress_track_color"])
        if filled:
            draw.rectangle((x,y,x+filled-1,y+h-1), fill=c["progress_color"])
    return image


def send_frame(c, url, frame):
    w,h = frame.size
    params = urlencode({"w":w,"h":h,"fmt":"rgb","blend":"opaque","autoEnable":"Enabled","stopEffect":"true"})
    return api(url+"/data?"+params,c["network_timeout"],method="PUT",raw=frame.tobytes())


def clear(c, url):
    api(url+"/state",c["network_timeout"],method="PUT",payload={"State":0})

