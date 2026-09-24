import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)

matches = d['matches']
fixes = []

for m in matches:
    mid = m['match_id']
    hs = m.get('home_score')
    as_ = m.get('away_score')
    st = m.get('status')
    w = m.get('winner')
    et = m.get('extra_time')
    pk = m.get('penalty')
    
    # Fix: finished matches with scores but no winner
    if st == 'finished' and hs is not None and as_ is not None and not w:
        if et and hs == as_:
            # ET match tied -> check penalty
            if pk and pk[0] != pk[1]:
                w = m['home_team'] if pk[0] > pk[1] else m['away_team']
                fixes.append(f'#{mid} {m["home_team"]} vs {m["away_team"]}: PK {pk} -> winner={w}')
            else:
                # ET tied, no PK data -> need to determine
                fixes.append(f'#{mid} {m["home_team"]} vs {m["away_team"]}: ET tied {hs}-{as_}, no PK data!')
        elif hs > as_:
            w = m['home_team']
            fixes.append(f'#{mid} {m["home_team"]} vs {m["away_team"]}: {hs}-{as_} -> winner={w}')
        elif as_ > hs:
            w = m['away_team']
            fixes.append(f'#{mid} {m["home_team"]} vs {m["away_team"]}: {hs}-{as_} -> winner={w}')
        elif hs == as_ and not et:
            # Regular time tie -> should have ET or PK
            fixes.append(f'#{mid} {m["home_team"]} vs {m["away_team"]}: tied {hs}-{as_}, no ET flag!')
        
        if w:
            m['winner'] = w

# Now check bracket chain
# #97 winner -> #101 home
# #98 winner -> #101 away
# #99 winner -> #102 home
# #100 winner -> #102 away
# #101 loser -> #103 home
# #101 winner -> #104 home (or away depending on bracket)
# #102 loser -> #103 away
# #102 winner -> #104 away (or home)

m97 = [x for x in matches if x['match_id']==97][0]
m98 = [x for x in matches if x['match_id']==98][0]
m99 = [x for x in matches if x['match_id']==99][0]
m100 = [x for x in matches if x['match_id']==100][0]
m101 = [x for x in matches if x['match_id']==101][0]
m102 = [x for x in matches if x['match_id']==102][0]
m103 = [x for x in matches if x['match_id']==103][0]
m104 = [x for x in matches if x['match_id']==104][0]

print('=== Bracket chain check ===')
print(f'#97 winner={m97["winner"]} -> #101 home should be {m97["winner"]} (actual: {m101["home_team"]})')
print(f'#98 winner={m98["winner"]} -> #101 away should be {m98["winner"]} (actual: {m101["away_team"]})')
print(f'#99 winner={m99["winner"]} -> #102 home should be {m99["winner"]} (actual: {m102["home_team"]})')
print(f'#100 winner={m100["winner"]} -> #102 away should be {m100["winner"]} (actual: {m102["away_team"]})')
print(f'#101 loser -> #103 home should be loser of #101 (actual: {m103["home_team"]})')
print(f'#102 loser -> #103 away should be loser of #102 (actual: {m103["away_team"]})')
print(f'#101 winner -> #104 home should be winner of #101 (actual: {m104["home_team"]})')
print(f'#102 winner -> #104 away should be winner of #102 (actual: {m104["away_team"]})')

print()
print('=== Fixes needed ===')
for f in fixes:
    print(f)

# Apply fixes
print()
print('=== Applying winner fixes ===')
for m in matches:
    if m.get('status') == 'finished' and m.get('home_score') is not None and m.get('away_score') is not None and not m.get('winner'):
        hs = m['home_score']; as_ = m['away_score']
        et = m.get('extra_time'); pk = m.get('penalty')
        if et and hs == as_ and pk and pk[0] != pk[1]:
            m['winner'] = m['home_team'] if pk[0] > pk[1] else m['away_team']
        elif hs > as_:
            m['winner'] = m['home_team']
        elif as_ > hs:
            m['winner'] = m['away_team']

# Verify #103 and #104
print(f'#103: {m103["home_team"]} {m103["home_score"]}-{m103["away_score"]} {m103["away_team"]} winner={m103["winner"]} status={m103["status"]}')
print(f'#104: {m104["home_team"]} vs {m104["away_team"]} status={m104["status"]} winner={m104["winner"]}')

# #103 is finished, #104 should be ready to play
# Check if #104 teams are correct based on bracket
w101 = m101['winner']  # Spain
w102 = m102['winner']  # Argentina
print(f'#104 should be: {w101} vs {w102}')
print(f'#104 actual:    {m104["home_team"]} vs {m104["away_team"]}')

if m104['home_team'] == w101 and m104['away_team'] == w102:
    print('Bracket #104: OK')
elif m104['home_team'] == w102 and m104['away_team'] == w101:
    print('Bracket #104: OK (swapped)')
else:
    print('Bracket #104: MISMATCH - needs fix')
    m104['home_team'] = w101
    m104['away_team'] = w102
    print(f'  -> Fixed to {w101} vs {w102}')

# Save
with open('data/matches_104.json','w',encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=2)
print()
print('Saved to matches_104.json')