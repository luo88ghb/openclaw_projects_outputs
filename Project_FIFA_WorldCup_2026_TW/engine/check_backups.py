import json, sys
sys.stdout.reconfigure(encoding='utf-8')

base = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data'

# Check what predictions look like in the earliest backup vs current
backups = [
    'matches_104.json.bak_2026-06-16',
    'matches_104.json.bak_2026-06-20T0446',
    'matches_104.json.bak_scores',
    'matches_104.json.bak_scores_v2',
    'matches_104.json.bak_r32_fix',
    'matches_104.json.bak_sync',
    'matches_104.json',  # current
]

for fn in backups:
    try:
        f = open(f'{base}\\{fn}', 'r', encoding='utf-8')
        d = json.load(f)
        f.close()
        matches = d.get('matches', d) if isinstance(d, dict) else d
        if isinstance(matches, dict):
            matches = matches.get('matches', [])
        
        # Count predictions and check stages
        has_pred = sum(1 for m in matches if 'prediction' in m)
        total = len(matches) if isinstance(matches, list) else '?'
        
        # Check a few key matches
        m89 = next((m for m in matches if m.get('match_id') == 89), None)
        m73 = next((m for m in matches if m.get('match_id') == 73), None)
        
        print(f"\n=== {fn} ===")
        print(f"  Total matches: {total}, Has prediction: {has_pred}")
        if m89:
            ht = m89.get('home_team', '?')
            at = m89.get('away_team', '?')
            st = m89.get('status', '?')
            print(f"  M89: {ht} vs {at} | status={st}")
        if m73:
            ht = m73.get('home_team', '?')
            at = m73.get('away_team', '?')
            st = m73.get('status', '?')
            hs = m73.get('home_score', '?')
            as_ = m73.get('away_score', '?')
            print(f"  M73: {ht} vs {at} | score={hs}-{as_} | status={st}")
    except Exception as e:
        print(f"\n=== {fn} === ERROR: {e}")