"""
Project_FIFA_WorldCup_2026_TW Engine
- 載入 104 場賽程資料
- 提供分組積分計算、賽果更新、預測比對
- 可被 dashboard 與通知腳本共用
- v2.2.13: 新增模型信任權重與融合預測 (L1 FIFA + L2 Elo)
- v2.3.0: 修正 update_score() winner 寫入邏輯，淘汰賽 PK/加時賽 winner 獨立寫入
- v2.3.1: 修正 #77/#78 隊伍順序、補上 #83-#88 winner 欄位、#88 PK=2-4、#86 ET=True、16強賽事隊伍更新
- v2.4.0: update_score() 自動計算 winner（修正核心缺陷）、新增 cross_validator.py 滾動式交叉驗證、rolling_update.py 整合管線
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

try:
    from .elo_model import predict_by_name
except ImportError:
    from elo_model import predict_by_name

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PREDICTIONS_DIR = BASE_DIR / "predictions"

FEEDBACK_SCHEMA = "v2"
MODEL_BLEND_BASELINE = 1.0


def load_json(filename: str) -> dict | list:
    with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


def load_feedback_weights() -> dict:
    """
    載入反饋權重，回傳 {match_id: {model: {"system": float, "user": float}}}。
    向後相容舊格式：若只有 feedback 欄位，視為 user score。
    """
    path = DATA_DIR / "user_model_feedback.json"
    if not path.exists():
        return {}
    try:
        data = load_json(str(path.relative_to(DATA_DIR)))
    except Exception:
        return {}
    weights = {}
    for entry in data.get("feedback", []):
        mid = entry.get("match_id")
        model = str(entry.get("model", "")).lower()
        if mid is None or model not in ("l1", "l2"):
            continue
        user_fb = entry.get("user") if "user" in entry else entry.get("feedback", 0.0)
        system_fb = entry.get("system", 0.0)
        if not isinstance(user_fb, (int, float)) or not isinstance(system_fb, (int, float)):
            continue
        weights.setdefault(mid, {})[model] = {
            "system": float(system_fb),
            "user": float(user_fb),
        }
    return weights


def save_feedback_weights(weights: dict, schema: str = FEEDBACK_SCHEMA) -> None:
    """儲存反饋權重到 user_model_feedback.json。"""
    entries = []
    for mid, models in sorted(weights.items(), key=lambda x: int(x[0])):
        for model, scores in models.items():
            entries.append({
                "match_id": int(mid),
                "model": model,
                "system": float(scores.get("system", 0.0)),
                "user": float(scores.get("user", 0.0)),
                "feedback": float(scores.get("user", 0.0)),  # 向後相容
                "timestamp": datetime.now().astimezone().isoformat(),
            })
    data = {
        "meta": {
            "schema": schema,
            "description": "system=根據命中與否自動 ±1，user=羅哥手動評價，total=system+user。用於計算 L1/L2 融合權重。",
            "last_updated": datetime.now().astimezone().isoformat(),
        },
        "feedback": entries,
    }
    save_json("user_model_feedback.json", data)


def save_json(filename: str, data: Any) -> None:
    with open(DATA_DIR / filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_predictions_db() -> dict:
    path = PREDICTIONS_DIR / "predictions_db.json"
    if not path.exists():
        return {
            "team_vectors": {},
            "player_vectors": {},
            "match_results": [],
            "stage_predictions": {},
            "last_updated": None
        }
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_predictions_db(db: dict) -> None:
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = PREDICTIONS_DIR / "predictions_db.json"
    db["last_updated"] = datetime.now().isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


class WorldCupEngine:
    # 類別級別的常量
    REBUILD_THRESHOLD_HOURS = 6  # 預測超過6小時視為過期
    KNOCKOUT_START_ID = 73  # 淘汰賽起始場次ID
    KNOCKOUT_END_ID = 104  # 淘汰賽結束場次ID

    def __init__(self):
        self.matches_data = load_json("matches_104.json")
        self.teams_data = load_json("teams.json")
        self.matches = self.matches_data["matches"]
        self.teams = {t["name_zh"]: t for t in self.teams_data["teams"]}
        self.predictions_db = load_predictions_db()
        self.feedback_weights = load_feedback_weights()
        # 記錄上次重建的權重，用於檢測變化
        self._last_blend_weights = self.get_model_blend_weights()
        self._last_rebuild_time = None

    def get_match(self, match_id: int) -> dict:
        for m in self.matches:
            if m["match_id"] == match_id:
                return m
        raise ValueError(f"Match {match_id} not found")

    def update_score(self, match_id: int, home_score: int, away_score: int,
                       extra_time: bool = False, penalty_home: int = None,
                       penalty_away: int = None, winner: str = None) -> dict:
        match = self.get_match(match_id)
        match["home_score"] = home_score
        match["away_score"] = away_score
        match["status"] = "finished"
        match["extra_time"] = extra_time
        if penalty_home is not None and penalty_away is not None:
            match["penalty_home"] = penalty_home
            match["penalty_away"] = penalty_away
            # PK 場合：自動計算 winner（若呼叫者未明確指定）
            if winner is None:
                if penalty_home > penalty_away:
                    winner = match["home_team"]
                else:
                    winner = match["away_team"]
            match["winner"] = winner
        else:
            match.pop("penalty_home", None)
            match.pop("penalty_away", None)
            # 自動計算 winner（若呼叫者未明確指定）
            if winner is None:
                if home_score > away_score:
                    winner = match["home_team"]
                elif away_score > home_score:
                    winner = match["away_team"]
                # 平局：小組賽 winner=null（正確），淘汰賽需外部數據
            if winner is not None:
                match["winner"] = winner
            elif match.get("stage") == "小組賽":
                match.pop("winner", None)  # 小組賽平局無 winner
            else:
                # 淘汰賽平局但無 PK 資料：保留現狀，數據可能缺失
                # 不刪除已有 winner（避免誤刪）
                pass
        self._save_matches()
        self._record_match_result(match)
        return match

    def _save_matches(self):
        save_json("matches_104.json", self.matches_data)

    def _save_feedback_weights(self):
        save_feedback_weights(self.feedback_weights)

    def _record_match_result(self, match: dict):
        """比賽結束後將結果寫入預測資料庫，用於滾動更新預測模型。"""
        db = self.predictions_db
        entry = {
            "match_id": match["match_id"],
            "date": match["date"],
            "stage": match["stage"],
            "group": match.get("group"),
            "home_team": match["home_team"],
            "away_team": match["away_team"],
            "home_score": match["home_score"],
            "away_score": match["away_score"],
            "extra_time": match.get("extra_time", False),
            "penalty_home": match.get("penalty_home"),
            "penalty_away": match.get("penalty_away"),
            "winner": match.get("winner"),
            "recorded_at": datetime.now().astimezone().isoformat()
        }
        # 避免重複寫入
        db["match_results"] = [r for r in db["match_results"] if r["match_id"] != match["match_id"]]
        db["match_results"].append(entry)
        self._update_team_vectors(match)
        save_predictions_db(db)

    def _update_team_vectors(self, match: dict):
        """根據比賽結果更新隊伍向量（滾動預測用）。"""
        db = self.predictions_db
        for team_key, team_name in [("home_team", match["home_team"]), ("away_team", match["away_team"])]:
            if team_name not in db["team_vectors"]:
                db["team_vectors"][team_name] = {
                    "matches_played": 0,
                    "wins": 0,
                    "draws": 0,
                    "losses": 0,
                    "goals_for": 0,
                    "goals_against": 0,
                    "attack_score": 50.0,
                    "defense_score": 50.0,
                    "form_score": 50.0,
                    "overall": 50.0
                }
            vec = db["team_vectors"][team_name]
            is_home = team_key == "home_team"
            gf = match["home_score"] if is_home else match["away_score"]
            ga = match["away_score"] if is_home else match["home_score"]
            vec["matches_played"] += 1
            vec["goals_for"] += gf
            vec["goals_against"] += ga
            if gf > ga:
                vec["wins"] += 1
            elif gf == ga:
                vec["draws"] += 1
            else:
                vec["losses"] += 1

            # 簡單向量更新：攻擊 + 防守 + 狀態
            vec["attack_score"] = min(99, vec["attack_score"] + (gf - 1) * 1.5)
            vec["defense_score"] = min(99, vec["defense_score"] + (2 - ga) * 1.5)
            win_rate = vec["wins"] / vec["matches_played"] if vec["matches_played"] else 0
            vec["form_score"] = 40 + win_rate * 60
            vec["overall"] = round((vec["attack_score"] + vec["defense_score"] + vec["form_score"]) / 3, 1)

    # ============================================================
    # 反饋與模型信任權重
    # ============================================================

    def _get_feedback_entry(self, match_id: int, model: str) -> dict:
        """取得或初始化某場某模型的反饋物件。"""
        if match_id not in self.feedback_weights:
            self.feedback_weights[match_id] = {}
        if model not in self.feedback_weights[match_id]:
            self.feedback_weights[match_id][model] = {"system": 0.0, "user": 0.0}
        return self.feedback_weights[match_id][model]

    def set_user_feedback(self, match_id: int, model: str, value: float, auto_rebuild: bool = True) -> dict:
        """
        設定羅哥手動反饋（只針對已結束比賽）。
        預設會自動觸發所有未來場次的預測重建。
        """
        match = self.get_match(match_id)
        if match.get("status") != "finished":
            raise ValueError(f"Match {match_id} is not finished; feedback is only allowed for finished matches")
        entry = self._get_feedback_entry(match_id, model)
        entry["user"] = float(value)
        self._save_feedback_weights()
        
        # 自動觸發重建（僅限未來場次）
        if auto_rebuild:
            self.rebuild_all_predictions()
        
        return entry

    def _set_system_feedback(self, match_id: int, model: str, value: float) -> dict:
        """設定系統自動反饋（命中 +1 / 未命中 -1）。"""
        entry = self._get_feedback_entry(match_id, model)
        entry["system"] = float(value)
        self._save_feedback_weights()
        return entry

    def _compute_system_feedback_for_match(self, match_id: int, model: str) -> float:
        """根據該模型原始預測與實際結果計算 system feedback。"""
        match = self.get_match(match_id)
        if match.get("status") != "finished":
            return 0.0
        pred = match.get("prediction")
        model_pred = None
        if pred:
            model_pred = pred.get(f"{model}_pred")
        if not model_pred:
            # 舊資料或尚未儲存原始預測：即時重算
            model_pred = self.predict_match_raw(match_id, model)
        probs = {
            "home": float(model_pred.get("home_win_prob", 0) or 0),
            "draw": float(model_pred.get("draw_prob", 0) or 0),
            "away": float(model_pred.get("away_win_prob", 0) or 0),
        }
        if sum(probs.values()) == 0:
            return 0.0
        predicted_outcome = max(probs, key=probs.get)
        actual_hs = int(match["home_score"])
        actual_aw = int(match["away_score"])
        # For knockout matches with PK, actual outcome is PK winner
        if match.get("penalty_home") is not None and match.get("penalty_away") is not None:
            if match.get("winner"):
                actual_outcome = "home" if match["winner"] == match["home_team"] else "away"
            else:
                actual_outcome = "home" if int(match["penalty_home"]) > int(match["penalty_away"]) else "away"
        elif actual_hs > actual_aw:
            actual_outcome = "home"
        elif actual_hs == actual_aw:
            actual_outcome = "draw"
        else:
            actual_outcome = "away"
        return 1.0 if predicted_outcome == actual_outcome else -1.0

    def compute_model_trust_scores(self) -> dict:
        """計算 L1/L2 累積信任分數（所有已結束場次的 system + user 總和）。"""
        scores = {"l1": 0.0, "l2": 0.0}
        for m in self.matches:
            mid = m["match_id"]
            if m.get("status") != "finished":
                continue
            for model in ("l1", "l2"):
                system_fb = self._compute_system_feedback_for_match(mid, model)
                user_fb = self.feedback_weights.get(mid, {}).get(model, {}).get("user", 0.0)
                scores[model] += system_fb + float(user_fb)
        return scores

    def get_model_blend_weights(self, scores: dict | None = None, baseline: float = MODEL_BLEND_BASELINE) -> dict:
        """把信任分數轉換為 L1/L2 融合權重（加 baseline 避免極端）。"""
        if scores is None:
            scores = self.compute_model_trust_scores()
        l1 = scores.get("l1", 0.0) + baseline
        l2 = scores.get("l2", 0.0) + baseline
        total = l1 + l2
        if total <= 0:
            return {"l1": 0.5, "l2": 0.5}
        return {"l1": l1 / total, "l2": l2 / total}

    # ============================================================
    # 預測邏輯
    # ============================================================

    def predict_match_raw(self, match_id: int, model: str) -> dict:
        """產生原始 L1 或 L2 預測（不受融合權重影響）。"""
        if model not in ("l1", "l2"):
            raise ValueError("model must be 'l1' or 'l2' for raw prediction")
        match = self.get_match(match_id)
        home_name = match["home_team"]
        away_name = match["away_team"]

        if model == "l2":
            elo_probs = predict_by_name(home_name, away_name)
            if elo_probs:
                home_rank = self.teams.get(home_name, {}).get("fifa_ranking", 100)
                away_rank = self.teams.get(away_name, {}).get("fifa_ranking", 100)
                home_expected = max(0.5, 1.0 + (100 - home_rank) * 0.02 + elo_probs["home"] * 1.5 - 0.75)
                away_expected = max(0.5, 1.0 + (100 - away_rank) * 0.02 + elo_probs["away"] * 1.5 - 0.75)
                home_score_pred = round(home_expected)
                away_score_pred = round(away_expected)
                home_win_prob = round(elo_probs["home"] * 100)
                draw_prob = round(elo_probs["draw"] * 100)
                away_win_prob = round(elo_probs["away"] * 100)
                return {
                    "match_id": match_id,
                    "home_team": home_name,
                    "away_team": away_name,
                    "home_score_pred": home_score_pred,
                    "away_score_pred": away_score_pred,
                    "home_win_prob": home_win_prob,
                    "draw_prob": draw_prob,
                    "away_win_prob": away_win_prob,
                    "model": "l2",
                    "reason": f"L2 Elo 模型 ({home_name} vs {away_name})",
                }
            # Elo 資料缺失時 fallback 到 L1

        # L1: FIFA 排名 + 隊伍向量
        home = self.teams.get(home_name, {})
        away = self.teams.get(away_name, {})
        home_vec = self.predictions_db["team_vectors"].get(home_name, {"overall": 50, "attack_score": 50, "defense_score": 50})
        away_vec = self.predictions_db["team_vectors"].get(away_name, {"overall": 50, "attack_score": 50, "defense_score": 50})

        home_rank = home.get("fifa_ranking", 100)
        away_rank = away.get("fifa_ranking", 100)
        rank_factor = (away_rank - home_rank) * 0.3
        vector_factor = (home_vec["overall"] - away_vec["overall"]) * 0.5
        home_advantage = 3.0

        home_expected = max(0.5, 1.2 + (rank_factor + vector_factor + home_advantage) / 30)
        away_expected = max(0.5, 1.0 + (-rank_factor - vector_factor) / 30)

        home_score_pred = round(home_expected)
        away_score_pred = round(away_expected)

        total = home_expected + away_expected + 0.5
        home_win_prob = round(home_expected / total * 100)
        away_win_prob = round(away_expected / total * 100)
        draw_prob = max(0, 100 - home_win_prob - away_win_prob)

        return {
            "match_id": match_id,
            "home_team": home_name,
            "away_team": away_name,
            "home_score_pred": home_score_pred,
            "away_score_pred": away_score_pred,
            "home_win_prob": home_win_prob,
            "draw_prob": draw_prob,
            "away_win_prob": away_win_prob,
            "model": "l1",
            "reason": f"L1 FIFA 排名模型 ({home_rank} vs {away_rank})",
        }

    def predict_match(self, match_id: int, model: str = "blended") -> dict:
        """
        賽前預測。
        - model='l1': 原始 FIFA 排名模型
        - model='l2': 原始 Elo 模型
        - model='blended' (預設): 根據累積信任分數融合 L1/L2
        """
        if model in ("l1", "l2"):
            return self.predict_match_raw(match_id, model)

        # blended: 融合 L1 / L2
        l1 = self.predict_match_raw(match_id, "l1")
        l2 = self.predict_match_raw(match_id, "l2")
        scores = self.compute_model_trust_scores()
        weights = self.get_model_blend_weights(scores)

        home_win_prob = round(l1["home_win_prob"] * weights["l1"] + l2["home_win_prob"] * weights["l2"])
        draw_prob = round(l1["draw_prob"] * weights["l1"] + l2["draw_prob"] * weights["l2"])
        away_win_prob = round(l1["away_win_prob"] * weights["l1"] + l2["away_win_prob"] * weights["l2"])
        # 歸一化到 100%
        total_prob = home_win_prob + draw_prob + away_win_prob
        if total_prob != 100 and total_prob > 0:
            home_win_prob = round(home_win_prob * 100 / total_prob)
            draw_prob = round(draw_prob * 100 / total_prob)
            away_win_prob = 100 - home_win_prob - draw_prob

        home_score_pred = round(l1["home_score_pred"] * weights["l1"] + l2["home_score_pred"] * weights["l2"])
        away_score_pred = round(l1["away_score_pred"] * weights["l1"] + l2["away_score_pred"] * weights["l2"])

        return {
            "match_id": match_id,
            "home_team": l1["home_team"],
            "away_team": l1["away_team"],
            "home_score_pred": home_score_pred,
            "away_score_pred": away_score_pred,
            "home_win_prob": home_win_prob,
            "draw_prob": draw_prob,
            "away_win_prob": away_win_prob,
            "model": "blended",
            "weights": weights,
            "trust_scores": scores,
            "reason": f"融合預測 L1={weights['l1']:.1%} / L2={weights['l2']:.1%}",
            "l1_pred": l1,
            "l2_pred": l2,
        }

    def set_prediction(self, match_id: int, home_pred: int = None, away_pred: int = None, reason: str = "", model: str = "blended") -> dict:
        """產生並儲存預測；預設為融合預測，同時保留原始 L1/L2 預測歷程。"""
        if home_pred is None or away_pred is None:
            pred = self.predict_match(match_id, model=model)
            home_pred = pred["home_score_pred"]
            away_pred = pred["away_score_pred"]
            reason = pred["reason"]
        match = self.get_match(match_id)
        match["prediction"] = {
            "home_score_pred": home_pred,
            "away_score_pred": away_pred,
            "home_win_prob": pred.get("home_win_prob", 0),
            "draw_prob": pred.get("draw_prob", 0),
            "away_win_prob": pred.get("away_win_prob", 0),
            "reason": reason,
            "model": model,
            "hit": None,
        }
        # 融合預測時保留原始模型預測與權重
        if model == "blended":
            if "l1_pred" in pred:
                match["prediction"]["l1_pred"] = pred["l1_pred"]
            if "l2_pred" in pred:
                match["prediction"]["l2_pred"] = pred["l2_pred"]
            if "trust_scores" in pred:
                match["prediction"]["trust_scores"] = pred["trust_scores"]
            if "weights" in pred:
                match["prediction"]["weights"] = pred["weights"]
        self._save_matches()

        # 追加預測歷程到 predictions_db（融合預測才記錄，避免重複）
        if model == "blended":
            rec = {
                "match_id": match_id,
                "home_score_pred": home_pred,
                "away_score_pred": away_pred,
                "home_win_prob": pred.get("home_win_prob", 0),
                "draw_prob": pred.get("draw_prob", 0),
                "away_win_prob": pred.get("away_win_prob", 0),
                "l1_pred": pred.get("l1_pred"),
                "l2_pred": pred.get("l2_pred"),
                "trust_scores": pred.get("trust_scores"),
                "weights": pred.get("weights"),
                "reason": reason,
                "model": model,
                "created_at": datetime.now().astimezone().isoformat(),
            }
            self.predictions_db.setdefault("match_predictions", [])
            self.predictions_db["match_predictions"] = [
                r for r in self.predictions_db["match_predictions"]
                if not (r["match_id"] == match_id and r.get("model") == model)
            ]
            self.predictions_db["match_predictions"].append(rec)
            save_predictions_db(self.predictions_db)

        return match["prediction"]

    @staticmethod
    def _predicted_outcome_from_probs(probs: dict) -> str | None:
        if sum(probs.values()) == 0:
            return None
        return max(probs, key=probs.get)

    @staticmethod
    def _actual_outcome_from_score(home_score: int, away_score: int) -> str:
        if home_score > away_score:
            return "home"
        elif home_score == away_score:
            return "draw"
        else:
            return "away"

    def check_prediction(self, match_id: int) -> dict | None:
        """
        統一計分邏輯：
        - 以融合預測機率最高的結果為權威預測，判定命中與否。
        - 同時對 L1 / L2 分別計算 system feedback（命中 +1 / 未命中 -1）。
        比數預測僅供參考，不納入計分。
        """
        match = self.get_match(match_id)
        pred = match.get("prediction")
        if not pred or match.get("home_score") is None:
            return None
        actual_hs = int(match["home_score"])
        actual_aw = int(match["away_score"])
        # For knockout matches with PK, the actual outcome is determined by PK winner
        if match.get("penalty_home") is not None and match.get("penalty_away") is not None:
            if match.get("winner"):
                actual_outcome = "home" if match["winner"] == match["home_team"] else "away"
            else:
                actual_outcome = "home" if int(match["penalty_home"]) > int(match["penalty_away"]) else "away"
        else:
            actual_outcome = self._actual_outcome_from_score(actual_hs, actual_aw)

        # 融合預測結果
        blended_probs = {
            "home": float(pred.get("home_win_prob", 0) or 0),
            "draw": float(pred.get("draw_prob", 0) or 0),
            "away": float(pred.get("away_win_prob", 0) or 0),
        }
        if sum(blended_probs.values()) == 0:
            # 若機率全為 0，回退到比數預測判斷勝方
            hs = pred.get("home_score_pred")
            aw = pred.get("away_score_pred")
            if hs is not None and aw is not None:
                if hs > aw:
                    blended_probs["home"] = 1
                elif aw > hs:
                    blended_probs["away"] = 1
                else:
                    blended_probs["draw"] = 1
        predicted_outcome = self._predicted_outcome_from_probs(blended_probs)

        hit = bool(predicted_outcome) and predicted_outcome == actual_outcome
        score = 1.0 if hit else -1.0
        pred["hit"] = hit
        pred["score"] = score
        pred["predicted_outcome"] = predicted_outcome
        pred["actual_outcome"] = actual_outcome
        match["hit"] = hit
        match["score"] = score

        # 對 L1 / L2 分別計算 system feedback
        for model in ("l1", "l2"):
            system_score = self._compute_system_feedback_for_match(match_id, model)
            self._set_system_feedback(match_id, model, system_score)
            pred[f"{model}_hit"] = system_score > 0
            pred[f"{model}_score"] = system_score
            # 若該模型原始預測尚未儲存，補上
            if f"{model}_pred" not in pred:
                raw_pred = self.predict_match_raw(match_id, model)
                pred[f"{model}_pred"] = raw_pred

        self._save_feedback_weights()
        self._save_matches()
        return pred

    def check_all_finished_predictions(self) -> dict:
        """對所有已結束且尚未正確計分的場次重新執行 check_prediction，並補上缺失預測。"""
        updated = 0
        for m in self.matches:
            if m.get("status") != "finished":
                continue
            if m.get("home_score") is None or m.get("away_score") is None:
                continue
            # 若已結束但沒有預測，先建立融合預測
            if not m.get("prediction"):
                self.set_prediction(m["match_id"])
            pred = m.get("prediction")
            if not pred:
                continue
            # 若已有完整計分與 system feedback 則跳過
            if (
                pred.get("hit") is not None
                and pred.get("score") is not None
                and pred.get("predicted_outcome") is not None
                and pred.get("actual_outcome") is not None
                and pred.get("l1_score") is not None
                and pred.get("l2_score") is not None
            ):
                continue
            self.check_prediction(m["match_id"])
            updated += 1
        self._save_matches()
        return {"updated": updated}

    def generate_stage_predictions(self, stage: str) -> dict:
        """產生各階段預測，寫入 predictions_db。"""
        db = self.predictions_db
        if stage == "小組賽":
            result = self._predict_group_stage(db)
        elif stage == "32強":
            result = self._predict_32_stage(db)
        elif stage == "16強":
            result = self._predict_16_stage(db)
        elif stage == "8強":
            result = self._predict_8_stage(db)
        elif stage == "4強":
            result = self._predict_4_stage(db)
        elif stage == "冠亞季軍":
            result = self._predict_finals(db)
        else:
            result = {}
        db["stage_predictions"][stage] = result
        save_predictions_db(db)
        return result

    def _predict_group_stage(self, db: dict) -> dict:
        groups = {}
        for m in self.matches:
            if m.get("group"):
                groups.setdefault(m["group"], []).append(m)
        result = {}
        for g, matches in groups.items():
            standings = self.group_standings(g)
            result[g] = [
                {
                    "rank": i + 1,
                    "team": s["team"],
                    "flag": self.teams.get(s["team"], {}).get("flag", ""),
                    "pts": s["pts"],
                    "prob": round(80 - i * 25, 1)
                }
                for i, s in enumerate(standings)
            ]
        return result

    def _get_top_teams(self, n: int) -> list[dict]:
        all_teams = list(self.teams.values())
        # 綜合 FIFA 排名 + 已累積向量
        scored = []
        for t in all_teams:
            name = t["name_zh"]
            rank = t.get("fifa_ranking", 100)
            vec = self.predictions_db["team_vectors"].get(name, {"overall": 50})
            overall = vec.get("overall", 50)
            score = overall * 0.6 + (100 - rank) * 0.4
            scored.append({"team": name, "flag": t.get("flag", ""), "rank": rank, "score": round(score, 1)})
        scored.sort(key=lambda x: -x["score"])
        return scored[:n]

    def _predict_32_stage(self, db: dict) -> dict:
        return {"qualified": self._get_top_teams(32)}

    def _predict_16_stage(self, db: dict) -> dict:
        return {"qualified": self._get_top_teams(16)}

    def _predict_8_stage(self, db: dict) -> dict:
        return {"qualified": self._get_top_teams(8)}

    def _predict_4_stage(self, db: dict) -> dict:
        return {"qualified": self._get_top_teams(4)}

    def _predict_finals(self, db: dict) -> dict:
        top3 = self._get_top_teams(3)
        return {
            "champion": top3[0] if len(top3) > 0 else None,
            "runner_up": top3[1] if len(top3) > 1 else None,
            "third_place": top3[2] if len(top3) > 2 else None
        }

    def group_standings(self, group: str) -> list[dict]:
        matches = [m for m in self.matches if m.get("group") == group]
        standings = {}
        for m in matches:
            for team_key in ("home_team", "away_team"):
                team = m[team_key]
                if team not in standings:
                    standings[team] = {"team": team, "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0}
        for m in matches:
            home, away = m["home_team"], m["away_team"]
            hs = m.get("home_score")
            aws = m.get("away_score")
            if hs is None or aws is None:
                continue
            standings[home]["gf"] += hs
            standings[home]["ga"] += aws
            standings[away]["gf"] += aws
            standings[away]["ga"] += hs
            standings[home]["p"] += 1
            standings[away]["p"] += 1
            if hs > aws:
                standings[home]["w"] += 1
                standings[home]["pts"] += 3
                standings[away]["l"] += 1
            elif hs == aws:
                standings[home]["d"] += 1
                standings[away]["d"] += 1
                standings[home]["pts"] += 1
                standings[away]["pts"] += 1
            else:
                standings[away]["w"] += 1
                standings[away]["pts"] += 3
                standings[home]["l"] += 1
        return sorted(standings.values(), key=lambda x: (-x["pts"], -(x["gf"]-x["ga"]), x["team"]))

    def upcoming_matches(self, hours: int = 24) -> list[dict]:
        now = datetime.now()
        result = []
        for m in self.matches:
            if m.get("status") == "finished":
                continue
            dt = datetime.strptime(f"{m['date']} {m['time_taiwan']}", "%Y-%m-%d %H:%M")
            if now <= dt <= now + timedelta(hours=hours):
                result.append(m)
        return result

    def auto_predictions_for_upcoming(self, hours: int = 48) -> list[dict]:
        """為即將到來的比賽自動產生融合預測。"""
        predictions = []
        for m in self.upcoming_matches(hours):
            if m.get("prediction"):
                continue
            pred = self.set_prediction(m["match_id"])
            predictions.append(pred)
        return predictions

    def ensure_all_predictions(self) -> list[dict]:
        """為所有尚未產生預測且未結束的比賽建立融合預測。"""
        predictions = []
        for m in self.matches:
            if m.get("status") == "finished":
                continue
            if m.get("prediction"):
                continue
            pred = self.set_prediction(m["match_id"])
            predictions.append(pred)
        return predictions

    def prediction_is_stale(self, match_id: int, threshold_hours: int = None) -> bool:
        """
        檢查指定場次的預測是否過期。
        檢查條件：
        1. 預測時間超過閾值（預設6小時）
        2. 信任權重有顯著變化
        """
        if threshold_hours is None:
            threshold_hours = self.REBUILD_THRESHOLD_HOURS
        
        match = self.get_match(match_id)
        pred = match.get("prediction")
        
        if not pred:
            return True  # 沒有預測視為需要重建
        
        # 檢查最後預測時間
        last_pred_time = None
        # 嘗試從預測歷程中找最後一次該場次的預測時間
        for rec in self.predictions_db.get("match_predictions", []):
            if rec.get("match_id") == match_id and rec.get("model") == "blended":
                created_at = rec.get("created_at")
                if created_at:
                    try:
                        rec_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        if last_pred_time is None or rec_time > last_pred_time:
                            last_pred_time = rec_time
                    except:
                        pass
        
        # 如果沒有找到歷程記錄，視為過期
        if last_pred_time is None:
            return True
        
        # 檢查時間閾值
        time_diff = datetime.now().astimezone() - last_pred_time
        if time_diff > timedelta(hours=threshold_hours):
            return True
        
        # 檢查信任權重是否變化
        current_weights = self.get_model_blend_weights()
        if self._last_blend_weights:
            l1_diff = abs(current_weights.get("l1", 0.5) - self._last_blend_weights.get("l1", 0.5))
            l2_diff = abs(current_weights.get("l2", 0.5) - self._last_blend_weights.get("l2", 0.5))
            if l1_diff > 0.05 or l2_diff > 0.05:  # 權重變化超過5%視為顯著
                return True
        
        return False

    def should_rebuild(self, match_id: int = None) -> dict:
        """
        綜合判斷是否需要自動重建預測。
        回傳包含判斷結果與原因的 dict。
        """
        reasons = []
        should_rebuild_flag = False
        
        # 檢查信任權重變化
        current_weights = self.get_model_blend_weights()
        if self._last_blend_weights:
            l1_diff = abs(current_weights.get("l1", 0.5) - self._last_blend_weights.get("l1", 0.5))
            l2_diff = abs(current_weights.get("l2", 0.5) - self._last_blend_weights.get("l2", 0.5))
            if l1_diff > 0.05 or l2_diff > 0.05:
                reasons.append(f"模型權重變化顯著 (L1: {l1_diff:.1%}, L2: {l2_diff:.1%})")
                should_rebuild_flag = True
        
        # 檢查時間閾值
        if match_id:
            if self.prediction_is_stale(match_id):
                reasons.append(f"場次 {match_id} 預測超過 {self.REBUILD_THRESHOLD_HOURS} 小時")
                should_rebuild_flag = True
        else:
            # 檢查是否有任何未結束場次過期
            stale_count = 0
            for m in self.matches:
                if m.get("status") != "finished" and self.prediction_is_stale(m["match_id"]):
                    stale_count += 1
            if stale_count > 0:
                reasons.append(f"{stale_count} 場未結束比賽預測過期")
                should_rebuild_flag = True
        
        # 檢查上次重建時間
        if self._last_rebuild_time:
            time_since_rebuild = datetime.now().astimezone() - self._last_rebuild_time
            if time_since_rebuild > timedelta(hours=self.REBUILD_THRESHOLD_HOURS):
                reasons.append(f"距上次重建已超過 {self.REBUILD_THRESHOLD_HOURS} 小時")
                should_rebuild_flag = True
        
        return {
            "should_rebuild": should_rebuild_flag,
            "reasons": reasons,
            "current_weights": current_weights,
            "last_rebuild_time": self._last_rebuild_time.isoformat() if self._last_rebuild_time else None
        }

    def rebuild_all_predictions(self, force: bool = False) -> list[dict]:
        """
        重新計算所有未結束場次的融合預測（覆蓋舊預測）。
        
        Args:
            force: 是否強制重建，忽略過期檢查
        """
        predictions = []
        rebuilt_count = 0
        
        for m in self.matches:
            if m.get("status") == "finished":
                continue
            
            match_id = m["match_id"]
            
            # 若非強制模式，檢查是否真正需要重建
            if not force and not self.prediction_is_stale(match_id):
                continue
            
            # 執行預測
            pred = self.set_prediction(match_id)
            predictions.append({
                "match_id": match_id,
                "home_team": m.get("home_team"),
                "away_team": m.get("away_team"),
                "prediction": pred
            })
            rebuilt_count += 1
        
        # 更新重建記錄
        self._last_rebuild_time = datetime.now().astimezone()
        self._last_blend_weights = self.get_model_blend_weights()
        
        # 保存更新後的資料
        self._save_matches()
        
        return {
            "rebuilt_count": rebuilt_count,
            "predictions": predictions,
            "timestamp": self._last_rebuild_time.isoformat(),
            "current_weights": self._last_blend_weights
        }

    def _get_group_standings_with_third_place(self) -> dict:
        """
        計算所有小組的積分榜，包含第三名資訊。
        回傳格式: {"A": [{team, pts, gd, gf}, ...], "third_place": [...]}
        """
        groups = {}
        third_place_teams = []
        
        # 收集所有小組賽結果
        for m in self.matches:
            if m.get("stage") == "小組賽" and m.get("group"):
                group = m["group"]
                if group not in groups:
                    groups[group] = []
                groups[group].append(m)
        
        standings_by_group = {}
        for group, matches in groups.items():
            standings = self.group_standings(group)
            standings_by_group[group] = standings
            
            # 收集第三名球隊（如果已完成足夠場次）
            if len(standings) >= 3:
                third = standings[2]
                # 檢查該組是否已完成所有比賽
                played_matches = sum(1 for m in matches if m.get("status") == "finished")
                if played_matches >= 3:  # 每組3場比賽
                    third_place_teams.append({
                        "team": third["team"],
                        "group": group,
                        "pts": third["pts"],
                        "gd": third["gf"] - third["ga"],
                        "gf": third["gf"],
                        "rank_in_group": 3
                    })
        
        # 按積分、淨勝球、進球數排序第三名
        third_place_teams.sort(key=lambda x: (-x["pts"], -x["gd"], -x["gf"]))
        
        return {
            "group_standings": standings_by_group,
            "third_place": third_place_teams
        }

    def _determine_knockout_teams(self) -> dict:
        """
        根據小組賽結果確定淘汰賽晉級隊伍。
        回傳格式包含各組前2名和8支最佳第三名。
        """
        standings_data = self._get_group_standings_with_third_place()
        group_standings = standings_data["group_standings"]
        all_third_place = standings_data["third_place"]
        
        result = {
            "group_winners": {},  # 各組第一名
            "group_runners": {},  # 各組第二名
            "best_third": [],     # 8支最佳第三名
            "is_complete": False   # 小組賽是否全部完成
        }
        
        # 檢查小組賽完成狀況
        total_finished = 0
        total_matches = 0
        
        for group, standings in group_standings.items():
            # 獲取該組所有比賽
            group_matches = [m for m in self.matches if m.get("group") == group]
            total_matches += len(group_matches)
            total_finished += sum(1 for m in group_matches if m.get("status") == "finished")
            
            if len(standings) >= 2:
                result["group_winners"][group] = standings[0]["team"]
                result["group_runners"][group] = standings[1]["team"]
        
        # 取前8名最佳第三名
        result["best_third"] = all_third_place[:8]
        
        # 檢查是否所有小組賽完成（12組，每組3場）
        result["is_complete"] = total_finished >= total_matches and total_matches > 0
        result["completion_ratio"] = f"{total_finished}/{total_matches}"
        
        return result

    def _map_team_placeholder(self, placeholder: str, knockout_teams: dict) -> str | None:
        """
        將佔位符（如 "A組第一名"）映射到實際隊伍名稱。
        若無法映射則回傳 None。
        """
        placeholder = placeholder.strip()
        
        # 若已經是具體隊伍名稱（非佔位符），直接回傳
        if "組" not in placeholder and "第" not in placeholder:
            return placeholder
        
        # 直接對應組別排名
        group_rank_map = {
            "第一名": "group_winners",
            "第二名": "group_runners"
        }
        
        for rank_suffix, key in group_rank_map.items():
            if rank_suffix in placeholder:
                group = placeholder.split("組")[0]
                teams_dict = knockout_teams.get(key, {})
                return teams_dict.get(group)
        
        # 處理最佳第三名佔位符（如 "A/B/C/D組第三名"）
        if "組第三名" in placeholder:
            # 解析可能的組別
            possible_groups = placeholder.replace("組第三名", "").split("/")
            best_third = knockout_teams.get("best_third", [])
            
            # 按優先順序找符合組別的第三名
            for third_team_info in best_third:
                team_group = third_team_info.get("group")
                if team_group in possible_groups:
                    return third_team_info.get("team")
            
            # 若沒找到完全符合的，回傳最佳第三名中的第一個
            if best_third:
                return best_third[0].get("team")
        
        return None

    def rebuild_knockout_predictions(self, force: bool = False) -> dict:
        """
        專門處理 #73-#104 淘汰賽的預測重建。
        根據小組賽實際結果確定晉級隊伍，更新對戰組合並重算預測。
        
        Args:
            force: 是否強制重建，即使小組賽未完成
        """
        # 確定晉級隊伍
        knockout_teams = self._determine_knockout_teams()
        
        if not force and not knockout_teams["is_complete"]:
            return {
                "status": "skipped",
                "reason": "小組賽尚未全部完成",
                "completion": knockout_teams["completion_ratio"],
                "knockout_teams": knockout_teams
            }
        
        # 收集需要更新的淘汰賽場次
        knockout_matches = [
            m for m in self.matches 
            if self.KNOCKOUT_START_ID <= m["match_id"] <= self.KNOCKOUT_END_ID
            and m.get("status") != "finished"
        ]
        
        updated_matches = []
        skipped_matches = []
        
        for match in knockout_matches:
            match_id = match["match_id"]
            home_placeholder = match.get("home_team", "")
            away_placeholder = match.get("away_team", "")
            
            # 解析佔位符
            home_team = self._map_team_placeholder(home_placeholder, knockout_teams)
            away_team = self._map_team_placeholder(away_placeholder, knockout_teams)
            
            # 檢查是否成功解析
            if home_team and away_team:
                # 更新隊伍名稱
                old_home = match["home_team"]
                old_away = match["away_team"]
                
                if old_home != home_team or old_away != away_team:
                    match["home_team"] = home_team
                    match["away_team"] = away_team
                    
                    # 清除舊預測（強制重新計算）
                    if "prediction" in match:
                        del match["prediction"]
                    
                    updated_matches.append({
                        "match_id": match_id,
                        "old": {"home": old_home, "away": old_away},
                        "new": {"home": home_team, "away": away_team}
                    })
                
                # 重新計算預測
                if not match.get("prediction") or force or self.prediction_is_stale(match_id):
                    try:
                        pred = self.set_prediction(match_id)
                        # 找到對應的更新記錄並添加預測
                        for rec in updated_matches:
                            if rec["match_id"] == match_id:
                                rec["prediction"] = pred
                    except Exception as e:
                        skipped_matches.append({
                            "match_id": match_id,
                            "reason": f"預測計算失敗: {str(e)}"
                        })
            else:
                # 無法解析佔位符：對 #89 以後使用勝方/敗方佔位符，可保留現有預測不處理
                missing = []
                if not home_team:
                    missing.append(f"主隊: {home_placeholder}")
                if not away_team:
                    missing.append(f"客隊: {away_placeholder}")
                skipped_matches.append({
                    "match_id": match_id,
                    "reason": f"尚無法確定晉級隊伍 ({', '.join(missing)})"
                })
        
        # 保存更新
        if updated_matches:
            self._save_matches()
        
        # 更新重建時間
        self._last_rebuild_time = datetime.now().astimezone()
        self._last_blend_weights = self.get_model_blend_weights()
        
        return {
            "status": "success",
            "timestamp": self._last_rebuild_time.isoformat(),
            "knockout_teams": knockout_teams,
            "updated_matches": updated_matches,
            "updated_count": len(updated_matches),
            "skipped_matches": skipped_matches,
            "skipped_count": len(skipped_matches),
            "current_weights": self._last_blend_weights
        }

    def auto_rebuild_if_needed(self) -> dict:
        """
        自動檢查並執行必要的預測重建。
        整合小組賽和淘汰賽的重建邏輯。
        """
        result = {
            "rebuilt_group_stage": False,
            "rebuilt_knockout": False,
            "group_result": None,
            "knockout_result": None
        }
        
        # 檢查是否需要重建
        should_check = self.should_rebuild()
        
        if should_check["should_rebuild"]:
            # 1. 先重建小組賽預測
            group_result = self.rebuild_all_predictions()
            if group_result["rebuilt_count"] > 0:
                result["rebuilt_group_stage"] = True
                result["group_result"] = group_result
            
            # 2. 重建淘汰賽（根據小組賽結果）
            knockout_result = self.rebuild_knockout_predictions()
            if knockout_result.get("status") == "success" and knockout_result.get("updated_count", 0) > 0:
                result["rebuilt_knockout"] = True
                result["knockout_result"] = knockout_result
        
        result["should_rebuild_check"] = should_check
        return result


if __name__ == "__main__":
    engine = WorldCupEngine()
    print("總場次:", len(engine.matches))
    # 啟動時校正所有已結束場次計分與 system feedback
    result = engine.check_all_finished_predictions()
    if result.get("updated"):
        print("已重新校正場次:", result["updated"])
    # 確保所有未結束場次都有融合預測
    new_preds = engine.ensure_all_predictions()
    if new_preds:
        print("新增預測場次:", len(new_preds))
    print("模型信任分數:", engine.compute_model_trust_scores())
    print("模型融合權重:", engine.get_model_blend_weights())
    print("下一場內即將開賽:", engine.upcoming_matches(48))
