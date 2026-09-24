"""
Scraper for Chinese Wikipedia 2026 FIFA World Cup page.
Fetches the match schedule section and parses score/status for a given match.
"""
from typing import Optional
import re

import urllib.request
from bs4 import BeautifulSoup

WIKI_URL = "https://zh.wikipedia.org/zh-tw/2026%E5%B9%B4%E5%9C%8B%E9%9A%9B%E8%B6%B3%E5%8D%94%E4%B8%96%E7%95%8C%E7%9B%83"

# ── Backup source: English Wikipedia knockout stage page ──────────────────
EN_WIKI_KNOCKOUT_URL = "https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage"

# Chinese numerals used in date headers on zh.wikipedia.org
_CN_NUMBERS = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
    "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12,
}


def _chinese_month_to_int(name: str) -> Optional[int]:
    for cn, num in sorted(_CN_NUMBERS.items(), key=lambda x: -len(x[0])):
        if cn in name:
            return num
    return None


def fetch_wiki_html(timeout: int = 30) -> str:
    req = urllib.request.Request(
        WIKI_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


_TEAM_ALIASES = {
    "波士尼亞與赫塞哥維納": "波赫",
    "波士尼亞": "波赫",
    "波斯尼亞": "波赫",
    "波赫": "波赫",
    "捷克共和國": "捷克",
    "剛果民主共和國": "剛果民主共和國",
    "韓國": "南韓",
    "庫拉索": "古拉索",
    "古拉索": "古拉索",
    "維德角": "維德角",
    "美國": "美國",
    "墨西哥": "墨西哥",
    "加拿大": "加拿大",
    "南非": "南非",
    "南韓": "南韓",
    "捷克": "捷克",
    "巴拉圭": "巴拉圭",
    "澳洲": "澳洲",
    "土耳其": "土耳其",
    "卡達": "卡達",
    "瑞士": "瑞士",
    "巴西": "巴西",
    "摩洛哥": "摩洛哥",
    "海地": "海地",
    "蘇格蘭": "蘇格蘭",
    "德國": "德國",
    "象牙海岸": "象牙海岸",
    "厄瓜多": "厄瓜多",
    "荷蘭": "荷蘭",
    "日本": "日本",
    "瑞典": "瑞典",
    "突尼西亞": "突尼西亞",
    "比利時": "比利時",
    "埃及": "埃及",
    "伊朗": "伊朗",
    "紐西蘭": "紐西蘭",
    "西班牙": "西班牙",
    "沙烏地阿拉伯": "沙烏地阿拉伯",
    "烏拉圭": "烏拉圭",
    "法國": "法國",
    "塞內加爾": "塞內加爾",
    "伊拉克": "伊拉克",
    "挪威": "挪威",
    "阿根廷": "阿根廷",
    "阿爾及利亞": "阿爾及利亞",
    "奧地利": "奧地利",
    "約旦": "約旦",
    "葡萄牙": "葡萄牙",
    "烏茲別克": "烏茲別克",
    "哥倫比亞": "哥倫比亞",
    "英格蘭": "英格蘭",
    "克羅埃西亞": "克羅埃西亞",
    "迦納": "迦納",
    "巴拿馬": "巴拿馬",
}


def _normalize_team_name(name: str) -> str:
    """Normalize team name for flexible matching."""
    name = name.strip().replace(" ", "")
    return _TEAM_ALIASES.get(name, name)


def _wiki_text(html: str) -> str:
    """Extract plain text from Wikipedia HTML and normalize whitespace."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text


def _extract_all_scores(html_or_text: str) -> dict:
    """
    Extract all match results from the Wikipedia page.
    Returns a dict keyed by (home_norm, away_norm) -> {
        date, time_utc, home_score, away_score,
        extra_time (bool), penalty_home (int|None), penalty_away (int|None),
        winner (str|None), raw_text
    }
    Accepts either raw HTML or plain text.
    """
    is_html = "<html" in html_or_text or "<table" in html_or_text or "<tr" in html_or_text
    text = html_or_text
    if is_html:
        text = _wiki_text(html_or_text)

    # Normalize dashes to a single hyphen
    text = text.replace("\u2013", "-").replace("\u2212", "-").replace("\u2014", "-")
    results = {}

    # 1) Regex over full page text for date/time annotated results.
    pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2})\s*\)\s*"
        r"(\d{2}:\d{2})\s*(UTC[+-]?\d{1,2})\s+"
        r"([\u4e00-\u9fa5\u00b7\w\-\u0027]+?)\s+"
        r"(\d+)-(\d+)\s+"
        r"([\u4e00-\u9fa5\u00b7\w\-\u0027]+?)(?=\s+\d{4}年|\s+\d{4}-\d{2}-\d{2}\s*\)|\s+\d+['\u2032]|\s+報告|\s*<|$)"
    )
    for m in pattern.finditer(text):
        home = _normalize_team_name(m.group(4))
        away = _normalize_team_name(m.group(7))
        results[(home, away)] = {
            "date": m.group(1),
            "time_utc": m.group(2),
            "utc_offset": m.group(3),
            "home_score": int(m.group(5)),
            "away_score": int(m.group(6)),
            "extra_time": False,
            "penalty_home": None,
            "penalty_away": None,
            "winner": None,
            "raw_text": f"{home} {m.group(5)}-{m.group(6)} {away}",
        }

    # 2) Table parse from the original HTML (best for finished group matches).
    soup = BeautifulSoup(html_or_text, "html.parser")
    for row in soup.find_all("tr", itemprop="name"):
        cells = row.find_all(["th", "td"])
        if len(cells) < 3:
            continue
        score_text = cells[1].get_text(" ", strip=True)
        # 從分數文字中提取第一組 數字-數字 格式，忽略註解/圖片 alt 等雜訊
        score_match = re.search(r"(\d+)\s*[\u2013\-]\s*(\d+)", score_text)
        if not score_match:
            continue
        hs, as_ = score_match.group(1), score_match.group(2)
        home = _normalize_team_name(cells[0].get_text(" ", strip=True))
        away = _normalize_team_name(cells[2].get_text(" ", strip=True))
        # Detect extra time
        extra_time = "加時" in score_text or "加时" in score_text
        results[(home, away)] = {
            "date": "",
            "time_utc": "",
            "utc_offset": "",
            "home_score": int(hs),
            "away_score": int(as_),
            "extra_time": extra_time,
            "penalty_home": None,
            "penalty_away": None,
            "winner": None,
            "raw_text": f"{home} {hs}-{as_} {away}" + (" (加時賽)" if extra_time else ""),
        }

    # 3) Parse knockout bracket section for PK results.
    _parse_pk_bracket(soup, results)

    return results


def _parse_pk_bracket(soup: BeautifulSoup, results: dict) -> None:
    """
    Parse the knockout bracket section for penalty shootout results.
    Updates existing results entries with PK info, or creates new entries.

    Wikipedia bracket rows look like:
        Winner row:  摩洛哥 （PK） 1 (3)
        Loser row:   荷蘭 1 (2)
    The winner row has the （PK） marker.
    Loser rows are nearby rows in the same table with format: TeamName score (penalty)
    """
    pk_rows = []
    # First pass: find winner rows (containing PK marker)
    winner_rows = []
    for row in soup.find_all("tr"):
        row_text = row.get_text(" ", strip=True)
        if "PK" not in row_text or len(row_text) > 300:
            continue
        if "PK戰" in row_text or "PK大戰" in row_text:
            continue
        # Winner row: TeamName （PK） score (penalty_score)
        win_match = re.search(
            r"([\u4e00-\u9fa5\u00b7\w]+).*?PK.*?(\d+)\s*\((\d+)\)",
            row_text
        )
        if win_match:
            pk_rows.append({
                "team": _normalize_team_name(win_match.group(1)),
                "regular_score": int(win_match.group(2)),
                "penalty_score": int(win_match.group(3)),
                "is_winner": True,
            })
            winner_rows.append(row)

    # Second pass: find loser rows in the same table as each winner
    for win_row in winner_rows:
        table = win_row.find_parent("table")
        if not table:
            continue
        # Find rows in this table with format: TeamName score (penalty) but NO PK marker
        for row in table.find_all("tr"):
            row_text = row.get_text(" ", strip=True)
            if len(row_text) > 300 or len(row_text) < 3:
                continue
            if "PK" in row_text:
                continue  # Skip winner rows and PK headers
            # Look for: TeamName score (penalty_score) — loser row
            lose_match = re.search(
                r"([\u4e00-\u9fa5\u00b7\w]+)\s+(\d+)\s*\((\d+)\)",
                row_text
            )
            if lose_match:
                team = _normalize_team_name(lose_match.group(1))
                # Check not already in pk_rows
                if not any(r["team"] == team for r in pk_rows):
                    pk_rows.append({
                        "team": team,
                        "regular_score": int(lose_match.group(2)),
                        "penalty_score": int(lose_match.group(3)),
                        "is_winner": False,
                    })

    # Pair winners with losers by matching regular_score
    winners = [r for r in pk_rows if r["is_winner"]]
    losers = [r for r in pk_rows if not r["is_winner"]]

    for w in winners:
        for l in losers:
            if w["regular_score"] != l["regular_score"]:
                continue
            # Found a pair
            home = w["team"]
            away = l["team"]
            w_p = w["penalty_score"]
            l_p = l["penalty_score"]

            # Try both orderings in existing results
            key = (home, away)
            rev_key = (away, home)
            if rev_key in results and key not in results:
                key = rev_key
                home, away = away, home
                # Swap penalty assignment
                pen_home, pen_away = l_p, w_p
            else:
                pen_home, pen_away = w_p, l_p

            if key in results:
                results[key]["extra_time"] = True
                results[key]["penalty_home"] = pen_home
                results[key]["penalty_away"] = pen_away
                results[key]["winner"] = w["team"]
                base = results[key]["raw_text"].split(" (")[0]
                results[key]["raw_text"] = f"{base} (PK {pen_home}-{pen_away})"
            else:
                results[key] = {
                    "date": "",
                    "time_utc": "",
                    "utc_offset": "",
                    "home_score": w["regular_score"],
                    "away_score": w["regular_score"],
                    "extra_time": True,
                    "penalty_home": pen_home,
                    "penalty_away": pen_away,
                    "winner": w["team"],
                    "raw_text": f"{home} {w['regular_score']}-{w['regular_score']} {away} (PK {pen_home}-{pen_away})",
                }
            losers.remove(l)
            break


def parse_match_score(
    html: str,
    home_team: str,
    away_team: str,
    match_date: str,
    match_time: str,
) -> dict:
    """
    Parse the Wikipedia page for a specific match.
    Returns dict with keys: home_score, away_score, status, raw_text,
    extra_time (bool), penalty_home (int|None), penalty_away (int|None),
    winner (str|None).
    Scores are ints if found, otherwise None.
    """
    scores = _extract_all_scores(html)

    home_norm = _normalize_team_name(home_team)
    away_norm = _normalize_team_name(away_team)

    key = (home_norm, away_norm)
    if key in scores:
        entry = scores[key]
        return {
            "home_score": entry["home_score"],
            "away_score": entry["away_score"],
            "status": "finished",
            "raw_text": entry["raw_text"],
            "extra_time": entry.get("extra_time", False),
            "penalty_home": entry.get("penalty_home"),
            "penalty_away": entry.get("penalty_away"),
            "winner": entry.get("winner"),
        }

    # No score found: treat as scheduled
    return {
        "home_score": None,
        "away_score": None,
        "status": "scheduled",
        "raw_text": "",
        "extra_time": False,
        "penalty_home": None,
        "penalty_away": None,
        "winner": None,
    }


# ── English Wikipedia team name aliases (zh → en) ─────────────────────────
# Maps our internal Chinese team names to English Wikipedia names.
_ZH_TO_EN_TEAM = {
    "美國": "United States", "墨西哥": "Mexico", "加拿大": "Canada",
    "南非": "South Africa", "南韓": "South Korea", "捷克": "Czechia",
    "巴拉圭": "Paraguay", "澳洲": "Australia", "土耳其": "Türkiye",
    "卡達": "Qatar", "瑞士": "Switzerland", "巴西": "Brazil",
    "摩洛哥": "Morocco", "海地": "Haiti", "蘇格蘭": "Scotland",
    "德國": "Germany", "象牙海岸": "Ivory Coast", "厄瓜多": "Ecuador",
    "荷蘭": "Netherlands", "日本": "Japan", "瑞典": "Sweden",
    "突尼西亞": "Tunisia", "比利時": "Belgium", "埃及": "Egypt",
    "伊朗": "Iran", "紐西蘭": "New Zealand", "西班牙": "Spain",
    "沙烏地阿拉伯": "Saudi Arabia", "烏拉圭": "Uruguay", "法國": "France",
    "塞內加爾": "Senegal", "伊拉克": "Iraq", "挪威": "Norway",
    "阿根廷": "Argentina", "阿爾及利亞": "Algeria", "奧地利": "Austria",
    "約旦": "Jordan", "葡萄牙": "Portugal", "烏茲別克": "Uzbekistan",
    "哥倫比亞": "Colombia", "英格蘭": "England", "克羅埃西亞": "Croatia",
    "迦納": "Ghana", "巴拿馬": "Panama", "波赫": "Bosnia and Herzegovina",
    "剛果民主共和國": "DR Congo", "古拉索": "Curaçao", "維德角": "Cape Verde",
}

# Reverse mapping: English → Chinese (for mapping back to our internal names)
_EN_TO_ZH_TEAM = {v: k for k, v in _ZH_TO_EN_TEAM.items()}


def fetch_en_wiki_html(timeout: int = 30) -> str:
    """Fetch the English Wikipedia knockout stage page."""
    req = urllib.request.Request(
        EN_WIKI_KNOCKOUT_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def _parse_en_knockout_scores(html: str) -> dict:
    """
    Parse English Wikipedia knockout stage page for all match results.
    Returns dict keyed by (home_norm_zh, away_norm_zh) → result dict.
    
    Uses the footballbox div structure which contains:
    - Home team name
    - Score (with optional 'a.e.t.' marker)
    - Away team name
    - Penalty shootout details in the full box text
    """
    soup = BeautifulSoup(html, "html.parser")
    boxes = soup.find_all("div", class_="footballbox")
    results = {}

    for box in boxes:
        # Find home/away/score elements within the footballbox
        home_el = box.find(["th", "td"], class_=re.compile(r"fhome|home", re.I))
        away_el = box.find(["th", "td"], class_=re.compile(r"faway|away", re.I))
        score_el = box.find(["th", "td"], class_=re.compile(r"fscore|score", re.I))

        if not home_el or not away_el or not score_el:
            continue

        home_en = home_el.get_text(strip=True)
        away_en = away_el.get_text(strip=True)
        score_text = score_el.get_text(strip=True)

        # Skip placeholder matches (not yet played)
        if "Match" in score_text and not re.search(r"\d+", score_text):
            continue
        if "Winner" in home_en or "Winner" in away_en or "Loser" in home_en or "Loser" in away_en:
            continue

        # Extract numeric scores
        score_match = re.search(r"(\d+)\s*[\u2013\-\u2212]\s*(\d+)", score_text)
        if not score_match:
            continue

        hs = int(score_match.group(1))
        as_ = int(score_match.group(2))

        # Detect extra time
        extra_time = "a.e.t." in score_text.lower() or "extra time" in score_text.lower()

        # Detect PK from full box text
        box_text = box.get_text(" ", strip=True)
        pk_match = re.search(r"Penalties\s+(.+?)\s+(\d+)\s*[\u2013\-\u2212]\s*(\d+)", box_text, re.I)
        pk_home = None
        pk_away = None
        if pk_match:
            pk_home = int(pk_match.group(2))
            pk_away = int(pk_match.group(3))

        # Determine winner
        winner_en = None
        if pk_home is not None and pk_away is not None:
            winner_en = home_en if pk_home > pk_away else away_en
        elif hs > as_:
            winner_en = home_en
        elif as_ > hs:
            winner_en = away_en
        # If draw and no PK, winner stays None (match may still be in progress)

        # Map English team names back to Chinese
        home_zh = _EN_TO_ZH_TEAM.get(home_en, _normalize_team_name(home_en))
        away_zh = _EN_TO_ZH_TEAM.get(away_en, _normalize_team_name(away_en))

        # Build raw text
        score_display = f"{hs}-{as_}"
        if extra_time:
            score_display += " (a.e.t.)"
        if pk_home is not None:
            score_display += f" (PK {pk_home}-{pk_away})"

        key = (home_zh, away_zh)
        results[key] = {
            "home_score": hs,
            "away_score": as_,
            "status": "finished",
            "raw_text": f"{home_en} {score_display} {away_en}",
            "extra_time": extra_time,
            "penalty_home": pk_home,
            "penalty_away": pk_away,
            "winner": _EN_TO_ZH_TEAM.get(winner_en, winner_en) if winner_en else None,
            "source": "en_wiki",
        }

    return results


def parse_en_match_score(
    html: str,
    home_team_zh: str,
    away_team_zh: str,
) -> dict:
    """
    Parse the English Wikipedia knockout page for a specific match.
    home_team_zh / away_team_zh are Chinese team names from our matches_104.json.
    Returns dict with same structure as parse_match_score().
    """
    scores = _parse_en_knockout_scores(html)

    home_norm = _normalize_team_name(home_team_zh)
    away_norm = _normalize_team_name(away_team_zh)

    # Try both orderings (home/away may be swapped between sources)
    key = (home_norm, away_norm)
    rev_key = (away_norm, home_norm)

    if key in scores:
        entry = scores[key]
        return {
            "home_score": entry["home_score"],
            "away_score": entry["away_score"],
            "status": entry["status"],
            "raw_text": entry["raw_text"],
            "extra_time": entry.get("extra_time", False),
            "penalty_home": entry.get("penalty_home"),
            "penalty_away": entry.get("penalty_away"),
            "winner": entry.get("winner"),
            "source": "en_wiki",
        }
    elif rev_key in scores:
        entry = scores[rev_key]
        # Swap home/away to match our orientation
        return {
            "home_score": entry["away_score"],
            "away_score": entry["home_score"],
            "status": entry["status"],
            "raw_text": entry["raw_text"],
            "extra_time": entry.get("extra_time", False),
            "penalty_home": entry.get("penalty_away"),
            "penalty_away": entry.get("penalty_home"),
            "winner": entry.get("winner"),
            "source": "en_wiki",
        }

    # No match found
    return {
        "home_score": None,
        "away_score": None,
        "status": "scheduled",
        "raw_text": "",
        "extra_time": False,
        "penalty_home": None,
        "penalty_away": None,
        "winner": None,
        "source": "en_wiki",
    }


def get_match_result(
    home_team: str,
    away_team: str,
    match_date: str,
    match_time: str,
) -> dict:
    """Convenience: fetch page and parse result for one match."""
    html = fetch_wiki_html()
    return parse_match_score(html, home_team, away_team, match_date, match_time)


def get_match_result_multi_source(
    home_team: str,
    away_team: str,
    match_date: str,
    match_time: str,
    is_knockout: bool = False,
) -> dict:
    """
    Multi-source match result fetcher with cross-validation.
    
    Strategy:
    1. Fetch from Chinese Wikipedia (primary source).
    2. For knockout matches where the result is a draw without PK data,
       fetch from English Wikipedia knockout page as backup source.
    3. Cross-validate: if sources disagree, prefer the one with more complete data
       (PK info, winner, extra_time).
    4. If both sources have scores but differ, prefer English Wikipedia for
n      knockout matches (more structured footballbox data) and log the conflict.
    
    Returns dict with same structure as get_match_result, plus 'source' field.
    """
    # Primary: Chinese Wikipedia
    zh_html = fetch_wiki_html()
    zh_result = parse_match_score(zh_html, home_team, away_team, match_date, match_time)
    zh_result["source"] = "zh_wiki"

    # If not a knockout match, or result is already final (has winner or non-draw), return zh result
    if not is_knockout:
        return zh_result

    # Check if zh result is final for knockout
    def _is_ko_final(r: dict) -> bool:
        if r.get("status") != "finished":
            return False
        hs = r.get("home_score")
        as_ = r.get("away_score")
        if hs is None or as_ is None:
            return False
        if hs == as_ and r.get("penalty_home") is None:
            return False  # Draw without PK = not final
        return True

    if _is_ko_final(zh_result):
        return zh_result

    # Backup: English Wikipedia knockout stage page
    try:
        en_html = fetch_en_wiki_html()
        en_result = parse_en_match_score(en_html, home_team, away_team)

        if _is_ko_final(en_result):
            # English wiki has more complete data (PK/winner)
            if zh_result.get("status") == "finished":
                # Cross-validate scores
                zh_hs = zh_result.get("home_score")
                zh_as = zh_result.get("away_score")
                en_hs = en_result.get("home_score")
                en_as = en_result.get("away_score")
                if zh_hs == en_hs and zh_as == en_as:
                    # Scores match, but en has PK/winner that zh was missing
                    print(f"[MultiSource] {home_team} vs {away_team}: "
                          f"zh_wiki missing PK, en_wiki has PK {en_result.get('penalty_home')}-{en_result.get('penalty_away')}",
                          flush=True)
                    return en_result
                else:
                    # Score conflict — log and prefer en for knockout
                    print(f"[MultiSource] CONFLICT {home_team} vs {away_team}: "
                          f"zh={zh_hs}-{zh_as} vs en={en_hs}-{en_as}, preferring en_wiki",
                          flush=True)
                    return en_result
            else:
                # zh had no score, en has complete result
                print(f"[MultiSource] {home_team} vs {away_team}: "
                      f"zh_wiki no score, en_wiki has result", flush=True)
                return en_result
    except Exception as e:
        print(f"[MultiSource] English Wikipedia fetch failed: {e}", flush=True)

    # Fallback: return zh result even if incomplete
    return zh_result


if __name__ == "__main__":
    # Quick sanity checks
    for home, away in [
        ("美國", "巴拉圭"),
        ("墨西哥", "南非"),
        ("德國", "庫拉索"),
        ("西班牙", "維德角"),
    ]:
        print(home, "vs", away, "=>", get_match_result(home, away, "", ""))
