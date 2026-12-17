"""
Ortak Masaüstü Kontrol - Ana Bilgisayar (Host) Sunucusu
Python + FastAPI + WebSocket | Ekran: mss + Pillow | Kontrol: pynput

Calistirma:
    pip install -r requirements.txt
    python server.py
    -> http://0.0.0.0:8000  (ayni agdaki cihazlar: http://<host-ip>:8000)
"""

import asyncio
import io
import json
import socket
import sys
import time
import uuid
from pathlib import Path

import mss
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from PIL import Image
try:
    from pynput.keyboard import Controller as KeyboardController, Key
    from pynput.mouse import Button, Controller as MouseController
    INPUT_AVAILABLE = True
except Exception:
    INPUT_AVAILABLE = False

try:
    from aiortc import (
        RTCConfiguration,
        RTCIceServer,
        RTCPeerConnection,
        RTCSessionDescription,
    )
    RTC_AVAILABLE = True
except Exception:
    RTC_AVAILABLE = False

STUN_SERVERS = ["stun:stun.l.google.com:19302", "stun:stun1.l.google.com:19302"]
RTC_MAX_BUFFER = 2 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent


def resource_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    candidate = base / name
    if candidate.exists():
        return candidate
    return BASE_DIR / name


INDEX_HTML_PATH = resource_path("index.html")

HOST = "0.0.0.0"
PORT = 8000

TARGET_FPS = 24
MAX_FRAME_WIDTH = 1600
JPEG_QUALITY = 60
CURSOR_BROADCAST_INTERVAL = 1 / 30
SEND_TIMEOUT = 0.5

PALETTE = [
    "#e74c3c", "#3498db", "#2ecc71", "#f1c40f",
    "#9b59b6", "#e67e22", "#1abc9c", "#fd79a8",
]

SPECIAL_KEYS = {
    "enter": "enter",
    "return": "enter",
    "tab": "tab",
    "space": "space",
    "backspace": "backspace",
    "delete": "delete",
    "esc": "esc",
    "escape": "esc",
    "shift": "shift",
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "altgr": "alt_gr",
    "cmd": "cmd",
    "win": "cmd",
    "meta": "cmd",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
    "home": "home",
    "end": "end",
    "pageup": "page_up",
    "pagedown": "page_down",
    "insert": "insert",
    "capslock": "caps_lock",
    "numlock": "num_lock",
    "menu": "menu",
    "printscreen": "print_screen",
}
if INPUT_AVAILABLE:
    _PYNPUT_KEYS = {
        "enter": Key.enter, "tab": Key.tab, "space": Key.space,
        "backspace": Key.backspace, "delete": Key.delete, "esc": Key.esc,
        "shift": Key.shift, "ctrl": Key.ctrl, "alt": Key.alt,
        "alt_gr": Key.alt_gr, "cmd": Key.cmd, "up": Key.up, "down": Key.down,
        "left": Key.left, "right": Key.right, "home": Key.home, "end": Key.end,
        "page_up": Key.page_up, "page_down": Key.page_down, "insert": Key.insert,
        "caps_lock": Key.caps_lock, "num_lock": Key.num_lock, "menu": Key.menu,
        "print_screen": Key.print_screen,
    }
    for _i in range(1, 13):
        _PYNPUT_KEYS[f"f{_i}"] = getattr(Key, f"f{_i}")
    SPECIAL_KEYS = {k: _PYNPUT_KEYS[v] for k, v in SPECIAL_KEYS.items()}

if INPUT_AVAILABLE:
    mouse = MouseController()
    keyboard = KeyboardController()
else:
    mouse = None
    keyboard = None
    print("UYARI: pynput baslatilamadi (goruntusuz oturum?). Fare/klavye kontrolu devre disi.")


class Client:
    def __init__(self, ws: WebSocket, cid: str, name: str, color: str):
        self.ws = ws
        self.id = cid
        self.name = name
        self.color = color
        self.cursor_x = 0.5
        self.cursor_y = 0.5
        self.cursor_dirty = True
        self.pc = None
        self.dc = None
        self.rtc_active = False


clients: dict = {}
screen_size = {"w": 0, "h": 0}
latest_frame: bytes = b""
frame_lock = asyncio.Lock()
STATS = {"fps": 0.0}


def CLIENTS_EXPORT() -> list:
    return [
        {"name": c.name, "color": c.color}
        for c in list(clients.values())
    ]


def read_screen_geometry() -> dict:
    try:
        with mss.mss() as sct:
            mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            return {"w": int(mon["width"]), "h": int(mon["height"])}
    except Exception:
        return {"w": 1920, "h": 1080}


def encode_frame() -> bytes:
    """Ekrani yakalar, olcekler ve JPEG baytlarina cevirir. Baslik: w(4B)+h(4B)."""
    with mss.mss() as sct:
        mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
        raw = sct.grab(mon)
        img = Image.frombytes("RGB", raw.size, raw.rgb)

    if img.width > MAX_FRAME_WIDTH:
        scale = MAX_FRAME_WIDTH / img.width
        img = img.resize((MAX_FRAME_WIDTH, int(img.height * scale)), Image.BILINEAR)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=False)
    jpeg = buf.getvalue()

    header = img.width.to_bytes(4, "big") + img.height.to_bytes(4, "big")
    return header + jpeg


async def broadcast(payload: dict, exclude: WebSocket = None) -> None:
    data = json.dumps(payload)
    dead = []
    for client in list(clients.values()):
        if client.ws is exclude:
            continue
        try:
            await asyncio.wait_for(client.ws.send_text(data), timeout=SEND_TIMEOUT)
        except Exception:
            dead.append(client)
    for client in dead:
        clients.pop(client.id, None)


async def capture_loop() -> None:
    global latest_frame
    interval = 1 / TARGET_FPS
    while True:
        start = time.perf_counter()
        try:
            frame = await asyncio.to_thread(encode_frame)
            latest_frame = frame
            dead = []
            for client in list(clients.values()):
                try:
                    if client.rtc_active and client.dc is not None \
                            and client.dc.readyState == "open":
                        if client.dc.bufferedAmount > RTC_MAX_BUFFER:
                            continue
                        client.dc.send(frame)
                    else:
                        await asyncio.wait_for(client.ws.send_bytes(frame),
                                               timeout=SEND_TIMEOUT)
                except Exception:
                    dead.append(client)
            for client in dead:
                clients.pop(client.id, None)
                await broadcast({"type": "peer-left", "id": client.id})
        except Exception:
            pass
        elapsed = time.perf_counter() - start
        STATS["fps"] = 1.0 / elapsed if elapsed > 0 else 0.0
        await asyncio.sleep(max(0.0, interval - elapsed))


async def cursor_loop() -> None:
    interval = CURSOR_BROADCAST_INTERVAL
    while True:
        start = time.perf_counter()
        dirty = [c for c in list(clients.values()) if c.cursor_dirty]
        if dirty:
            payload = {
                "type": "cursors",
                "cursors": [
                    {"id": c.id, "name": c.name, "color": c.color,
                     "x": c.cursor_x, "y": c.cursor_y}
                    for c in list(clients.values())
                ],
            }
            for c in dirty:
                c.cursor_dirty = False
            await broadcast(payload)
        elapsed = time.perf_counter() - start
        await asyncio.sleep(max(0.0, interval - elapsed))


def handle_mouse(client: Client, msg: dict) -> None:
    action = msg.get("action")
    nx = min(1.0, max(0.0, float(msg.get("x", 0))))
    ny = min(1.0, max(0.0, float(msg.get("y", 0))))
    client.cursor_x = nx
    client.cursor_y = ny
    client.cursor_dirty = True

    if not INPUT_AVAILABLE or mouse is None:
        return
    abs_x = int(nx * screen_size["w"])
    abs_y = int(ny * screen_size["h"])

    if action == "move":
        return
    if action in ("click", "down", "up"):
        button = Button.right if msg.get("button") == "right" else (
            Button.middle if msg.get("button") == "middle" else Button.left
        )
        mouse.position = (abs_x, abs_y)
        if action == "click":
            mouse.press(button)
            mouse.release(button)
        elif action == "down":
            mouse.press(button)
        else:
            mouse.release(button)
    elif action == "scroll":
        steps = max(-10, min(10, int(msg.get("dy", 0))))
        mouse.position = (abs_x, abs_y)
        mouse.scroll(0, -steps)


def handle_key(msg: dict) -> None:
    if not INPUT_AVAILABLE or keyboard is None:
        return
    raw = str(msg.get("key", ""))
    if not raw:
        return
    key_l = raw.lower()
    action = msg.get("action", "press")

    if key_l in SPECIAL_KEYS:
        key = SPECIAL_KEYS[key_l]
        if action == "down":
            keyboard.press(key)
        elif action == "up":
            keyboard.release(key)
        else:
            keyboard.tap(key)
        return

    if len(raw) == 1:
        if action == "down":
            keyboard.press(raw)
        elif action == "up":
            keyboard.release(raw)
        else:
            keyboard.tap(raw)


def validate_color(color: str) -> str:
    if isinstance(color, str) and len(color) == 7 and color.startswith("#"):
        try:
            int(color[1:], 16)
            return color.lower()
        except ValueError:
            pass
    return PALETTE[len(clients) % len(PALETTE)]


app = FastAPI(title="Ortak Masaustu Kontrol")


def reset_rtc(client: Client) -> None:
    client.rtc_active = False
    client.dc = None
    client.pc = None


async def handle_rtc(client: Client, msg: dict) -> None:
    if not RTC_AVAILABLE:
        await client.ws.send_text(json.dumps({"type": "rtc-unavailable"}))
        return

    if msg.get("type") == "rtc-request":
        if client.pc is not None:
            return
        try:
            pc = RTCPeerConnection(RTCConfiguration(
                iceServers=[RTCIceServer(urls=STUN_SERVERS)]))
            dc = pc.createDataChannel("frames", ordered=False, maxRetransmits=0)
            client.dc = dc

            @dc.on("open")
            def on_open():
                client.rtc_active = True

            @dc.on("close")
            def on_close():
                client.rtc_active = False

            @pc.on("connectionstatechange")
            async def on_state():
                if pc.connectionState in ("failed", "closed"):
                    client.rtc_active = False

            offer = await pc.createOffer()
            await pc.setLocalDescription(offer)
            client.pc = pc
            await client.ws.send_text(json.dumps({
                "type": "rtc-offer",
                "sdp": pc.localDescription.sdp,
            }))
        except Exception:
            reset_rtc(client)
            await client.ws.send_text(json.dumps({"type": "rtc-unavailable"}))
        return

    if msg.get("type") == "rtc-answer" and client.pc is not None:
        try:
            desc = RTCSessionDescription(sdp=msg.get("sdp", ""), type="answer")
            await client.pc.setRemoteDescription(desc)
        except Exception:
            reset_rtc(client)


async def close_rtc(client: Client) -> None:
    pc, client.pc = client.pc, None
    client.rtc_active = False
    client.dc = None
    if pc is not None:
        try:
            await pc.close()
        except Exception:
            pass


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    client = None
    try:
        hello_raw = await ws.receive_text()
        hello = json.loads(hello_raw)
        if hello.get("type") != "hello":
            await ws.close(code=4000)
            return

        name = str(hello.get("name", "")).strip()[:24] or "Misafir"
        color = validate_color(hello.get("color"))
        client = Client(ws, uuid.uuid4().hex[:8], name, color)
        clients[client.id] = client

        peers = [
            {"id": c.id, "name": c.name, "color": c.color}
            for c in clients.values() if c.id != client.id
        ]
        await ws.send_text(json.dumps({
            "type": "welcome",
            "id": client.id,
            "color": client.color,
            "screen": screen_size,
            "rtc": RTC_AVAILABLE,
            "peers": peers,
        }))
        await broadcast({"type": "peer-joined",
                         "peer": {"id": client.id, "name": client.name,
                                  "color": client.color}}, exclude=ws)

        while True:
            data = await ws.receive()
            if data.get("type") == "websocket.disconnect":
                break
            if "text" not in data:
                continue
            try:
                msg = json.loads(data["text"])
            except (json.JSONDecodeError, TypeError):
                continue

            mtype = msg.get("type")
            if mtype == "mouse":
                handle_mouse(client, msg)
            elif mtype == "key":
                await asyncio.to_thread(handle_key, msg)
            elif mtype in ("rtc-request", "rtc-answer"):
                await handle_rtc(client, msg)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await close_rtc(client)
        if client and clients.get(client.id) is client:
            clients.pop(client.id, None)
            await broadcast({"type": "peer-left", "id": client.id})


@app.on_event("startup")
async def startup() -> None:
    global screen_size
    screen_size = await asyncio.to_thread(read_screen_geometry)
    asyncio.create_task(capture_loop())
    asyncio.create_task(cursor_loop())


@app.get("/")
async def index() -> HTMLResponse:
    return HTMLResponse(INDEX_HTML_PATH.read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "clients": len(clients), "screen": screen_size}


def run_console() -> None:
    import uvicorn

    ips = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ips.append(s.getsockname()[0])
    except Exception:
        pass
    print("=" * 52)
    print("  Ortak Kontrol sunucusu basladi (konsol modu)")
    print("  Bu bilgisayarda : http://localhost:8000")
    for ip in ips:
        print(f"  Ayni agdaki cihazlar: http://{ip}:8000")
    print("=" * 52)
    uvicorn.run(app, host=HOST, port=PORT)


if __name__ == "__main__":
    if "--no-gui" in sys.argv:
        run_console()
    else:
        try:
            import gui
            gui.run()
        except Exception as exc:
            print(f"GUI baslatilamadi ({exc}); konsol moduna geciliyor.")
            run_console()
