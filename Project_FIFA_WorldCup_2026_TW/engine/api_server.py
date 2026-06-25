"""
Extended API server for dashboard predictions, feedback, and model-trust endpoints.
v2.2.14: /api/feedback triggers async rebuild; /api/rebuild_predictions is non-blocking.
"""
import http.server
import json
import os
import socketserver
import subprocess
import sys
import threading
import traceback
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PREDICTIONS_DIR = BASE_DIR / "predictions"
PORT = 8766

# Ensure engine module is importable regardless of how this file is launched
ENGINE_DIR = str(BASE_DIR / "engine")
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, ENGINE_DIR)
from worldcup_engine import WorldCupEngine


def _now_taiwan_iso():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


class APIHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(length).decode("utf-8")

    def log_message(self, format, *args):
        # Suppress default logging noise
        pass

    def do_GET(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/predictions/"):
                stage = urllib.parse.unquote(path.split("/")[-1])
                pred_path = PREDICTIONS_DIR / "predictions_db.json"
                if not pred_path.exists():
                    self._send_json({"error": "no predictions db"}, 404)
                    return
                with open(pred_path, "r", encoding="utf-8") as f:
                    db = json.load(f)
                result = db.get("stage_predictions", {}).get(stage, {})
                self._send_json({"stage": stage, "data": result})
                return
            elif path == "/api/teams":
                with open(DATA_DIR / "teams.json", "r", encoding="utf-8") as f:
                    self._send_json(json.load(f))
                return
            elif path == "/api/matches":
                with open(DATA_DIR / "matches_104.json", "r", encoding="utf-8") as f:
                    self._send_json(json.load(f))
                return
            elif path == "/api/predictions_db":
                pred_path = PREDICTIONS_DIR / "predictions_db.json"
                if not pred_path.exists():
                    self._send_json({"error": "no predictions db"}, 404)
                    return
                with open(pred_path, "r", encoding="utf-8") as f:
                    self._send_json(json.load(f))
                return
            elif path == "/api/feedback":
                query = urllib.parse.parse_qs(parsed.query)
                match_id = query.get("match_id", [None])[0]
                data = load_feedback(match_id)
                self._send_json(data)
                return
            elif path == "/api/model_trust":
                data = get_model_trust()
                self._send_json(data)
                return
            elif path == "/api/status":
                engine = WorldCupEngine()
                scores = engine.compute_model_trust_scores()
                weights = engine.get_model_blend_weights(scores)
                self._send_json({
                    "ok": True,
                    "version": "v2.2.14",
                    "pid": os.getpid(),
                    "timestamp": _now_taiwan_iso(),
                    "trust_scores": scores,
                    "blend_weights": weights,
                })
                return
            self._send_json({"error": "not found"}, 404)
        except Exception as e:
            self._send_json({"error": str(e), "traceback": traceback.format_exc()}, 500)

    def do_POST(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            if path == "/api/update":
                # Run auto_update.py in background
                script = BASE_DIR / "engine" / "auto_update.py"
                subprocess.Popen([sys.executable, str(script)], cwd=str(BASE_DIR))
                self._send_json({"status": "update triggered"})
                return
            elif path.startswith("/api/predict_match/"):
                match_id = int(path.split("/")[-1])
                engine = WorldCupEngine()
                pred = engine.predict_match(match_id)
                self._send_json(pred)
                return
            elif path == "/api/feedback":
                body = self._read_body()
                payload = json.loads(body) if body else {}
                result = save_feedback(payload)
                self._send_json(result, 200 if result.get("ok") else 400)
                return
            elif path == "/api/rebuild_predictions":
                # Non-blocking: spawn rebuild in background thread so HTTP response
                # returns immediately while predictions are being recalculated.
                result_container = {"ok": False, "rebuilt": 0,
                                      "knockout_recomputed": False, "error": ""}

                def bg_rebuild():
                    try:
                        eng = WorldCupEngine()
                        preds = eng.rebuild_all_predictions()
                        # Heuristic: if rebuild touched any knockout slot (#73-#104),
                        # mark the round-of-16 / quarter / semi / final as re-computed.
                        knockout_ids = set(range(73, 105))
                        rebuilt_ko = [p for p in preds if p.get("match_id", 0) in knockout_ids]
                        result_container.update({
                            "ok": True,
                            "rebuilt": len(preds),
                            "knockout_recomputed": len(rebuilt_ko) > 0,
                        })
                    except Exception as ex:
                        result_container.update({"ok": False, "error": str(ex)})

                t = threading.Thread(target=bg_rebuild)
                t.start()
                self._send_json({
                    "ok": True,
                    "status": "rebuild triggered",
                    "note": "rebuild runs in background; poll /api/status for progress",
                })
                return
            elif path == "/api/shutdown":
                self._send_json({"ok": True, "message": "shutting down"})
                # Close connection then exit
                self.connection.close()
                os._exit(0)
                return
            self._send_json({"error": "not found"}, 404)
        except Exception as e:
            self._send_json({"error": str(e), "traceback": traceback.format_exc()}, 500)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def get_engine():
    return WorldCupEngine()


def load_feedback(match_id=None):
    """
    GET /api/feedback?match_id=N
    回傳該場次 L1/L2 的 {system, user, total}；若未指定 match_id，回傳整份檔案。
    """
    path = DATA_DIR / "user_model_feedback.json"
    if not path.exists():
        return {} if match_id else {"meta": {"schema": "v2"}, "feedback": []}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if match_id is None:
        return data
    out = {"l1": {"system": 0.0, "user": 0.0, "total": 0.0},
           "l2": {"system": 0.0, "user": 0.0, "total": 0.0}}
    for entry in data.get("feedback", []):
        if str(entry.get("match_id")) == str(match_id):
            model = entry.get("model")
            if model in out:
                out[model]["system"] = float(entry.get("system", 0.0))
                out[model]["user"] = float(entry.get("user", entry.get("feedback", 0.0)))
                out[model]["total"] = out[model]["system"] + out[model]["user"]
    return out


def get_model_trust():
    """GET /api/model_trust 回傳 L1/L2 信任分數與融合權重。"""
    engine = get_engine()
    scores = engine.compute_model_trust_scores()
    weights = engine.get_model_blend_weights(scores)
    return {
        "ok": True,
        "trust_scores": scores,
        "blend_weights": weights,
        "feedback_count": len(engine.feedback_weights),
    }


def save_feedback(payload):
    """
    POST /api/feedback
    payload: {match_id, model, feedback}
    只允許對已結束比賽送出 user feedback；system feedback 由引擎自動計算。
    After saving, triggers an asynchronous rebuild of all future-match predictions so
    updated model weights / trust scores are reflected immediately.
    """
    try:
        match_id = payload.get("match_id")
        model = str(payload.get("model", "")).lower()
        feedback = payload.get("feedback")
        if match_id is None or model not in ("l1", "l2") or feedback is None:
            return {"ok": False, "error": "match_id, model in [l1,l2], feedback required"}
        try:
            feedback = float(feedback)
        except (TypeError, ValueError):
            return {"ok": False, "error": "feedback must be a number"}
        if feedback not in (1.0, 0.5, -0.5, -1.0):
            return {"ok": False, "error": "feedback must be one of 1, 0.5, -0.5, -1"}

        engine = get_engine()
        match = engine.get_match(int(match_id))
        if match.get("status") != "finished":
            return {"ok": False, "error": "feedback only allowed for finished matches"}

        entry = engine.set_user_feedback(int(match_id), model, feedback)

        # ── Async rebuild: non-blocking, HTTP response is not delayed ─────────────
        def bg_rebuild():
            try:
                eng = WorldCupEngine()
                eng.rebuild_all_predictions()
            except Exception as ex:
                print(f"[API/feedback] Background rebuild failed: {ex}", flush=True)

        t = threading.Thread(target=bg_rebuild, daemon=True)
        t.start()
        # ───────────────────────────────────────────────────────────────────────

        return {
            "ok": True,
            "match_id": int(match_id),
            "model": model,
            "system": entry.get("system", 0.0),
            "user": entry.get("user", 0.0),
            "total": entry.get("system", 0.0) + entry.get("user", 0.0),
            "rebuild": "triggered",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run():
    os.chdir(BASE_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), APIHandler) as httpd:
        print(f"World Cup 2026 API running at http://localhost:{PORT}")
        httpd.serve_forever()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    PORT = args.port
    run()
