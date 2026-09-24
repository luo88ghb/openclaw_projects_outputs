import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)

# Check: group stage ties - these are normal (draws in group stage)
# But we need to verify they don't have winner set incorrectly
issues = []
for m in d['matches']:
    hs = m.get('home_score')
    as_ = m.get('away_score')
    st = m.get('status')
    w = m.get('winner')
    et = m.get('extra_time')
    stage = m.get('stage')
    
    if st == 'finished' and hs is not None and as_ is not None:
        if hs == as_ and not et:
            # Group stage draw - OK, no winner needed
            if w is not None:
                issues.append(f'#{m["match_id"]} {stage}: {m["home_team"]} {hs}-{as_} {m["away_team"]} has winner={w} but is a draw!')
        elif hs != as_ and not w:
            issues.append(f'#{m["match_id"]} {stage}: {m["home_team"]} {hs}-{as_} {m["away_team"]} missing winner!')

if issues:
    print('ISSUES:')
    for i in issues:
        print(f'  {i}')
else:
    print('No issues - all draws are clean (no winner set), all non-draws have winners')

# Summary
finished = sum(1 for m in d['matches'] if m.get('status') == 'finished')
scheduled = sum(1 for m in d['matches'] if m.get('status') == 'scheduled')
null_winner = sum(1 for m in d['matches'] if m.get('status') == 'finished' and not m.get('winner') and m.get('home_score') is not None and m.get('away_score') is not None and m.get('home_score') != m.get('away_score'))
draws = sum(1 for m in d['matches'] if m.get('status') == 'finished' and m.get('home_score') == m.get('away_score') and not m.get('extra_time'))

print(f'\n=== Summary ===')
print(f'Total matches: {len(d["matches"])}')
print(f'Finished: {finished}')
print(f'Scheduled: {scheduled}')
print(f'Draws (group stage): {draws}')
print(f'Non-draw missing winner: {null_winner}')