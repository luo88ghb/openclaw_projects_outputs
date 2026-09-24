import urllib.request
from bs4 import BeautifulSoup
import re
import json

url = 'https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
with urllib.request.urlopen(req, timeout=20) as resp:
    html = resp.read().decode('utf-8')

soup = BeautifulSoup(html, 'html.parser')
boxes = soup.find_all('div', class_='footballbox')
print(f"Found {len(boxes)} footballbox divs")

results = []
for i, box in enumerate(boxes):
    home_el = box.find(['th', 'td'], class_=re.compile(r'fhome|home', re.I))
    away_el = box.find(['th', 'td'], class_=re.compile(r'faway|away', re.I))
    score_el = box.find(['th', 'td'], class_=re.compile(r'fscore|score', re.I))
    
    home = home_el.get_text(strip=True) if home_el else "?"
    away = away_el.get_text(strip=True) if away_el else "?"
    score = score_el.get_text(strip=True) if score_el else "?"
    
    # Check for extra time / PK in score text
    has_et = "a.e.t." in score.lower() or "extra time" in score.lower()
    has_pk = "pen" in score.lower() or "pk" in score.lower()
    
    # Extract plain score digits
    score_match = re.search(r'(\d+)\s*[\u2013\-\u2212]\s*(\d+)', score)
    hs = score_match.group(1) if score_match else "?"
    as_ = score_match.group(2) if score_match else "?"
    
    # Look for PK in the full box text
    box_text = box.get_text(' ', strip=True)
    pk_match = re.search(r'penalt(?:y|ies).*(\d+)\s*[\u2013\-\u2212]\s*(\d+)', box_text, re.I)
    pk_h = pk_match.group(1) if pk_match else None
    pk_a = pk_match.group(2) if pk_match else None
    
    # Also check for (aet) marker
    aet_match = re.search(r'\(a\.?e\.?t\.?\)', box_text, re.I)
    has_aet = aet_match is not None
    
    results.append({
        "index": i + 1,
        "home": home,
        "away": away,
        "score_text": score,
        "home_score": hs,
        "away_score": as_,
        "extra_time": has_et or has_aet,
        "pk_home": pk_h,
        "pk_away": pk_a,
        "box_text_snippet": box_text[:200],
    })

# Write to file to avoid encoding issues
with open('engine/tmp_wiki_parse.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"Wrote {len(results)} results to engine/tmp_wiki_parse.json")