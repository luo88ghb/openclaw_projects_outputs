# -*- coding: utf-8 -*-
"""
Replicate 圖生圖測試工具（flux-kontext-pro 等）
================================================
用 Replicate 的圖生圖模型做「原圖人物 + 只變表情/服裝/髮型」測試。
Try-for-Free 模型（含 flux-kontext-pro）新帳號免信用卡、有限次數免費。

Token 讀取順序：--token *** > 環境變數 REPLICATE_API_TOKEN > 同目錄 replicate_token.txt

用法：
  python replicate_i2i_test.py --image "C:\\path\\portrait.jpg" --tag portrait
  python replicate_i2i_test.py --image "https://..." --model "black-forest-labs/flux-kontext-max"
  python replicate_i2i_test.py --image URL --prompt "same person, only change outfit to formal suit"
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

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_replicate")
PROMPT_PREFIX = ("same person as in the reference image, keep face and body unchanged, "
                 "keep facial features and identity of the person in the reference image, ")
PROMPT_SUFFIX = ", natural lighting, detailed portrait"
DEFAULT_EXPRESSIONS = ["happy bright smile", "angry furrowed brows", "surprised wide eyes"]


def get_token(cli_token, fname="replicate_token.txt"):
    if cli_token:
        return cli_token
    env = os.environ.get("REPLICATE_API_TOKEN", "")
    if env:
        print("[Token] 已從環境變數 REPLICATE_API_TOKEN 讀取")
        return env
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), fname)
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read().strip()
        if t:
            print("[Token] 已從 %s 讀取（隱藏內容）" % fname)
            return t
    return ""


def image_to_data_uri(path, max_side=1024):
    """本機圖 → 壓縮 JPEG data URI（避免 1MB PNG 直接上傳過大）"""
    from PIL import Image
    img = Image.open(path).convert("RGB")
    scale = min(1.0, max_side / max(img.width, img.height))
    if scale < 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode()
    print("[參考圖] 已轉 data URI (%dx%d, %.0f KB)" % (img.width, img.height, len(b64) / 1024))
    return "data:image/jpeg;base64," + b64


def run_replicate(model, input_payload, token):
    url = "https://api.replicate.com/v1/models/%s/predictions" % model
    req = urllib.request.Request(url, data=json.dumps({"input": input_payload}).encode(), method="POST")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    req.add_header("Prefer", "wait=60")
    start = time.time()
    with urllib.request.urlopen(req, timeout=300) as resp:
        pred = json.loads(resp.read().decode())
    while pred.get("status") in ("starting", "processing"):
        time.sleep(2)
        pr = urllib.request.Request(pred["urls"]["get"])
        pr.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(pr, timeout=60) as resp:
            pred = json.loads(resp.read().decode())
    if pred.get("status") != "succeeded":
        raise RuntimeError("status=%s error=%s" % (pred.get("status"), pred.get("error")))
    out = pred["output"]
    if isinstance(out, list):
        out = out[0]
    with urllib.request.urlopen(out, timeout=120) as resp:
        return resp.read(), round(time.time() - start, 1)


def main():
    parser = argparse.ArgumentParser(description="Replicate 圖生圖測試工具")
    parser.add_argument("--image", required=True, help="人物原圖（本機路徑或公網 URL）")
    parser.add_argument("--prompt", default="", help="完全手動 prompt（覆蓋自動模板）")
    parser.add_argument("--expressions", default=",".join(DEFAULT_EXPRESSIONS))
    parser.add_argument("--model", default="black-forest-labs/flux-kontext-pro",
                        help="如 black-forest-labs/flux-kontext-pro / flux-kontext-max")
    parser.add_argument("--seed", default="", help="留空=模型自動；或固定整數")
    parser.add_argument("--token", default="")
    parser.add_argument("--tag", default="personA")
    args = parser.parse_args()

    token = get_token(args.token)
    if not token:
        print("❌ 未找到 Replicate token。請註冊 replicate.com 後，到帳號設定 API tokens 頁面複製，")
        print("   存成 replicate_token.txt 放在本資料夾（.gitignore 已排除）。")
        sys.exit(1)

    os.makedirs(OUT_DIR, exist_ok=True)

    # 參考圖 → data URI（本機）或 URL（遠端）
    if args.image.startswith(("http://", "https://")):
        input_image = args.image
        print("[參考圖] 公網 URL: %s" % args.image)
        local_saved = None
    else:
        if not os.path.isfile(args.image):
            print("❌ 找不到圖片: %s" % args.image)
            sys.exit(1)
        input_image = image_to_data_uri(args.image)
        local_saved = args.image
        print("[參考圖] 本機檔案轉 data URI（縮至 1024px）")

    if args.prompt:
        tasks = [(args.prompt, "custom")]
    else:
        exprs = [e.strip() for e in args.expressions.split(",") if e.strip()]
        tasks = [(PROMPT_PREFIX + "only change expression to %s" % e + PROMPT_SUFFIX,
                  "expr_" + e.replace(" ", "_")) for e in exprs]

    results = []
    for idx, (prompt, label) in enumerate(tasks, 1):
        fname = "%s_%s_%s.jpg" % (args.tag, label, args.model.split("/")[-1])
        out_path = os.path.join(OUT_DIR, fname)
        seed_note = ("seed=%s" % args.seed) if args.seed else "seed=auto"
        print("\n[%d/%d] %s %s" % (idx, len(tasks), args.model, seed_note))
        print("     prompt: %s" % prompt[:110])
        input_payload = {"prompt": prompt, "input_image": input_image, "output_format": "jpg"}
        if args.seed:
            input_payload["seed"] = int(args.seed)
        rec = {"model": args.model, "label": label, "prompt": prompt, "seed": args.seed or "auto",
               "output": None, "status": "pending", "error": None, "seconds": None}
        try:
            data, elapsed = run_replicate(args.model, input_payload, token)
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
            time.sleep(2)

    record_path = os.path.join(OUT_DIR, "results_%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump({"reference_image": local_saved or args.image,
                   "model": args.model, "results": results}, f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in results if r["status"] == "ok")
    print("\n=== 完成：%d 成功 / %d 失敗 ===" % (ok, len(results) - ok))
    print("結果資料夾: %s" % OUT_DIR)


if __name__ == "__main__":
    main()