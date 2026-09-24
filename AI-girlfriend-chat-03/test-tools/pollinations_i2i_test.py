# -*- coding: utf-8 -*-
"""
Pollinations 圖生圖（image-to-image）測試工具
=============================================
目標：輸入一張人物照片，用 kontext / nanobanana / seedream 等圖生圖模型，
     生成「臉部特徵保持不變、只改表情/服裝/髮型」的多張測試圖，並記錄結果 JSON。

用法範例：
  # 公網 URL + kontext + 3 種表情
  python pollinations_i2i_test.py --image "https://example.com/portrait.jpg"

  # 本機圖片（自動上傳臨時圖床，tmpfiles.org 60 分鐘後自動刪除）
  python pollinations_i2i_test.py --image "C:\\path\\to\\portrait.jpg"

  # 多模型比較 + 隨機 seed
  python pollinations_i2i_test.py --image URL --models "kontext,nanobanana,seedream,flux" --seed random

  # 自訂單一 prompt（完全手動模式）
  python pollinations_i2i_test.py --image URL --prompt "same person, only change expression to happy smile"

Token 讀取順序：--token 參數 > 環境變數 POLLINATIONS_TOKEN > 同目錄 token.txt
              （token.txt 已被 .gitignore 排除，不會進版控）
"""
import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
UPLOAD_DIR = os.path.join(OUT_DIR, "uploads")

DEFAULT_EXPRESSIONS = [
    "happy bright smile",
    "angry furrowed brows",
    "surprised wide eyes",
]

# 保持人物特徵的固定前綴（規格書第 4 節 prompt 策略）
PROMPT_PREFIX = ("same person as in the reference image, keep face and body unchanged, "
                 "keep facial features and identity of the person in the reference image, ")
PROMPT_SUFFIX = ", natural lighting, detailed portrait"


# ---------- 圖床上傳（本機圖 → 臨時公網 URL） ----------
def upload_image(local_path):
    """上傳本機圖到臨時圖床取得公網 URL。優先 tmpfiles.org（60 分鐘後自動刪除），備援 0x0.st（30 天）。"""
    fname = os.path.basename(local_path)
    with open(local_path, "rb") as f:
        data = f.read()

    boundary = "----PollinationsTestBoundary"

    # 1) telegra.ph upload（圖片託管，無保留期限公開頁）
    try:
        boundary = "----PollinationsTestBoundary"
        body = (("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                 "Content-Type: image/jpeg\r\n\r\n") % (boundary, fname)).encode("utf-8") \
               + data + ("\r\n--%s--\r\n" % boundary).encode("utf-8")
        req = urllib.request.Request("https://telegra.ph/upload", data=body, method="POST")
        req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
        with urllib.request.urlopen(req, timeout=60) as resp:
            j = json.loads(resp.read().decode("utf-8"))
            src = j[0]["src"]
            url = "https://telegra.ph" + src
            print("[上傳] telegra.ph 成功: %s" % url)
            return url
    except Exception as e:
        print("[上傳] telegra.ph 失敗: %s" % e)

    # 2) litterbox.catbox.moe（1 小時後自動刪除）
    try:
        boundary = "----PollinationsTestBoundary"
        body = ("--%s\r\nContent-Disposition: form-data; name=\"reqtype\"\r\n\r\nfileupload\r\n" % boundary).encode("utf-8") \
               + ("--%s\r\nContent-Disposition: form-data; name=\"time\"\r\n\r\n1h\r\n" % boundary).encode("utf-8") \
               + ("--%s\r\nContent-Disposition: form-data; name=\"fileToUpload\"; filename=\"%s\"\r\n"
                  "Content-Type: image/jpeg\r\n\r\n" % (boundary, fname)).encode("utf-8") + data \
               + ("\r\n--%s--\r\n" % boundary).encode("utf-8")
        req = urllib.request.Request("https://litterbox.catbox.moe/resources/internals/api.php", data=body, method="POST")
        req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
        with urllib.request.urlopen(req, timeout=60) as resp:
            url = resp.read().decode("utf-8").strip()
            print("[上傳] litterbox 成功 (1 小時後自動刪除): %s" % url)
            return url
    except Exception as e:
        print("[上傳] litterbox 失敗: %s" % e)

    # 3) 0x0.st（保留 30 天，備援）
    try:
        body = (("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                 "Content-Type: image/jpeg\r\n\r\n" % (boundary, fname)).encode("utf-8")
                + data + ("\r\n--%s--\r\n" % boundary).encode("utf-8"))
        req = urllib.request.Request("https://0x0.st", data=body, method="POST")
        req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
        req.add_header("User-Agent", "curl/8.0")
        with urllib.request.urlopen(req, timeout=60) as resp:
            url = resp.read().decode("utf-8").strip()
            print("[上傳] 0x0.st 成功 (30 天後自動刪除): %s" % url)
            return url
    except Exception as e:
        print("[上傳] 0x0.st 失敗: %s" % e)

    raise RuntimeError("無法取得公網 URL（兩個圖床都失敗）")


# ---------- 解析參考圖（URL 直用 / 本機上傳） ----------
def resolve_image_url(image_arg):
    """回傳 (公網 URL, 本機備份路徑或 None)"""
    if image_arg.startswith(("http://", "https://")):
        print("[參考圖] 使用公網 URL: %s" % image_arg)
        return image_arg, None
    if not os.path.isfile(image_arg):
        raise FileNotFoundError("找不到圖片: %s" % image_arg)
    size_kb = os.path.getsize(image_arg) / 1024
    print("[參考圖] 本機檔案: %s (%.1f KB)" % (image_arg, size_kb))
    public_url = upload_image(image_arg)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    saved = os.path.join(UPLOAD_DIR, os.path.basename(image_arg))
    with open(saved, "wb") as f:
        f.write(open(image_arg, "rb").read())
    return public_url, saved


# ---------- 讀取 token ----------
def get_token(cli_token):
    if cli_token:
        return cli_token
    env = os.environ.get("POLLINATIONS_TOKEN", "")
    if env:
        print("[Token] 已從環境變數 POLLINATIONS_TOKEN 讀取")
        return env
    token_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.txt")
    if os.path.isfile(token_file):
        with open(token_file, "r", encoding="utf-8") as f:
            t = f.read().strip()
        if t:
            print("[Token] 已從 token.txt 讀取（隱藏內容）")
            return t
    return ""


# ---------- 呼叫 Pollinations 圖生圖 ----------
def generate_i2i(prompt, image_url, model, seed, width, height, nologo, enhance, token):
    qs = "?image=%s&width=%d&height=%d&seed=%d&model=%s" % (
        urllib.parse.quote(image_url, safe=""), width, height, seed, model)
    if nologo:
        qs += "&nologo=true"
    if enhance:
        qs += "&enhance=true"
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + qs

    req = urllib.request.Request(url, method="GET")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    start = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = resp.read()
        ctype = resp.headers.get("Content-Type", "")
    elapsed = round(time.time() - start, 1)
    if not ctype.startswith("image/"):
        raise RuntimeError("回傳非圖片 (%s): %s" % (ctype, data[:150].decode("utf-8", errors="replace")))
    return data, elapsed


# ---------- 主流程 ----------
def main():
    parser = argparse.ArgumentParser(description="Pollinations 圖生圖表情/服裝/髮型測試工具")
    parser.add_argument("--image", required=True, help="人物原圖（公網 URL 或本機路徑）")
    parser.add_argument("--prompt", default="", help="完全手動的 prompt（覆蓋自動模板）")
    parser.add_argument("--expressions", default=",".join(DEFAULT_EXPRESSIONS),
                        help="逗號分隔的表情列表（自動模板模式）")
    parser.add_argument("--models", default="kontext",
                        help="逗號分隔的模型清單，如 kontext,nanobanana,seedream,flux")
    parser.add_argument("--seed", default="12345", help="固定 seed 便於對比；設為 random 則每張隨機")
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=1024)
    parser.add_argument("--nologo", action="store_true", help="加 nologo=true（需帳號才有效）")
    parser.add_argument("--enhance", action="store_true", help="啟用 LLM prompt 強化（預設關閉以減少偏差）")
    parser.add_argument("--token", default="", help="Pollinations API Token（或環境變數 POLLINATIONS_TOKEN / token.txt）")
    parser.add_argument("--interval", type=int, default=16, help="每張間隔秒數（匿名限流 15 秒/圖）")
    parser.add_argument("--tag", default="personA", help="輸出檔名前綴")
    args = parser.parse_args()

    token = get_token(args.token)
    os.makedirs(OUT_DIR, exist_ok=True)

    # 參考圖 → 公網 URL
    public_url, local_saved = resolve_image_url(args.image)

    # 組任務清單
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if args.prompt:
        tasks = [(args.prompt, "custom")]
    else:
        exprs = [e.strip() for e in args.expressions.split(",") if e.strip()]
        tasks = [(PROMPT_PREFIX + "only change expression to %s" % e + PROMPT_SUFFIX,
                  "expr_" + e.replace(" ", "_")) for e in exprs]

    seed_mode = args.seed.strip().lower()
    total = len(models) * len(tasks)
    results = []
    idx = 0
    for model in models:
        for prompt, label in tasks:
            idx += 1
            seed = (int(time.time()) % 1000000 + idx) if seed_mode == "random" else int(args.seed)
            fname = "%s_%s_%s_seed%d.jpg" % (args.tag, label, model, seed)
            out_path = os.path.join(OUT_DIR, fname)
            print("\n[%d/%d] model=%s label=%s seed=%d" % (idx, total, model, label, seed))
            print("     prompt: %s" % prompt[:110])
            rec = {"model": model, "label": label, "prompt": prompt, "seed": seed,
                   "width": args.width, "height": args.height, "image_url": public_url,
                   "output": None, "status": "pending", "error": None, "seconds": None}
            try:
                data, elapsed = generate_i2i(prompt, public_url, model, seed,
                                             args.width, args.height, True, args.enhance, token)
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
            if idx < total:
                print("     ... 等待 %ds（限流保護）" % args.interval)
                time.sleep(args.interval)

    # 輸出 JSON 記錄
    record_path = os.path.join(OUT_DIR, "results_%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    record = {
        "reference_image_local": local_saved,
        "reference_image_url": public_url,
        "params": {"width": args.width, "height": args.height, "enhance": args.enhance,
                   "nologo": True, "seed_mode": seed_mode, "token_used": bool(token)},
        "results": results,
    }
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in results if r["status"] == "ok")
    print("\n=== 完成：%d 成功 / %d 失敗 ===" % (ok, len(results) - ok))
    print("結果資料夾: %s" % OUT_DIR)
    print("記錄檔: %s" % record_path)


if __name__ == "__main__":
    main()