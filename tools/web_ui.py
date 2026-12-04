#!/usr/bin/env python3
"""
Local web interface for the SPD Reader/Writer (RP2040).

Usage:
  .venv/bin/python tools/web_ui.py            -> http://127.0.0.1:8765
  .venv/bin/python tools/web_ui.py --port 9000

The server listens on 127.0.0.1 only (not reachable from the network).
Messages are translated per request: the UI sends its language in the
X-Lang header (or ?lang=), see tools/i18n.py.
"""
import argparse
import base64
import json
import os
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import serial.tools.list_ports

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import DEFAULT_LANG, LANGS, Msg, norm_lang, t  # noqa: E402
import pmic  # noqa: E402
from spd_decode import decode  # noqa: E402
from spd_tool import SpdError, SpdRw  # noqa: E402

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
# Hub registers shown in the UI (names are translated in the browser)
HUB_REGS = [0x00, 0x01, 0x0B, 0x0C, 0x0D, 0x12, 0x30, 0x34]
# Log entries that change the connection state (the UI refreshes its status)
STATUS_KEYS = {"connected", "disconnected", "conn_lost"}


class Log:
    """Ring buffer of log entries stored as message keys, rendered per language."""

    def __init__(self, size=2000):
        self.items = deque(maxlen=size)
        self.next_id = 1
        self.lock = threading.Lock()

    def add(self, level, key, **params):
        with self.lock:
            item = {"id": self.next_id, "t": time.strftime("%H:%M:%S"),
                    "level": level, "key": key, "params": params}
            self.next_id += 1
            self.items.append(item)
        print(f"[{item['t']}] {level:5s} {t(key, DEFAULT_LANG, **params)}", flush=True)

    def since(self, last_id, lang):
        with self.lock:
            items = [i for i in self.items if i["id"] > last_id]
        return [{"id": i["id"], "t": i["t"], "level": i["level"],
                 "status": i["key"] in STATUS_KEYS,
                 "msg": t(i["key"], lang, **i["params"])} for i in items]


log = Log()


class Device:
    """A single connection to the Pico, shared by all requests."""

    def __init__(self):
        self.dev = None
        self.port = None
        self.lock = threading.Lock()
        self.verbose = True

    def on_io(self, direction, data):
        if direction == "ALERT":
            ch = data.decode("latin1")
            log.add("ALERT", "alert_" + ch)
        elif self.verbose:
            log.add(direction, "raw", msg=data.hex(" ") if len(data) <= 40
                    else f"{data[:40].hex(' ')} ... ({len(data)} B)")

    def connect(self, port):
        with self.lock:
            if self.dev:
                self.dev.close()
                self.dev = None
            log.add("INFO", "connecting", port=port)
            self.dev = SpdRw(port, on_io=self.on_io)
            self.port = port
            log.add("OK", "connected", port=port, fw=self.dev.version())

    def disconnect(self):
        with self.lock:
            if self.dev:
                self.dev.close()
                log.add("INFO", "disconnected", port=self.port)
            self.dev, self.port = None, None

    def run(self, fn):
        with self.lock:
            if not self.dev:
                raise Msg("err_not_connected")
            try:
                return fn(self.dev)
            except Msg:
                raise
            except (OSError, serial.SerialException) as e:
                # Pico unplugged - release the port
                log.add("ERROR", "conn_lost", err=str(e))
                try:
                    self.dev.close()
                except Exception:
                    pass
                self.dev, self.port = None, None
                raise Msg("err_conn_lost")

    def first_addr(self, d):
        addrs = d.scan()
        if not addrs:
            raise Msg("err_no_spd")
        return addrs[0]


device = Device()


# -= API actions: fn(body, lang) -> dict =-

def api_status(_, __):
    return {"connected": device.dev is not None, "port": device.port,
            "verbose": device.verbose}


def api_langs(_, __):
    return {"langs": LANGS, "default": DEFAULT_LANG}


def api_ports(_, __):
    ports = []
    for p in serial.tools.list_ports.comports():
        if "Bluetooth" in p.device or "debug-console" in p.device:
            continue
        ports.append({"device": p.device, "desc": p.description,
                      "pico": p.vid == 0x2E8A})
    ports.sort(key=lambda p: not p["pico"])
    return {"ports": ports}


def api_connect(body, lang):
    device.connect(body["port"])
    return api_status(None, lang)


def api_disconnect(_, lang):
    device.disconnect()
    return api_status(None, lang)


def api_verbose(body, lang):
    device.verbose = bool(body.get("on"))
    log.add("INFO", "verbose_on" if device.verbose else "verbose_off")
    return api_status(None, lang)


def api_info(_, __):
    def fn(d):
        addrs = d.scan()
        info = {"version": d.version(), "addrs": [f"0x{a:02X}" for a in addrs],
                "rswp_report": d.rswp_report()}
        if addrs:
            a = addrs[0]
            info["ddr5"] = d.is_ddr5(a)
            info["size"] = d.size(a)
            if info["ddr5"]:
                info["offline_mode"] = bool(d.hub_reg(a, 0x30) & 0x04)
        log.add("OK", "info", addrs=", ".join(info["addrs"]) or "-",
                ddr5=info.get("ddr5"), size=info.get("size", 0))
        return info
    return device.run(fn)


def api_read(_, lang):
    def fn(d):
        a = device.first_addr(d)
        size = d.size(a) or 1024
        t0 = time.time()
        data = d.dump(a, size)
        log.add("OK", "read_done", size=size, addr=f"0x{a:02X}", sec=f"{time.time() - t0:.1f}")
        return {"addr": f"0x{a:02X}", "data": data.hex(), "decoded": decode(data, lang)}
    old = device.verbose
    device.verbose = False  # a dump is ~35 frames, keep the log readable
    try:
        return device.run(fn)
    finally:
        device.verbose = old


def api_decode(body, lang):
    # Decode an already read dump again (e.g. after switching the language)
    return {"decoded": decode(bytes.fromhex(body["data"]), lang)}


def api_regs(_, __):
    def fn(d):
        a = device.first_addr(d)
        if not d.is_ddr5(a):
            raise Msg("err_regs_ddr5")
        return {"regs": [{"reg": r, "value": d.hub_reg(a, r)} for r in HUB_REGS]}
    return device.run(fn)


def api_pmic(body, lang):
    # Optionally switch the PMIC regulators on for the measurement only
    power = bool(body.get("power"))

    def fn(d):
        hub = device.first_addr(d)
        if power:
            if not d.pwr_en(True):
                d.pwr_en(False)
                raise Msg("err_pwr_en")
            log.add("WARN", "pwr_en_set", state="ON")
            time.sleep(0.3)  # regulator soft start
        try:
            m = pmic.measure(d, hub)
        finally:
            if power:
                d.pwr_en(False)
                log.add("INFO", "pwr_en_set", state="OFF")
        verdict = pmic.decode(m)[0]
        log.add("OK" if verdict["status"] != "bad" else "ERROR", "pmic_done",
                addr=f"{m['addr']:02X}", verdict=verdict["value"])
        return {"fields": pmic.decode(m, lang), "raw": m}
    return device.run(fn)


def api_pmic_decode(body, lang):
    # Translate an earlier measurement again (JSON turned register numbers into strings)
    m = dict(body["raw"])
    if "regs" in m:
        m["regs"] = {int(k): v for k, v in m["regs"].items()}
    return {"fields": pmic.decode(m, lang)}


def api_rswp(_, __):
    def fn(d):
        a = device.first_addr(d)
        blocks = [d.rswp_get(a, b) for b in range(16)]
        log.add("INFO", "rswp_state", bits="".join("1" if b else "0" for b in blocks))
        return {"blocks": blocks}
    return device.run(fn)


def api_rswp_set(body, _):
    block = int(body["block"])

    def fn(d):
        a = device.first_addr(d)
        ok = d.rswp_set(a, block)
        log.add("OK" if ok else "ERROR", "rswp_set_ok" if ok else "rswp_set_fail", block=block)
        return {"ok": ok}
    return device.run(fn)


def api_rswp_clear(_, __):
    def fn(d):
        a = device.first_addr(d)
        ok = d.rswp_clear(a)
        log.add("OK" if ok else "ERROR", "rswp_clear_ok" if ok else "rswp_clear_fail")
        return {"ok": ok}
    return device.run(fn)


def api_write(body, _):
    data = base64.b64decode(body["data"])

    def fn(d):
        a = device.first_addr(d)
        size = d.size(a)
        if len(data) != size:
            raise Msg("err_size", got=len(data), size=size)
        log.add("WARN", "write_start", n=len(data), addr=f"0x{a:02X}")
        pages = d.write(a, data, progress=lambda i, n: log.add("INFO", "write_page", i=i, n=n)
                        if i % 8 == 0 or i == n else None)
        log.add("OK", "write_done", pages=pages)
        return {"pages": pages}
    old = device.verbose
    device.verbose = False
    try:
        return device.run(fn)
    finally:
        device.verbose = old


ROUTES = {
    ("GET", "/api/status"): api_status,
    ("GET", "/api/langs"): api_langs,
    ("GET", "/api/ports"): api_ports,
    ("POST", "/api/connect"): api_connect,
    ("POST", "/api/disconnect"): api_disconnect,
    ("POST", "/api/verbose"): api_verbose,
    ("GET", "/api/info"): api_info,
    ("GET", "/api/read"): api_read,
    ("POST", "/api/decode"): api_decode,
    ("GET", "/api/regs"): api_regs,
    ("POST", "/api/pmic"): api_pmic,
    ("POST", "/api/pmic/decode"): api_pmic_decode,
    ("GET", "/api/rswp"): api_rswp,
    ("POST", "/api/rswp/set"): api_rswp_set,
    ("POST", "/api/rswp/clear"): api_rswp_clear,
    ("POST", "/api/write"): api_write,
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # own log instead of http.server access logs

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def handle_api(self, method):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        lang = norm_lang(query.get("lang", [None])[0] or self.headers.get("X-Lang"))

        if url.path == "/api/log":
            since = int(query.get("since", ["0"])[0])
            return self.send_json({"items": log.since(since, lang)})

        fn = ROUTES.get((method, url.path))
        if not fn:
            return self.send_json({"error": t("err_no_api", lang)}, 404)

        # CSRF protection: POST only from the same host
        if method == "POST":
            origin = self.headers.get("Origin")
            host = self.headers.get("Host")
            if origin and urlparse(origin).netloc != host:
                return self.send_json({"error": t("err_origin", lang)}, 403)

        body = {}
        if method == "POST":
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                body = json.loads(self.rfile.read(length))
        try:
            self.send_json(fn(body, lang))
        except Msg as e:  # includes SpdError
            log.add("ERROR", e.key, **e.params)
            self.send_json({"error": e.text(lang)}, 500)
        except Exception as e:
            log.add("ERROR", "raw", msg=str(e))
            self.send_json({"error": str(e)}, 500)

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self.handle_api("GET")
        path = "index.html" if urlparse(self.path).path in ("/", "/index.html") else None
        if not path:
            self.send_response(404)
            self.end_headers()
            return
        with open(os.path.join(WEB_DIR, path), "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.handle_api("POST")


def main():
    ap = argparse.ArgumentParser(description="SPD Reader/Writer web UI")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as e:
        if e.errno in (48, 98) or "in use" in str(e):
            sys.exit(t("err_port_busy", DEFAULT_LANG, port=args.port, next=args.port + 1))
        raise
    log.add("INFO", "ui_running", url=f"http://127.0.0.1:{args.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        device.disconnect()


if __name__ == "__main__":
    main()
