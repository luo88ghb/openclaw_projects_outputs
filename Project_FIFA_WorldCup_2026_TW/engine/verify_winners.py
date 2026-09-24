import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

# Check winner field for #73-88
print("=== 32強 winner check ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 73 <= mid <= 88:
        ht = m.get('home_team', '?')
        at = m.get('away_team', '?')
        hs = m.get('home_score', None)
        as_ = m.get('away_score', None)
        w = m.get('winner', None)
        et = m.get('extra_time', None)
        # Determine winner from score if winner is None
        actual_winner = w
        if w is None and hs is not None and as_ is not None:
            if hs > as_:
                actual_winner = ht
            elif as_ > hs:
                actual_winner = at
            elif et:
                # Need PK info
                pk = m.get('penalty_shootout', None)
                if pk:
                    ph, pa = pk.split('-') if '-' in str(pk) else (None, None)
                    if ph and pa:
                        actual_winner = ht if int(ph) > int(pa) else at
        print(f"  #{mid} {ht} vs {at} | {hs}-{as_} | winner={w} | computed={actual_winner}")

# Now compute the actual R16 matchups from winners
print("\n=== 16強 actual matchups (from 32強 winners) ===")
r32_winners = {}
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 73 <= mid <= 88:
        ht = m.get('home_team', '?')
        at = m.get('away_team', '?')
        hs = m.get('home_score', None)
        as_ = m.get('away_score', None)
        w = m.get('winner', None)
        et = m.get('extra_time', None)
        pk = m.get('penalty_shootout', None)
        
        if w is None and hs is not None and as_ is not None:
            if hs > as_:
                w = ht
            elif as_ > hs:
                w = at
            elif et and pk and '-' in str(pk):
                ph, pa = str(pk).split('-')
                w = ht if int(ph) > int(pa) else at
        
        r32_winners[mid] = w
        print(f"  #{mid} winner: {w}")

# Map to R16 matches
r16_map = {
    89: (73, 75),  # 巴拉圭 vs 摩洛哥? No... let me check actual
    90: (74, 76),
}

# Actually let me just print the current R16 matches
print("\n=== Current R16 matches in data ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        ht = m.get('home_team', '?')
        at = m.get('away_team', '?')
        print(f"  #{mid}: {ht} vs {at}")

# Check if R16 teams match R32 winners
print("\n=== Verification: R16 teams vs R32 winners ===")
r32_winners_set = set(v for v in r32_winners.values() if v)
r16_teams = set()
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        r16_teams.add(m.get('home_team', ''))
        r16_teams.add(m.get('away_team', ''))

print(f"  R32 winners: {sorted(r32_winners_set)}")
print(f"  R16 teams: {sorted(r16_teams)}")
print(f"  R32 winners not in R16: {r32_winners_set - r16_teams}")
print(f"  R16 teams not in R32 winners: {r16_teams - r32_winners_set}")