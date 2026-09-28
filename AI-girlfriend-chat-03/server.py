# -*- coding: utf-8 -*-
"""
AI 超然傲嬌女友 V3.0 - 本地伺服器
功能：
1. 靜態檔案伺服器 (port 8080)
2. Fish Audio CORS 代理端點：POST /api/fish-tts
   瀏覽器因安全政策無法直接呼叫 https://api.fish.audio (CORS 攔截，
   這是舊版「TTS 無法讀取」問題的根本原因)，由本機代理轉發即可徹底解決。
   金鑰由瀏覽器請求帶入並原樣轉發，不會存於任何檔案。
"""
import http.server
import socketserver
import urllib.request
import urllib.error
import os
import sys
import time
import json
import base64

PORT = 8080
FISH_TTS_URL = "https://api.fish.audio/v1/tts"
HTML_FILE = "AI超然傲嬌女友V3.5.html"


class Handler(http.server.SimpleHTTPRequestHandler):

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/api/pollinations/"):
            self.proxy_pollinations()
        else:
            super().do_GET()  # 靜態檔案

    def proxy_pollinations(self):
        """轉發 Pollinations 圖片請求（Seed tier：前端帶 Bearer Token，代理原樣轉發，不存檔）"""
        try:
            target = "https://image.pollinations.ai" + self.path[len("/api/pollinations"):]
            req = urllib.request.Request(target, method="GET")
            token = self.headers.get("Authorization")
            if token:
                req.add_header("Authorization", token)
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "image/jpeg"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                print(f"[代理] Pollinations 轉發成功 ({len(data)} bytes)")
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
            print(f"[代理] Pollinations 回應錯誤 HTTP {e.code}")
        except Exception as e:
            msg = f"Local proxy error: {e}".encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[代理] Pollinations 轉發失敗: {e}")

    def save_tts(self):
        """手動存檔端點：用戶點擊「💾 存檔」時，前端將音訊(base64)+對應文字 JSON POST 到此處，存成同名 mp3+txt 成對檔案"""
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            payload = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            audio_b64 = payload.get("audio", "")
            text = payload.get("text", "")
            if not audio_b64:
                raise ValueError("empty audio payload")
            audio = base64.b64decode(audio_b64)
            out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TTS_audio")
            os.makedirs(out_dir, exist_ok=True)
            ts = time.strftime("%Y%m%d-%H%M%S")
            fname_audio = "xiaoi_tts_%s.mp3" % ts
            fname_text = "xiaoi_tts_%s.txt" % ts
            with open(os.path.join(out_dir, fname_audio), "wb") as f:
                f.write(audio)
            with open(os.path.join(out_dir, fname_text), "w", encoding="utf-8") as f:
                f.write(text)
            msg = json.dumps({"ok": True, "file": fname_audio, "textfile": fname_text, "dir": "TTS_audio"}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[存檔] 語音+文字已存入專案資料夾: TTS_audio/{fname_audio} + {fname_text} ({len(audio)} bytes)")
        except Exception as e:
            msg = f"Save error: {e}".encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[存檔] 語音存檔失敗: {e}")

    def save_image(self):
        """手動存檔端點：用戶點擊圖片 💾 時，前端將圖片(base64)+提示詞 JSON POST 到此處，存成同名圖+txt 成對檔案"""
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            payload = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            img_b64 = payload.get("image", "")
            text = payload.get("text", "")
            if not img_b64:
                raise ValueError("empty image payload")
            img = base64.b64decode(img_b64)
            out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_images")
            os.makedirs(out_dir, exist_ok=True)
            ts = time.strftime("%Y%m%d-%H%M%S")
            fname_img = "xiaoi_img_%s.png" % ts
            fname_txt = "xiaoi_img_%s.txt" % ts
            with open(os.path.join(out_dir, fname_img), "wb") as f:
                f.write(img)
            with open(os.path.join(out_dir, fname_txt), "w", encoding="utf-8") as f:
                f.write(text)
            msg = json.dumps({"ok": True, "file": fname_img, "textfile": fname_txt, "dir": "generated_images"}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[存檔] 圖片+提示詞已存入專案資料夾: generated_images/{fname_img} + {fname_txt} ({len(img)} bytes)")
        except Exception as e:
            msg = f"Save error: {e}".encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[存檔] 圖片存檔失敗: {e}")

    def do_GET(self):
        if self.path.startswith("/api/pollinations-img"):
            self.proxy_pollinations_img()
        else:
            super().do_GET()  # 靜態檔案

    def proxy_pollinations_img(self):
        """轉發 Pollinations 圖片生成請求（匿名，瀏覽器直連可能被來源限制 403）"""
        try:
            qs = urllib.parse.urlencode({k: v[0] for k, v in urllib.parse.parse_qs(self.path.split("?")[1]).items()})
            target = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(self.path.split("?")[1].split("prompt=")[1].split("&")[0])
            # 保留所有查詢參數
            target += "?" + self.path.split("?")[1]
            req = urllib.request.Request(target, method="GET")
            req.add_header("User-Agent", "Mozilla/5.0")
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "image/jpeg"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                print(f"[代理] Pollinations 圖片轉發成功 ({len(data)} bytes)")
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(str(e.code).encode())
            print(f"[代理] Pollinations 錯誤 HTTP {e.code}")
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(str(e).encode())
            print(f"[代理] Pollinations 轉發失敗: {e}")

    def do_POST(self):
        p = self.path.split("?")[0]
        if p == "/api/fish-tts":
            self.proxy_fish_tts()
        elif p == "/api/save-tts":
            self.save_tts()
        elif p == "/api/pollinations-text":
            self.proxy_pollinations_text()
        elif p == "/api/save-image":
            self.save_image()
        else:
            self.send_error(404, "Unknown POST endpoint")

    def proxy_pollinations_text(self):
        """轉發 Pollinations 文字/視覺 API (text.pollinations.ai/openai)：肖像特徵分析用"""
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b""
            req = urllib.request.Request("https://text.pollinations.ai/openai", data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            auth = self.headers.get("Authorization", "")
            if auth:
                req.add_header("Authorization", auth)
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                print(f"[代理] Pollinations 文字轉發成功 ({len(data)} bytes)")
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
            print(f"[代理] Pollinations 文字回應錯誤 HTTP {e.code}")
        except Exception as e:
            msg = f"Local proxy error: {e}".encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[代理] Pollinations 文字轉發失敗: {e}")

    def proxy_fish_tts(self):
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b""
            req = urllib.request.Request(FISH_TTS_URL, data=body, method="POST")
            req.add_header("Authorization", self.headers.get("Authorization", ""))
            req.add_header("Content-Type", "application/json")
            # 2026-09-23 關鍵：model header 必須轉發，否則 Fish Audio 會路由到付費模型 (s2.1-pro) 導致 402
            model_header = self.headers.get("model")
            if model_header:
                req.add_header("model", model_header)
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "audio/mpeg"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                print(f"[代理] Fish Audio 轉發成功 ({len(data)} bytes)")
        except urllib.error.HTTPError as e:
            err_body = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
            print(f"[代理] Fish Audio 回應錯誤 HTTP {e.code}: {err_body[:200]}")
        except Exception as e:
            msg = f"Local proxy error: {e}".encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            print(f"[代理] 轉發失敗: {e}")

    def log_message(self, fmt, *args):
        pass  # 靜音預設請求日誌，避免洗版


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    socketserver.ThreadingTCPServer.daemon_threads = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler) as httpd:
        print("====================================================")
        print("  AI 超然傲嬌女友 V3.5 本地伺服器已啟動")
        print("====================================================")
        print(f"網址: http://localhost:{PORT}/{HTML_FILE}")
        print(f"Fish Audio 代理端點: http://localhost:{PORT}/api/fish-tts")
        print("按 Ctrl+C 停止伺服器")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n伺服器已停止")


if __name__ == "__main__":
    main()