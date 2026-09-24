"""
Fix hit=null for all finished matches.
Uses the same logic as engine.check_prediction():
  - Blended probabilities determine predicted outcome
  - Actual outcome from score (or PK winner)
  - hit = predicted == actual
Also computes L1/L2 individual hits.
"""
import json, sys, os
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
MATCHES_PATH = DATA / "matches_104.json"

with open(MATCHES_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

matches = data["matches"]


def actual_outcome(m):
    """Determine actual match outcome: home/draw/away"""
    if m.get("penalty_home") is not None and m.get("penalty_away") is not None:
        if m.get("winner"):
            return "home" if m["winner"] == m["home_team"] else "away"
        return "home" if int(m["penalty_home"]) > int(m["penalty_away"]) else "away"
    hs = m.get("home_score")
    aws = m.get("away_score")
    if hs is None or aws is None:
        return None
    hs, aws = int(hs), int(aws)
    if hs > aws:
        return "home"
    elif aws > hs:
        return "away"
    else:
        return "draw"


def predicted_outcome_from_probs(probs):
    """Determine predicted outcome from probability dict"""
    if sum(probs.values()) == 0:
        return None
    return max(probs, key=probs.get)


def l1_probs(pred):
    """Extract L1 probabilities, computing from raw if needed"""
    l1 = pred.get("l1_pred", {})
    return {
        "home": float(l1.get("home_win_prob", 0) or 0),
        "draw": float(l1.get("draw_prob", 0) or 0),
        "away": float(l1.get("away_win_prob", 0) or 0),
    }


def l2_probs(pred):
    """Extract L2 probabilities"""
    l2 = pred.get("l2_pred", {})
    return {
        "home": float(l2.get("home_win_prob", 0) or 0),
        "draw": float(l2.get("draw_prob", 0) or 0),
        "away": float(l2.get("away_win_prob", 0) or 0),
    }


def blended_probs(pred):
    """Extract blended probabilities from prediction, or compute from L1/L2"""
    bp = {
        "home": float(pred.get("home_win_prob", 0) or 0),
        "draw": float(pred.get("draw_prob", 0) or 0),
        "away": float(pred.get("away_win_prob", 0) or 0),
    }
    if sum(bp.values()) == 0:
        # Fallback: compute from L1/L2 with weights
        w = pred.get("weights", {"l1": 0.5, "l2": 0.5})
        w1 = float(w.get("l1", 0.5))
        w2 = float(w.get("l2", 0.5))
        l1p = l1_probs(pred)
        l2p = l2_probs(pred)
        for k in ("home", "draw", "away"):
            bp[k] = round(w1 * l1p[k] + w2 * l2p[k])
    return bp


# Process all finished matches with hit=None
fixed = 0
for m in matches:
    if m.get("status") != "finished":
        continue
    pred = m.get("prediction")
    if not pred:
        continue
    if pred.get("hit") is not None:
        continue  # Already has a hit value

    actual = actual_outcome(m)
    if actual is None:
        continue

    # Blended prediction
    bp = blended_probs(pred)
    predicted = predicted_outcome_from_probs(bp)
    hit = (predicted == actual)

    pred["hit"] = hit
    pred["predicted_outcome"] = predicted
    pred["actual_outcome"] = actual
    pred["score"] = 1.0 if hit else -1.0
    m["hit"] = hit
    m["score"] = pred["score"]

    # L1/L2 individual hits
    for model_key, probs_fn in [("l1", l1_probs), ("l2", l2_probs)]:
        mp = probs_fn(pred)
        mp_pred = predicted_outcome_from_probs(mp)
        mp_hit = (mp_pred == actual)
        pred[f"{model_key}_hit"] = mp_hit
        pred[f"{model_key}_score"] = 1.0 if mp_hit else -1.0

    label = {None: "未預測", "home": "主勝", "draw": "和局", "away": "客勝"}
    print(f"#{m['match_id']}: {m['home_team']} {m['home_score']}-{m['away_score']} {m['away_team']}"
          f" | 預測={label.get(predicted)} 實際={label.get(actual)}"
          f" | 融合={'✅命中' if hit else '❌未命中'}"
          f" L1={'✅' if pred.get('l1_hit') else '❌'} L2={'✅' if pred.get('l2_hit') else '❌'}")
    fixed += 1

print(f"\n=== 修復了 {fixed} 場 hit=null 的已完賽場次 ===")

# Save
with open(MATCHES_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"✅ 已儲存至 {MATCHES_PATH}")

# Verify
with open(MATCHES_PATH, "r", encoding="utf-8") as f:
    verify = json.load(f)
finished = [m for m in verify["matches"] if m.get("status") == "finished"]
null_hits = sum(1 for m in finished if m.get("prediction", {}).get("hit") is None)
print(f"物理驗證: {len(finished)} 場已完賽, hit=null 剩餘 {null_hits} 場")