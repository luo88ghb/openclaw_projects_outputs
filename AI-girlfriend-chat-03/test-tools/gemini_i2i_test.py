# -*- coding: utf-8 -*-
"""
Google AI Studio / Gemini 2.5 Flash Image (nano-banana) 圖生圖測試工具
======================================================================
免費層可用（有限 RPD）；金鑰從 aistudio.google.com 免費取得，不需信用卡。

Token 讀取順序：--token *** > 環境變數 GEMINI_API_KEY > 同目錄 aistudio_token.txt

用法：
  python gemini_i2i_test.py --image "C:\\path\\portrait.jpg" --tag portrait
  python gemini_i2i_test.py --image URL --prompt "same person, only change outfit to formal suit"
  python gemini_i2i_test.py --image URL --model "gemini-2.5-flash-image-preview"
"""
import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.request
import urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_gemini")
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
PROMPT_PREFIX = ("Using the person in the provided photo as the reference, keep the exact same face, "
                 "facial features and identity unchanged. ")
PROMPT_SUFFIX = " Natural lighting, photorealistic portrait."
DEFAULT_EXPRESSIONS = ["a happy bright smile", "an angry expression with furrowed brows", "a surprised expression with wide eyes"]


def get_token(cli_token, fname="aistudio_token.txt"):
    if cli_token:
        return cli_token
    env = os.environ.get("GEMINI_API_KEY", "")
    if env:
        print("[Token] 已從環境變數 GEMINI_API_KEY 讀取")
        return env
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), fname)
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read().strip()
        if t:
            print("[Token] 已從 %s 讀取（隱藏內容）" % fname)
            return t
    return ""


def image_to_base64(path, max_side=1024):
    from PIL import Image
    img = Image.open(path).convert("RGB")
    scale = min(1.0, max_side / max(img.width, img.height))
    if scale < 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode(), img.size


def run_gemini(model, prompt, image_b64, token):
    url = "%s/%s:generateContent" % (API_BASE, model)
    body = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": image_b64}}
            ]
        }]
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("x-goog-api-key", token)
    start = time.time()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    # 找回應中的圖片 part
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inline_data") or part.get("inlineData")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"]), round(time.time() - start, 1)
            if part.get("text"):
                print("     [模型文字回應] %s" % part["text"][:120])
    raise RuntimeError("回應中無圖片: %s" % json.dumps(data, ensure_ascii=False)[:300])


def main():
    parser = argparse.ArgumentParser(description="Gemini 2.5 Flash Image 圖生圖測試工具")
    parser.add_argument("--image", required=True, help="人物原圖（本機路徑）")
    parser.add_argument("--prompt", default="", help="完全手動 prompt（覆蓋自動模板）")
    parser.add_argument("--expressions", default=",".join(DEFAULT_EXPRESSIONS))
    parser.add_argument("--model", default="gemini-2.5-flash-image")
    parser.add_argument("--token", default="")
    parser.add_argument("--tag", default="personA")
    args = parser.parse_args()

    token = get_token(args.token)
    if not token:
        print("❌ 未找到 Gemini API Key。請到 https://aistudio.google.com/apikey 免費取得，")
        print("   存成 aistudio_token.txt 放在本資料夾（.gitignore 已排除）。")
        sys.exit(1)

    os.makedirs(OUT_DIR, exist_ok=True)

    if not os.path.isfile(args.image):
        print("❌ 找不到圖片: %s" % args.image)
        sys.exit(1)
    b64, size = image_to_base64(args.image)
    print("[參考圖] 已轉 base64 (%dx%d, %.0f KB)" % (size[0], size[1], len(b64) / 1024))

    if args.prompt:
        tasks = [(args.prompt, "custom")]
    else:
        exprs = [e.strip() for e in args.expressions.split(",") if e.strip()]
        tasks = [(PROMPT_PREFIX + "change the expression to %s, keep everything else about the person unchanged" % e + PROMPT_SUFFIX,
                  "expr_" + e.replace(" ", "_")) for e in exprs]

    results = []
    for idx, (prompt, label) in enumerate(tasks, 1):
        fname = "%s_%s_%s.jpg" % (args.tag, label, args.model)
        out_path = os.path.join(OUT_DIR, fname)
        print("\n[%d/%d] %s" % (idx, len(tasks), args.model))
        print("     prompt: %s" % prompt[:110])
        rec = {"model": args.model, "label": label, "prompt": prompt,
               "output": None, "status": "pending", "error": None, "seconds": None}
        try:
            data, elapsed = run_gemini(args.model, prompt, b64, token)
            with open(out_path, "wb") as f:
                f.write(data)
            rec["output"] = fname
            rec["status"] = "ok"
            rec["seconds"] = elapsed
            print("     -> OK %s (%.1f KB, %ss)" % (fname, len(data) / 1024, elapsed))
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            rec["status"] = "error"
            rec["error"] = "HTTP %d: %s" % (e.code, body)
            print("     -> FAIL HTTP %d: %s" % (e.code, body[:150]))
        except Exception as e:
            rec["status"] = "error"
            rec["error"] = str(e)
            print("     -> FAIL %s" % e)
        results.append(rec)
        if idx < len(tasks):
            time.sleep(15)  # 免費層 RPM 保護

    record_path = os.path.join(OUT_DIR, "results_%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump({"reference_image": args.image, "model": args.model, "results": results},
                  f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in results if r["status"] == "ok")
    print("\n=== 完成：%d 成功 / %d 失敗 ===" % (ok, len(results) - ok))
    print("結果資料夾: %s" % OUT_DIR)


if __name__ == "__main__":
    main()