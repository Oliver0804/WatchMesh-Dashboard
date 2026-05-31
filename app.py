"""
WatchMesh Dashboard — Galaxy Watch vitals over Meshtastic.

Connects to a local Meshtastic node over USB serial, listens for sw_watch
vitals that the firmware (SwWatchScanModule) forwards on the WatchData channel,
and streams them to a web UI (Leaflet map + Chart.js HR chart) over WebSocket.

Watch vitals text format (emitted by the firmware module):
    <hex-id> hr=<bpm> spo2=<pct> <lat>,<lon> ~<acc>m
e.g.
    03414b3898f70724 hr=74 spo2=0 24.986043,121.507318 ~20m

Usage:
  python app.py                          # start server, pick the port in the UI
  python app.py --port /dev/ttyACM0      # auto-connect on startup (headless/Docker)
  python app.py --listen-port 8080
"""
import argparse
import asyncio
import json
import os
import re
import threading
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path

import serial.tools.list_ports
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import meshtastic
import meshtastic.serial_interface
from pubsub import pub

# -----------------------------------------------------------
# Config
# -----------------------------------------------------------
MAX_HISTORY = 300
CHANNEL_NAME = "WatchData"

app = FastAPI()
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

# -----------------------------------------------------------
# Shared state
# -----------------------------------------------------------
devices: dict[str, dict] = {}
hr_history: dict[str, deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY))
connected_ws: list[WebSocket] = []

# Connection state (key names kept compatible with the front-end's serial UI).
conn_state = {
    'port': None,
    'connected': False,
    'mode': 'disconnected',  # disconnected | meshtastic
    'error': None,
    'channel': CHANNEL_NAME,
}
iface = None  # meshtastic.serial_interface.SerialInterface
iface_lock = threading.Lock()
packet_queue: "asyncio.Queue | None" = None
event_loop: "asyncio.AbstractEventLoop | None" = None

# -----------------------------------------------------------
# Watch vitals text parser
#   <8..16 hex id> hr=NN spo2=NN <lat>,<lon> ~NNm
# -----------------------------------------------------------
WATCH_RE = re.compile(
    r'([0-9a-fA-F]{8,16})\s+hr=(-?\d+)\s+spo2=(\d+)\s+(-?\d+\.?\d*),(-?\d+\.?\d*)\s+~(\d+)m'
)


def parse_watch_text(text: str) -> "dict | None":
    m = WATCH_RE.search(text or '')
    if not m:
        return None
    full_id, hr, spo2, lat, lon, acc = m.groups()
    return {
        'device_id': full_id[:8].lower(),  # short id, matches firmware screen/log
        'full_id': full_id.lower(),
        'hr': int(hr),
        'spo2': int(spo2),
        'lat': float(lat),
        'lon': float(lon),
        'acc': int(acc),
    }


# -----------------------------------------------------------
# Broadcast helpers
# -----------------------------------------------------------
async def broadcast(msg: dict):
    data = json.dumps(msg)
    dead = []
    for ws in connected_ws:
        try:
            await ws.send_text(data)
        except Exception:
            dead.append(ws)
    for ws in dead:
        connected_ws.remove(ws)


async def broadcast_conn_state():
    await broadcast({'type': 'serial_state', **conn_state})


# -----------------------------------------------------------
# Meshtastic callbacks (run in the meshtastic reader thread)
# -----------------------------------------------------------
def on_receive(packet, interface):  # noqa: ANN001
    try:
        dec = packet.get('decoded', {}) if isinstance(packet, dict) else {}
        text = dec.get('text')
        if not text:
            return
        pkt = parse_watch_text(text)
        if pkt and packet_queue is not None and event_loop is not None:
            event_loop.call_soon_threadsafe(packet_queue.put_nowait, pkt)
    except Exception as e:  # never let a bad packet kill the reader
        print(f"[Mesh] on_receive error: {e}")


def on_connection(interface, topic=pub.AUTO_TOPIC):  # noqa: ANN001
    conn_state['connected'] = True
    conn_state['error'] = None
    print("[Mesh] connection established")
    if event_loop is not None:
        asyncio.run_coroutine_threadsafe(broadcast_conn_state(), event_loop)


# -----------------------------------------------------------
# Connection management
# -----------------------------------------------------------
def _close_iface():
    global iface
    with iface_lock:
        if iface is not None:
            try:
                iface.close()
            except Exception:
                pass
            iface = None


def stop_current_source():
    _close_iface()
    conn_state['connected'] = False
    conn_state['mode'] = 'disconnected'
    conn_state['error'] = None


def start_meshtastic(port: "str | None"):
    """Blocking — open the serial node. Run inside an executor."""
    global iface
    stop_current_source()
    conn_state['port'] = port
    conn_state['mode'] = 'meshtastic'
    try:
        with iface_lock:
            iface = meshtastic.serial_interface.SerialInterface(devPath=port)
        conn_state['connected'] = True
        conn_state['error'] = None
        print(f"[Mesh] opened {port or '(auto)'}")
    except Exception as e:
        conn_state['connected'] = False
        conn_state['error'] = str(e)
        conn_state['mode'] = 'disconnected'
        print(f"[Mesh] cannot open {port}: {e}")


# -----------------------------------------------------------
# Async consumer
# -----------------------------------------------------------
async def packet_consumer():
    while True:
        pkt = await packet_queue.get()
        did = pkt['device_id']
        now = datetime.now().strftime('%H:%M:%S')
        devices[did] = {**pkt, 'last_seen': now}
        hr_history[did].append({'time': now, 'hr': pkt['hr'], 'spo2': pkt['spo2']})
        await broadcast({
            'type': 'update',
            'device_id': did,
            'data': pkt,
            'time': now,
            'history': list(hr_history[did]),
        })


# -----------------------------------------------------------
# Routes
# -----------------------------------------------------------
@app.get("/")
async def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/api/ports")
async def list_ports():
    ports = serial.tools.list_ports.comports()
    return {
        'ports': [
            {'device': p.device, 'description': p.description, 'hwid': p.hwid}
            for p in sorted(ports, key=lambda x: x.device)
        ],
    }


@app.get("/api/serial/state")
async def get_state():
    return conn_state


@app.post("/api/serial/connect")
async def connect(body: dict):
    port = body.get('port')
    if not port:
        return {'ok': False, 'error': 'No port specified'}
    await asyncio.get_event_loop().run_in_executor(None, start_meshtastic, port)
    await broadcast_conn_state()
    return {'ok': conn_state['connected'], **conn_state}


@app.post("/api/serial/disconnect")
async def disconnect():
    stop_current_source()
    await broadcast_conn_state()
    return {'ok': True, **conn_state}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    connected_ws.append(ws)
    await ws.send_text(json.dumps({'type': 'serial_state', **conn_state}))
    for did, data in devices.items():
        await ws.send_text(json.dumps({
            'type': 'update', 'device_id': did, 'data': data,
            'time': data.get('last_seen', ''), 'history': list(hr_history[did]),
        }))
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        if ws in connected_ws:
            connected_ws.remove(ws)


# -----------------------------------------------------------
# Startup
# -----------------------------------------------------------
@app.on_event("startup")
async def startup():
    global packet_queue, event_loop
    event_loop = asyncio.get_event_loop()
    packet_queue = asyncio.Queue()
    asyncio.create_task(packet_consumer())
    pub.subscribe(on_receive, "meshtastic.receive.text")
    pub.subscribe(on_connection, "meshtastic.connection.established")
    auto_port = os.environ.get('WATCHMESH_PORT')
    if auto_port:
        print(f"[App] auto-connecting to {auto_port}")
        event_loop.run_in_executor(None, start_meshtastic, auto_port)
    print(f"[App] Ready — listening for '{CHANNEL_NAME}' watch vitals")


# -----------------------------------------------------------
# Entry
# -----------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description='WatchMesh Dashboard')
    ap.add_argument('--host', default='0.0.0.0')
    ap.add_argument('--listen-port', type=int, default=8080)
    ap.add_argument('--port', default=None,
                    help='Meshtastic serial port to auto-connect on startup (e.g. /dev/ttyACM0)')
    args = ap.parse_args()
    if args.port:
        os.environ['WATCHMESH_PORT'] = args.port
    print(f"[App] http://{args.host}:{args.listen_port}")
    uvicorn.run(app, host=args.host, port=args.listen_port, log_level="warning",
                ws_ping_interval=30, ws_ping_timeout=120)


if __name__ == "__main__":
    main()
