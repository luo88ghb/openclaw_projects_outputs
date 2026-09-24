"""
Time-correction scheduler for FIFA World Cup 2026 auto-updates.

Scans matches_104.json against Asia/Taipei (UTC+8) current time.
Triggers an update at: match kickoff time + 150 minutes.
On trigger:
  1. Generate pre-match prediction for the match if not already set.
  2. Scrape Wikipedia for the match result.
  3. If no score yet, retry every 5 minutes up to 60 minutes.
  4. Update matches_104.json with score/status.
  5. Mark match with a `scrape_checked` flag ONLY when score was found,
     so missed scores can be retried by future backfills.
  6. Check prediction hit using probability-based outcome.
  7. Notify dashboard via SSE and Telegram.
  8. Compute next trigger from the next upcoming match + 150 minutes.
  9. After each update cycle, trigger rebuild_all_predictions().
     If group-stage results caused a knockout-field change (#73-#104),
     rebuild_knockout_predictions() is called for round-of-16 / quarter / semi / final.

On startup, an automatic backfill scans all matches whose trigger time has
passed and that are not yet marked as checked/finished, then attempts to
fetch their results from Wikipedia.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# Allow importing sibling engine modules
BASE_DIR = Path(__file__).resolve().parent.parent
ENGINE_DIR = BASE_DIR / "engine"
sys.path.insert(0, str(ENGINE_DIR))

from worldcup_engine import WorldCupEngine
from telegram_notifier import (
    notify_match_result,
    notify_upcoming,
    notify_daily_pre_match,
    notify_daily_post_match,
)
from wiki_scraper import get_match_result, get_match_result_multi_source

DATA_DIR = BASE_DIR / "data"
PREDICTIONS_DIR = BASE_DIR / "predictions"
SSE_CLIENTS_FILE = PREDICTIONS_DIR / "sse_clients.json"

# ── Knockout match IDs: Round-of-16 (73-80), Quarter (81-88), Semi (89-96), Final (97-104) ──
KNOCKOUT_MATCH_IDS = set(range(73, 105))

# ── Rebuild debounce ─────────────────────────────────────────────────────────────────────────
# Minimum interval between automatic rebuild_all_predictions() calls (seconds).
# Prevents rapid successive rebuilds when multiple matches update in quick succession.
AUTO_REBUILD_INTERVAL_SECONDS = 300  # 5 minutes

_last_auto_rebuild_time = 0.0  # module-level state survives across scheduler cycles


def _load_previous_knockout_teams() -> set[str]:
    """Load previously cached knockout teams to detect group-stage changes."""
    cache_file = PREDICTIONS_DIR / "knockout_teams_cache.json"
    try:
        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(data.get("teams", []))
    except Exception:
        return set()


def _save_knockout_teams(teams: set[str]):
    """Persist current knockout teams for next-change detection."""
    cache_file = PREDICTIONS_DIR / "knockout_teams_cache.json"
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"teams": sorted(teams)}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Scheduler] Failed to save knockout teams cache: {e}", flush=True)


def _get_knockout_teams_from_engine(engine: WorldCupEngine) -> set[str]:
    """Derive the current set of teams that have qualified for the knockout stage."""
    teams = set()
    for m in engine.matches:
        if m.get("match_id", 0) not in KNOCKOUT_MATCH_IDS:
            continue
        home = m.get("home_team", "")
        away = m.get("away_team", "")
        status = m.get("status")
        home_score = m.get("home_score")
        away_score = m.get("away_score")
        if status == "finished" and home_score is not None:
            # Winner advances
            winner = home if home_score > away_score else (away if away_score > home_score else "")
            if winner:
                teams.add(winner)
        else:
            # Unfinished knockout match – both teams are still in contention
            if home:
                teams.add(home)
            if away:
                teams.add(away)
    return teams
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# Allow importing sibling engine modules
BASE_DIR = Path(__file__).resolve().parent.parent
ENGINE_DIR = BASE_DIR / "engine"
sys.path.insert(0, str(ENGINE_DIR))

from worldcup_engine import WorldCupEngine
from telegram_notifier import (
    notify_match_result,
    notify_upcoming,
    notify_daily_pre_match,
    notify_daily_post_match,
)
from wiki_scraper import get_match_result, get_match_result_multi_source

DATA_DIR = BASE_DIR / "data"
PREDICTIONS_DIR = BASE_DIR / "predictions"
SSE_CLIENTS_FILE = PREDICTIONS_DIR / "sse_clients.json"

DAILY_PRE_NOTIFY = os.environ.get("DAILY_PRE_NOTIFY", "1") == "1"
DAILY_POST_NOTIFY = os.environ.get("DAILY_POST_NOTIFY", "1") == "1"

# SSE notification endpoint URL
SSE_NOTIFY_URL = "http://localhost:8765/notify-update"

# Retry configuration when Wikipedia has no score yet
RETRY_DELAY_SECONDS = 300  # 5 minutes
MAX_RETRY_MINUTES = 60


def load_matches_data():
    path = DATA_DIR / "matches_104.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_matches_data(data: dict):
    path = DATA_DIR / "matches_104.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def taipei_now():
    """Return current aware datetime in Asia/Taipei (UTC+8)."""
    return datetime.now().astimezone()


def match_datetime(m: dict) -> datetime:
    dt = datetime.strptime(f"{m['date']} {m['time_taiwan']}", "%Y-%m-%d %H:%M")
    tz = dt.astimezone().tzinfo
    return dt.replace(tzinfo=tz)


def trigger_time(m: dict) -> datetime:
    """Kickoff time + 150 minutes in Taipei time."""
    return match_datetime(m) + timedelta(minutes=150)


_local_tz = datetime.now().astimezone().tzinfo

def _wiki_local_datetime(m: dict) -> datetime:
    """
    Convert Taipei kickoff time to the approximate local stadium time.
    FIFA 2026 is played across US/Canada/Mexico; for display/logging we use a
    rough 14-hour offset from Taipei (UTC+8 -> UTC-6) so the stadium date is
    often one day earlier.
    """
    return match_datetime(m) - timedelta(hours=14)


def _is_score_present(result: dict) -> bool:
    return result is not None and result.get("home_score") is not None and result.get("away_score") is not None


def is_knockout_match(match_id: int) -> bool:
    """淘汰賽 match_id 範圍 73-104。"""
    return 73 <= match_id <= 104


def is_score_final(result: dict, match_id: int) -> bool:
    """
    智能判斷比分是否為最終結果。

    小組賽 (match_id < 73)：有比分即為最終。
    淘汰賽 (match_id >= 73)：
      - 比分有勝負 → 最終
      - 比分平手 + 有 PK 欄位 → 最終
      - 比分平手 + 無 PK 欄位 → 非最終（比賽可能還在加時賽或 PK 大賽）
    """
    if not _is_score_present(result):
        return False
    hs = result["home_score"]
    as_ = result["away_score"]
    if not is_knockout_match(match_id):
        return True  # 小組賽有比分即最終
    # 淘汰賽：比分有勝負即最終
    if hs != as_:
        return True
    # 淘汰賽平手：必須有 PK 欄位才算最終
    pk_h = result.get("penalty_home")
    pk_a = result.get("penalty_away")
    if pk_h is not None and pk_a is not None:
        return True
    # 平手且無 PK → 非最終
    return False


def _is_match_pending(m: dict) -> bool:
    """True if the match still needs result scraping/prediction checking."""
    # 已結束就是完成
    if m.get("status") == "finished":
        # 淘汰賽防護：finished 但比分平手且無 PK → 視為未完成，需重抓
        mid = m.get("match_id", 0)
        hs = m.get("home_score")
        as_ = m.get("away_score")
        if is_knockout_match(mid) and hs is not None and hs == as_:
            if m.get("penalty_home") is None or m.get("penalty_away") is None:
                return True  # 需要重抓 PK 結果
        return False
    # 有比分但仍未標 finished 的仍須處理（來源驗證）
    if m.get("home_score") is not None and m.get("away_score") is not None:
        return True
    # 已經標記檢查過就跳過
    if m.get("scrape_checked"):
        return False
    return True


def find_next_trigger(matches: list) -> tuple[dict | None, datetime | None]:
    """
    Find the next match that still needs scraping and whose trigger time is in the future.
    Returns (match, trigger_time). If none, returns (None, None).
    """
    now = taipei_now()
    candidates = []
    for m in matches:
        if not _is_match_pending(m):
            continue
        t = trigger_time(m)
        if t > now:
            candidates.append((t, m))
    if not candidates:
        return None, None
    candidates.sort(key=lambda x: x[0])
    return candidates[0][1], candidates[0][0]


def find_backfill_matches(matches: list) -> list[dict]:
    """
    Return all matches that still need scraping and whose trigger time has passed.
    Sorted by kickoff time ascending.
    """
    now = taipei_now()
    result = []
    for m in matches:
        if not _is_match_pending(m):
            continue
        t = trigger_time(m)
        if t <= now:
            result.append((t, m))
    result.sort(key=lambda x: x[0])
    return [m for _, m in result]


def notify_dashboard():
    """Ping the dashboard server to push an SSE update."""
    try:
        urllib.request.urlopen(SSE_NOTIFY_URL, timeout=5)
    except Exception as e:
        print(f"SSE notify failed: {e}", flush=True)


def set_match_checked(engine: WorldCupEngine, m: dict) -> None:
    """Mark a match as scrape-checked so it won't be re-scraped by backfill."""
    match = engine.get_match(m["match_id"])
    match["scrape_checked"] = True
    engine._save_matches()


def process_match(engine: WorldCupEngine, m: dict, retry_until_score: bool = True) -> dict:
    """
    Scrape result and update a single match.
    
    滾動式更新機制：
    - 小組賽：有比分即寫入。
    - 淘汰賽：比分平手且無 PK 欄位時，不寫入，繼續重試直到取得最終結果。
    Returns a short summary for logging/Telegram.
    """
    match_id = m["match_id"]
    is_ko = is_knockout_match(match_id)

    # 1. Ensure pre-match prediction exists (finished matches may also lack one)
    if not m.get("prediction"):
        engine.set_prediction(match_id)
        print(f"[Scheduler] Generated pre-match prediction for match {match_id}", flush=True)

    # 1b. If match already has a score but is not marked finished (e.g. manual
    # data fix), just re-check prediction without scraping.
    if m.get("home_score") is not None and m.get("away_score") is not None:
        # 淘汰賽防護：如果比分平手且無 PK，不視為「已有比分」，需繼續抓
        existing = {
            "home_score": m.get("home_score"),
            "away_score": m.get("away_score"),
            "penalty_home": m.get("penalty_home"),
            "penalty_away": m.get("penalty_away"),
        }
        if is_ko and not is_score_final(existing, match_id):
            print(f"[Scheduler] Match {match_id}: 淘汰賽平手 {existing['home_score']}-{existing['away_score']} 且無 PK，需重新爬取最終結果。", flush=True)
            # 不 return，繼續往下爬取
        else:
            pred = engine.check_prediction(match_id)
            hit_text = ""
            if pred:
                hit = pred.get("hit")
                hit_text = f" {'命中' if hit else '未命中'}"
            # 標記 checked，避免反覆觸發
            set_match_checked(engine, m)
            return {
                "match_id": match_id,
                "updated": True,
                "message": f"Match {match_id}: 已有比分 {m['home_team']} {m['home_score']}-{m['away_score']} {m['away_team']}{hit_text}，已標記 checked。",
            }

    # 2. Scrape Wikipedia (multi-source for knockout matches)
    if is_ko:
        result = get_match_result_multi_source(
            m["home_team"], m["away_team"], m["date"], m["time_taiwan"],
            is_knockout=True,
        )
    else:
        result = get_match_result(
            m["home_team"], m["away_team"], m["date"], m["time_taiwan"]
        )

    # 3. Retry loop: 滾動式重試
    #    - 一般情況：無比分 → 每 5 分鐘重試，最多 60 分鐘
    #    - 淘汰賽平手無 PK：有比分但非最終 → 繼續重試直到取得 PK 或勝負
    if not is_score_final(result, match_id) and retry_until_score:
        deadline = taipei_now() + timedelta(minutes=MAX_RETRY_MINUTES)
        while not is_score_final(result, match_id) and taipei_now() < deadline:
            if not _is_score_present(result):
                print(
                    f"[Scheduler] Match {match_id}: 維基百科尚未公布比分（台北時間 {taipei_now().strftime('%Y-%m-%d %H:%M')}），"
                    f"{RETRY_DELAY_SECONDS // 60} 分鐘後重試...",
                    flush=True,
                )
            else:
                # 有比分但淘汰賽平手無 PK
                print(
                    f"[Scheduler] Match {match_id}: 淘汰賽平手 {result['home_score']}-{result['away_score']} 且無 PK，"
                    f"比賽可能仍在加時賽或 PK 大賽，{RETRY_DELAY_SECONDS // 60} 分鐘後重試...",
                    flush=True,
                )
            time.sleep(RETRY_DELAY_SECONDS)
            if is_ko:
                result = get_match_result_multi_source(
                    m["home_team"], m["away_team"], m["date"], m["time_taiwan"],
                    is_knockout=True,
                )
            else:
                result = get_match_result(
                    m["home_team"], m["away_team"], m["date"], m["time_taiwan"]
                )

    # 4. 判斷是否取得最終比分
    if is_score_final(result, match_id):
        set_match_checked(engine, m)
    elif not retry_until_score:
        # Backfill mode: avoid hammering the same match in one session, but still
        # allow future backfills to retry because scrape_checked remains False.
        pass
    else:
        # Real-time trigger with no final score after retries - do NOT mark checked
        # so the next scheduler cycle / backfill will retry.
        if _is_score_present(result) and is_ko:
            print(
                f"[Scheduler] Match {match_id}: 淘汰賽平手 {result['home_score']}-{result['away_score']} 且無 PK，"
                f"{MAX_RETRY_MINUTES} 分鐘內未取得最終結果，暫不標記 checked，等待下次補抓。",
                flush=True,
            )
        else:
            print(
                f"[Scheduler] Match {match_id}: 比賽結束後 {MAX_RETRY_MINUTES} 分鐘仍未取得比分，暫時不標記 checked，等待下次補抓。",
                flush=True,
            )
        return {
            "match_id": match_id,
            "updated": False,
            "message": f"Match {match_id}: 尚未取得最終比分，保留補抓機會。",
        }

    if not is_score_final(result, match_id):
        return {
            "match_id": match_id,
            "updated": False,
            "message": f"Match {match_id}: 尚未取得最終比分，已保留補抓機會。",
        }

    # 5. Update score and check prediction (probability-based outcome)
    engine.update_score(
        match_id,
        result["home_score"],
        result["away_score"],
        extra_time=result.get("extra_time", False),
        penalty_home=result.get("penalty_home"),
        penalty_away=result.get("penalty_away"),
        winner=result.get("winner"),
    )
    pred = engine.check_prediction(match_id)

    hit_text = ""
    if pred:
        hit = pred.get("hit")
        hit_text = f" {'命中' if hit else '未命中'}"

    # Build score display string for notifications
    score_display = f"{result['home_score']}-{result['away_score']}"
    if result.get("penalty_home") is not None:
        score_display += f" (PK {result['penalty_home']}-{result['penalty_away']})"

    # 6. Telegram notification with fresh match data
    try:
        notify_match_result(engine.get_match(match_id))
    except Exception as e:
        print(f"[Scheduler] Telegram send failed: {e}", flush=True)

    # 7. Push dashboard update
    notify_dashboard()

    # 8. 回溯校驗：往前回查前 N 場已完成比賽，比對資料一致性
    try:
        retro_fixes = retro_validate(engine, match_id)
        if retro_fixes:
            # 如有修正，推送一次 dashboard 更新
            notify_dashboard()
    except Exception as e:
        print(f"[Scheduler] Retro-validation failed: {e}", flush=True)

    return {
        "match_id": match_id,
        "updated": True,
        "message": f"Match {match_id}: 更新 {m['home_team']} {score_display} {m['away_team']}{hit_text}",
    }


# ── Retro-validation: look back N matches to catch stale/wrong scores ───────
RETRO_LOOKBACK = 4  # How many preceding finished matches to re-verify


def retro_validate(engine: WorldCupEngine, anchor_match_id: int, lookback: int = RETRO_LOOKBACK) -> list[dict]:
    """
    回溯校驗機制：以 anchor 場次為基準，往前回查前 N 場已完成的比賽。
    
    邏輯：
    1. 找出 match_id < anchor_match_id 且 status='finished' 的最近 N 場。
    2. 對每場重新爬取維基百科比分。
    3. 比對爬取結果與目前資料：
       - 比分不一致 → 修正 + 重算預測命中
       - 淘汰賽平手無 PK 但有最新 PK 資料 → 補上 PK
       - 缺少 extra_time 標記 → 補上
    4. 回傳修正清單。
    
    安全原則：
    - 只修正有明確爬取證據的資料
    - 不刪除已有 PK 欄位
    - 每次修正都記錄日誌
    """
    fixes = []
    
    # 找出前 N 場已完成的比賽
    candidates = []
    for m in engine.matches:
        mid = m.get("match_id", 0)
        if mid >= anchor_match_id:
            continue
        if m.get("status") != "finished":
            continue
        if m.get("home_score") is None:
            continue
        candidates.append(m)
    
    # 按 match_id 降序取前 N 場（最接近 anchor 的）
    candidates.sort(key=lambda x: x["match_id"], reverse=True)
    candidates = candidates[:lookback]
    
    if not candidates:
        return fixes
    
    print(f"[RetroValidate] 回溯校驗 {len(candidates)} 場比賽 (anchor=#{anchor_match_id})...", flush=True)
    
    for m in candidates:
        mid = m["match_id"]
        stored_hs = m.get("home_score")
        stored_as = m.get("away_score")
        stored_et = m.get("extra_time", False)
        stored_pkh = m.get("penalty_home")
        stored_pka = m.get("penalty_away")
        stored_winner = m.get("winner")
        
        # 重新爬取 (淘汰賽使用多源驗證)
        try:
            if is_knockout_match(mid):
                result = get_match_result_multi_source(
                    m["home_team"], m["away_team"], m["date"], m["time_taiwan"],
                    is_knockout=True,
                )
            else:
                result = get_match_result(
                    m["home_team"], m["away_team"], m["date"], m["time_taiwan"]
                )
        except Exception as e:
            print(f"[RetroValidate] Match {mid}: 爬取失敗 ({e})，跳過。", flush=True)
            continue
        
        if not _is_score_present(result):
            # 維基百科沒有比分，無法校驗
            continue
        
        wiki_hs = result["home_score"]
        wiki_as = result["away_score"]
        wiki_et = result.get("extra_time", False)
        wiki_pkh = result.get("penalty_home")
        wiki_pka = result.get("penalty_away")
        wiki_winner = result.get("winner")
        
        needs_fix = False
        fix_reason = ""
        
        # 比對比分
        if wiki_hs != stored_hs or wiki_as != stored_as:
            needs_fix = True
            fix_reason = f"比分不一致: 儲存 {stored_hs}-{stored_as} vs 維基 {wiki_hs}-{wiki_as}"
        
        # 淘汰賽平手無 PK → 檢查維基是否有 PK 資料
        if is_knockout_match(mid) and stored_hs == stored_as:
            if stored_pkh is None and wiki_pkh is not None:
                needs_fix = True
                fix_reason = f"淘汰賽平手缺少 PK: 儲存無 PK vs 維基 PK {wiki_pkh}-{wiki_pka}"
        
        # 缺少 extra_time 標記
        if wiki_et and not stored_et:
            if wiki_hs != stored_hs or wiki_as != stored_as:
                # 比分已經要修正了，extra_time 會一起更新
                pass
            else:
                needs_fix = True
                fix_reason = f"缺少加時賽標記: 儲存 ET={stored_et} vs 維基 ET={wiki_et}"
        
        # 缺少 winner
        if is_knockout_match(mid) and not stored_winner and wiki_winner:
            if needs_fix:
                pass  # 會一起更新
            else:
                needs_fix = True
                fix_reason = f"缺少勝者標記: 儲存無 winner vs 維基 winner={wiki_winner}"
        
        if not needs_fix:
            continue
        
        # 執行修正
        print(f"[RetroValidate] Match {mid}: 發現差異 — {fix_reason}", flush=True)
        
        # 使用維基資料更新
        engine.update_score(
            mid,
            wiki_hs,
            wiki_as,
            extra_time=wiki_et,
            penalty_home=wiki_pkh,
            penalty_away=wiki_pka,
            winner=wiki_winner,
        )
        
        # 重算預測命中
        pred = engine.check_prediction(mid)
        hit_text = ""
        if pred:
            hit_text = f" 命中={pred.get('hit')}"
        
        fixes.append({
            "match_id": mid,
            "reason": fix_reason,
            "old_score": f"{stored_hs}-{stored_as}",
            "new_score": f"{wiki_hs}-{wiki_as}",
            "hit": pred.get("hit") if pred else None,
        })
        
        print(f"[RetroValidate] Match {mid}: 已修正 — {stored_hs}-{stored_as} → {wiki_hs}-{wiki_as}{hit_text}", flush=True)
    
    if fixes:
        print(f"[RetroValidate] 完成，修正了 {len(fixes)} 場比賽。", flush=True)
    else:
        print(f"[RetroValidate] 完成，所有前 {len(candidates)} 場比賽資料一致。", flush=True)
    
    return fixes


def run_backfill(engine: WorldCupEngine) -> None:
    """Backfill historic matches on startup."""
    backfill = find_backfill_matches(engine.matches)
    if not backfill:
        print("[Scheduler] No historic matches need backfill.", flush=True)
        return

    print(f"[Scheduler] Backfill: {len(backfill)} past match(es) to check.", flush=True)
    for m in backfill:
        print(f"[Scheduler] Backfill match {m['match_id']}...", flush=True)
        summary = process_match(engine, m, retry_until_score=False)
        print(f"[Scheduler] {summary['message']}", flush=True)


def find_next_kickoff(matches: list) -> tuple[dict | None, datetime | None]:
    """
    Find the next match whose kickoff time is within the next 30 minutes.
    Returns (match, kickoff_time). If none, returns (None, None).
    """
    now = taipei_now()
    candidates = []
    for m in matches:
        if m.get("status") == "finished":
            continue
        kickoff = match_datetime(m)
        delta = (kickoff - now).total_seconds() / 60
        if 0 <= delta <= 30:  # Within 30 minutes of kickoff
            candidates.append((kickoff, m))
    if not candidates:
        return None, None
    candidates.sort(key=lambda x: x[0])
    return candidates[0][1], candidates[0][0]


def run_kickoff_notifier():
    """
    Background thread that checks every minute for upcoming matches
    and sends Telegram notifications 30 minutes before kickoff.
    Each match is notified at most once; already-notified match_ids
    are persisted to disk so notifications survive scheduler restarts.
    """
    import threading

    notified_file = BASE_DIR / "predictions" / "kickoff_notified.json"

    def load_notified() -> set[int]:
        try:
            with open(notified_file, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()

    def save_notified(notified: set[int]):
        try:
            with open(notified_file, "w", encoding="utf-8") as f:
                json.dump(sorted(notified), f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[KickoffNotifier] Failed to save notified list: {e}", flush=True)

    def notifier_loop():
        notified = load_notified()
        while True:
            try:
                now = taipei_now()
                matches = load_matches_data()["matches"]
                next_match = None
                next_delta = None
                for m in matches:
                    if m.get("status") == "finished":
                        continue
                    kickoff = match_datetime(m)
                    delta = (kickoff - now).total_seconds() / 60
                    if 0 <= delta <= 30:
                        if next_match is None or delta < next_delta:
                            next_match = m
                            next_delta = delta

                if next_match is not None and next_match["match_id"] not in notified:
                    m = next_match
                    print(
                        f"[KickoffNotifier] Match {m['match_id']} starting within 30 min, sending notification...",
                        flush=True,
                    )
                    try:
                        notify_upcoming(minutes_ahead=30, match_id=m["match_id"])
                    except Exception as e:
                        print(f"[KickoffNotifier] Telegram send failed: {e}", flush=True)
                    notified.add(m["match_id"])
                    save_notified(notified)

                time.sleep(60)  # Check every minute
            except Exception as e:
                print(f"[KickoffNotifier] Error: {e}", flush=True)
                time.sleep(60)

    thread = threading.Thread(target=notifier_loop, daemon=True)
    thread.start()
    return thread


def run_daily_notifier():
    """
    Background thread that sends daily pre-match and post-match summaries.
    - Pre-match: once when the first match of the day is within 30 minutes.
    - Post-match: once after the last match of the day has finished.
    Controlled by environment variables DAILY_PRE_NOTIFY / DAILY_POST_NOTIFY.
    """
    import threading

    state_file = BASE_DIR / "predictions" / "daily_notify_state.json"

    def load_state() -> dict:
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"pre_sent": "", "post_sent": ""}

    def save_state(state: dict):
        try:
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[DailyNotifier] Failed to save state: {e}", flush=True)

    def daily_loop():
        state = load_state()
        while True:
            try:
                now = taipei_now()
                today = now.strftime("%Y-%m-%d")
                matches = load_matches_data()["matches"]

                if DAILY_PRE_NOTIFY and state.get("pre_sent") != today:
                    today_matches = [
                        m for m in matches
                        if m["date"] == today and m.get("status") != "finished"
                    ]
                    if today_matches:
                        today_matches.sort(key=lambda m: m["time_taiwan"])
                        first = today_matches[0]
                        first_dt = datetime.strptime(
                            f"{first['date']} {first['time_taiwan']}", "%Y-%m-%d %H:%M"
                        ).replace(tzinfo=_local_tz)
                        minutes_until = (first_dt - now).total_seconds() / 60
                        if 0 <= minutes_until <= 30:
                            print(
                                f"[DailyNotifier] First match of {today} starts in {minutes_until:.0f} min; sending pre-match summary...",
                                flush=True,
                            )
                            try:
                                notify_daily_pre_match()
                            except Exception as e:
                                print(f"[DailyNotifier] Telegram send failed: {e}", flush=True)
                            state["pre_sent"] = today
                            save_state(state)

                if DAILY_POST_NOTIFY and state.get("post_sent") != today:
                    today_matches = [m for m in matches if m["date"] == today]
                    finished = [m for m in today_matches if m.get("status") == "finished"]
                    if today_matches and len(finished) == len(today_matches):
                        print(
                            f"[DailyNotifier] All {len(finished)} matches of {today} finished; sending post-match summary...",
                            flush=True,
                        )
                        try:
                            notify_daily_post_match()
                        except Exception as e:
                            print(f"[DailyNotifier] Telegram send failed: {e}", flush=True)
                        state["post_sent"] = today
                        save_state(state)

                time.sleep(600)  # Check every 10 minutes
            except Exception as e:
                print(f"[DailyNotifier] Error: {e}", flush=True)
                time.sleep(600)

    thread = threading.Thread(target=daily_loop, daemon=True)
    thread.start()
    return thread


def _trigger_auto_rebuild_if_needed(engine: WorldCupEngine) -> None:
    """
    Called after each update cycle (match result scrape + score update).

    Rebuild policy:
    1. Debounce: only rebuild if at least AUTO_REBUILD_INTERVAL_SECONDS have
       passed since the last rebuild.  Prevents rapid successive rebuilds when
       multiple matches update in quick succession.
    2. Knockout change detection: compare the current set of teams that appear
       in unfinished knockout slots (#73-#104) against the cached set from the
       last rebuild.  If any team differs, the round-of-16 / quarter / semi /
       final brackets have shifted — trigger a targeted rebuild.

    The debounce timer is module-global so it persists across scheduler cycles
    but resets on scheduler restart.
    """
    global _last_auto_rebuild_time

    now = taipei_now().timestamp()
    if now - _last_auto_rebuild_time < AUTO_REBUILD_INTERVAL_SECONDS:
        return  # recently rebuilt; skip

    # Detect knockout-field changes by comparing current vs cached knockout teams
    current_knockout_teams = _get_knockout_teams_from_engine(engine)
    previous_knockout_teams = _load_previous_knockout_teams()
    knockout_changed = current_knockout_teams != previous_knockout_teams

    if knockout_changed:
        print(
            f"[Scheduler] Knockout field changed ({len(previous_knockout_teams)} → "
            f"{len(current_knockout_teams)} teams); triggering full rebuild_all_predictions()...",
            flush=True,
        )
        _save_knockout_teams(current_knockout_teams)
    else:
        print("[Scheduler] No significant change detected; skipping rebuild.", flush=True)
        return

    try:
        engine.rebuild_all_predictions()
        _last_auto_rebuild_time = now
        print("[Scheduler] rebuild_all_predictions() completed.", flush=True)
    except Exception as ex:
        print(f"[Scheduler] rebuild_all_predictions() failed: {ex}", flush=True)


def run_scheduler():
    print("[Scheduler] Time-correction scheduler started (Asia/Taipei UTC+8)", flush=True)
    engine = WorldCupEngine()

    # Startup backfill: catch up any missed historic matches
    run_backfill(engine)

    # Start kickoff notifier in background
    notifier_thread = run_kickoff_notifier()

    # Start daily pre/post match summary notifier in background
    daily_notifier_thread = run_daily_notifier()

    while True:
        engine = WorldCupEngine()  # reload data each cycle
        matches = engine.matches

        # First, try to backfill any matches that are already overdue.
        # This runs every cycle so that transient failures are recovered
        # as soon as Wikipedia has data, without waiting for the next
        # real-time trigger.
        backfill = find_backfill_matches(matches)
        if backfill:
            print(f"[Scheduler] Cyclic backfill: {len(backfill)} past match(es) pending.", flush=True)
            for m in backfill:
                summary = process_match(engine, m, retry_until_score=False)
                print(f"[Scheduler] {summary['message']}", flush=True)
            engine = WorldCupEngine()  # reload after potential updates
            matches = engine.matches

        next_match, next_t = find_next_trigger(matches)
        if next_match is None or next_t is None:
            print("[Scheduler] No more upcoming matches. Sleeping 1 hour.", flush=True)
            time.sleep(3600)
            continue

        wait_seconds = (next_t - taipei_now()).total_seconds()
        if wait_seconds > 0:
            print(
                f"[Scheduler] Next trigger: match {next_match['match_id']} "
                f"at Taipei {next_t.strftime('%Y-%m-%d %H:%M')} "
                f"(kickoff {next_match['date']} {next_match['time_taiwan']} +150min, "
                f"stadium local ~{_wiki_local_datetime(next_match).strftime('%Y-%m-%d %H:%M')}). "
                f"Sleeping {int(wait_seconds)}s.",
                flush=True,
            )
            time.sleep(wait_seconds)

        # Re-evaluate after sleep in case data was updated externally
        engine = WorldCupEngine()
        next_match = engine.get_match(next_match["match_id"])
        if next_match.get("status") == "finished":
            print(f"[Scheduler] Match {next_match['match_id']} already finished. Skipping.", flush=True)
            continue

        print(f"[Scheduler] Triggering update for match {next_match['match_id']} at Taipei {taipei_now().strftime('%Y-%m-%d %H:%M')}...", flush=True)
        summary = process_match(engine, next_match, retry_until_score=True)
        print(f"[Scheduler] {summary['message']}", flush=True)

        # ── Step 9: Auto-rebuild after each update cycle ────────────────────────────
        # Reload engine to pick up the latest match data, then trigger rebuild.
        engine = WorldCupEngine()
        _trigger_auto_rebuild_if_needed(engine)
        # ──────────────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    run_scheduler()
