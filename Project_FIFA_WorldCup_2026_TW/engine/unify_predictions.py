"""
Unified prediction fix:
1. Recompute all predictions using engine.predict_match (blended) as the single source of truth
2. Ensure home_win_prob/draw_prob/away_win_prob in JSON == fusion of L1/L2 with weights
3. Recompute hit for all finished matches
4. This eliminates the discrepancy between "stored probs" and "frontend fusion calculation"
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
sys.stdout.reconfigure(encoding='utf-8')

from worldcup_engine import WorldCupEngine

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
MATCHES_PATH = os.path.join(DATA, "matches_104.json")

# Load original data
with open(MATCHES_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

engine = WorldCupEngine()
# IMPORTANT: Use engine's matches as the single source of truth
# engine.matches is loaded from the same file, so we'll save engine.matches back
data["matches"] = engine.matches

# Recompute predictions for ALL matches using engine.predict_match
# But preserve actual match results (scores, winner, etc.)
fixed = 0
for m in engine.matches:
    mid = m["match_id"]
    if m.get("status") == "finished":
        # For finished matches, only recompute prediction probabilities, keep results
        old_pred = m.get("prediction", {})
        try:
            new_pred = engine.predict_match(mid, model="blended")
            # Preserve hit/backtest info if it was already computed
            new_pred["hit"] = old_pred.get("hit")
            new_pred["score"] = old_pred.get("score")
            new_pred["predicted_outcome"] = old_pred.get("predicted_outcome")
            new_pred["actual_outcome"] = old_pred.get("actual_outcome")
            if "l1_hit" in old_pred:
                new_pred["l1_hit"] = old_pred["l1_hit"]
            if "l2_hit" in old_pred:
                new_pred["l2_hit"] = old_pred["l2_hit"]
            if "l1_score" in old_pred:
                new_pred["l1_score"] = old_pred["l1_score"]
            if "l2_score" in old_pred:
                new_pred["l2_score"] = old_pred["l2_score"]
            # If model was rolling_blended, keep that label
            if old_pred.get("model") == "rolling_blended":
                new_pred["model"] = "rolling_blended"
                new_pred["reason"] = old_pred.get("reason", new_pred["reason"])
            m["prediction"] = new_pred
            fixed += 1
        except Exception as e:
            print(f"  #{mid}: ERROR - {e}")
    else:
        # For scheduled matches, recompute prediction
        try:
            new_pred = engine.predict_match(mid, model="blended")
            old_pred = m.get("prediction", {})
            if old_pred.get("model") == "rolling_blended":
                new_pred["model"] = "rolling_blended"
                new_pred["reason"] = old_pred.get("reason", new_pred["reason"])
            m["prediction"] = new_pred
            fixed += 1
        except Exception as e:
            print(f"  #{mid}: ERROR - {e}")

print(f"Recomputed predictions for {fixed} matches")

# Now recompute hit for ALL finished matches
def actual_outcome(m):
    if m.get("penalty_home") is not None and m.get("penalty_away") is not None:
        if m.get("winner"):
            return "home" if m["winner"] == m["home_team"] else "away"
        return "home" if int(m["penalty_home"]) > int(m["penalty_away"]) else "away"
    hs, aws = m.get("home_score"), m.get("away_score")
    if hs is None or aws is None:
        return None
    hs, aws = int(hs), int(aws)
    return "home" if hs > aws else ("draw" if hs == aws else "away")

def predicted_from_probs(probs):
    if sum(probs.values()) == 0:
        return None
    return max(probs, key=probs.get)

hit_recomputed = 0
for m in engine.matches:
    if m.get("status") != "finished":
        continue
    pred = m.get("prediction")
    if not pred:
        continue
    actual = actual_outcome(m)
    if actual is None:
        continue
    bp = {
        "home": float(pred.get("home_win_prob", 0) or 0),
        "draw": float(pred.get("draw_prob", 0) or 0),
        "away": float(pred.get("away_win_prob", 0) or 0),
    }
    predicted = predicted_from_probs(bp)
    hit = (predicted == actual)
    pred["hit"] = hit
    pred["predicted_outcome"] = predicted
    pred["actual_outcome"] = actual
    pred["score"] = 1.0 if hit else -1.0
    m["hit"] = hit
    m["score"] = pred["score"]
    # L1/L2 individual
    for mk in ("l1", "l2"):
        raw = pred.get(f"{mk}_pred", {})
        mp = {
            "home": float(raw.get("home_win_prob", 0) or 0),
            "draw": float(raw.get("draw_prob", 0) or 0),
            "away": float(raw.get("away_win_prob", 0) or 0),
        }
        if sum(mp.values()) > 0:
            mp_pred = predicted_from_probs(mp)
            pred[f"{mk}_hit"] = (mp_pred == actual)
            pred[f"{mk}_score"] = 1.0 if mp_pred == actual else -1.0
    hit_recomputed += 1

print(f"Recomputed hit for {hit_recomputed} finished matches")

# Save
with open(MATCHES_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"Saved to {MATCHES_PATH}")

# Verify: check discrepancy again
with open(MATCHES_PATH, "r", encoding="utf-8") as f:
    verify = json.load(f)

mismatches = 0
finished_count = 0
null_hits = 0
for m in verify["matches"]:
    if m.get("status") != "finished":
        continue
    finished_count += 1
    p = m.get("prediction", {})
    if p.get("hit") is None:
        null_hits += 1
    sp = {
        "home": p.get("home_win_prob", 0) or 0,
        "draw": p.get("draw_prob", 0) or 0,
        "away": p.get("away_win_prob", 0) or 0,
    }
    stored_pred = max(sp, key=sp.get) if sum(sp.values()) > 0 else None
    l1p = p.get("l1_pred", {})
    l2p = p.get("l2_pred", {})
    w = p.get("weights", {"l1": 0.5, "l2": 0.5})
    fp = {}
    for k, lk in [("home","home_win_prob"),("draw","draw_prob"),("away","away_win_prob")]:
        fp[k] = round(w.get("l1",0.5) * (l1p.get(lk, 0) or 0) + w.get("l2",0.5) * (l2p.get(lk, 0) or 0))
    fusion_pred = max(fp, key=fp.get) if sum(fp.values()) > 0 else None
    if stored_pred and fusion_pred and stored_pred != fusion_pred:
        mismatches += 1
        print(f"  STILL MISMATCH #{m['match_id']}: stored={stored_pred}({sp[stored_pred]}%) vs fusion={fusion_pred}({fp[fusion_pred]}%)")

print(f"\n=== FINAL VERIFICATION ===")
print(f"Finished matches: {finished_count}")
print(f"hit=null remaining: {null_hits}")
print(f"Stored vs Fusion mismatches: {mismatches}")