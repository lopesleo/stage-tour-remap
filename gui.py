#!/usr/bin/env python3
"""Stage Tour Controller Remap - graphical editor (runs a local page in your browser)."""
import argparse, gc, glob, json, os, secrets, shutil, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import patch_controls as pc

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEME_ASSETS = {"classic": "Gamepad.Controller.Shoulders", "default": "Gamepad.Controller.Default"}
ALLOWED = set(pc.BUTTONS.values()) | {
    "<Gamepad>/%s/%s" % (st, d) for st in ("leftStick", "rightStick") for d in ("up", "down", "left", "right")
} | {"<Gamepad>/select", "<Gamepad>/start", "<Gamepad>/leftStickPress", "<Gamepad>/rightStickPress"}
STATE = {"game": None}
TOKEN = secrets.token_urlsafe(24)


def bundle_paths(game):
    d = pc.bundle_dir(game)
    for f in sorted(glob.glob(os.path.join(d, "pcgroup*.bundle"))):
        if os.path.exists(f + ".orig"):
            return f, f + ".orig"
    return None, None


def state():
    game = STATE["game"]
    info = {"game": game, "found": False, "token_ok": True}
    if not game or not pc.is_game(game):
        return info
    bundle, backup = bundle_paths(game)
    if not bundle:
        try:
            bundle = pc.find_bundle(game)
        except SystemExit:
            return dict(info, error="Gamepad schemes bundle not found. Is the game up to date?")
        backup = None
    src = backup or bundle
    schemes = pc.read_schemes(src, set(SCHEME_ASSETS.values()))
    out = {}
    for key, asset in SCHEME_ASSETS.items():
        b = schemes.get(asset, {})
        out[key] = {a: v for a, v in b.items() if all(isinstance(x, str) for x in v)}
    return dict(info, found=True, bundle=os.path.basename(bundle), patched=bool(backup), schemes=out)


def apply(payload):
    game = STATE["game"]
    bundle, backup = bundle_paths(game)
    if not bundle:
        bundle = pc.find_bundle(game)
        backup = bundle + ".orig"
        shutil.copyfile(bundle, backup)
    edits = {}
    for key, actions in payload.get("schemes", {}).items():
        if key not in SCHEME_ASSETS:
            continue
        clean = {}
        for action, paths in actions.items():
            if not isinstance(action, str) or action.startswith("NjConsole"):
                continue
            if not isinstance(paths, list) or not all(p in ALLOWED for p in paths):
                raise ValueError("Invalid binding for %s" % action)
            clean[action] = paths
        if clean:
            edits[SCHEME_ASSETS[key]] = clean
    if not edits:
        raise ValueError("No changes to apply.")
    tmp = bundle + ".tmp"
    done = pc.patch_bindings(backup, tmp, edits)   # always from the pristine backup
    gc.collect()
    try:
        os.replace(tmp, bundle)
    except PermissionError:
        shutil.copyfile(tmp, bundle); os.remove(tmp)
    return done


def restore():
    bundle, backup = bundle_paths(STATE["game"])
    if not backup:
        raise ValueError("No backup found. Use Steam > Verify integrity of game files.")
    shutil.copyfile(backup, bundle)
    return True


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _auth(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost") and self.headers.get("X-Token") == TOKEN

    def do_GET(self):
        if self.path == "/":
            html = open(os.path.join(HERE, "ui.html"), encoding="utf8").read().replace("__TOKEN__", TOKEN)
            return self._send(200, html, "text/html")
        if self.path == "/api/state" and self._auth():
            try: return self._send(200, json.dumps(state()))
            except Exception as e: return self._send(500, json.dumps({"error": str(e)}))
        self._send(404, "{}")

    def do_POST(self):
        if not self._auth():
            return self._send(403, json.dumps({"error": "forbidden"}))
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/game":
                p = os.path.abspath(os.path.expanduser(str(body.get("path", "")).strip().strip('"')))
                if not pc.is_game(p):
                    raise ValueError("StageTour_Data not found in that folder.")
                STATE["game"] = p
                return self._send(200, json.dumps(state()))
            if self.path == "/api/apply":
                return self._send(200, json.dumps({"ok": True, "patched": apply(body), "state": state()}))
            if self.path == "/api/restore":
                restore()
                return self._send(200, json.dumps({"ok": True, "state": state()}))
            self._send(404, "{}")
        except Exception as e:
            self._send(400, json.dumps({"error": str(e)}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-dir")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--port", type=int, default=0)
    a = ap.parse_args()
    try:
        STATE["game"] = pc.find_game(a.game_dir)
    except SystemExit:
        STATE["game"] = None
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    url = "http://127.0.0.1:%d/" % srv.server_address[1]
    print("Stage Tour Controller Remap running at", url, "(Ctrl+C to quit)")
    if not a.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == "__main__":
    try:
        import UnityPy  # noqa: F401
    except ImportError:
        sys.exit("Missing dependency. Run:  python -m pip install UnityPy")
    main()
