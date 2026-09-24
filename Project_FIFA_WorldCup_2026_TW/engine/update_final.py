import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)

m104 = [x for x in d['matches'] if x['match_id']==104][0]
print(f'Before: #{m104["match_id"]} {m104["home_team"]} vs {m104["away_team"]} status={m104["status"]} HS={m104.get("home_score")} AS={m104.get("away_score")} winner={m104.get("winner")} ET={m104.get("extra_time")}')

# Update #104: Spain 1-0 Argentina (ET, Ferran Torres 106')
m104['home_score'] = 1
m104['away_score'] = 0
m104['status'] = 'finished'
m104['winner'] = '西班牙'
m104['extra_time'] = True
m104['penalty'] = None

print(f'After:  #{m104["match_id"]} {m104["home_team"]} {m104["home_score"]}-{m104["away_score"]} {m104["away_team"]} status={m104["status"]} winner={m104["winner"]} ET={m104["extra_time"]}')

with open('data/matches_104.json','w',encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=2)

print('Saved.')

# Final verification
finished = sum(1 for m in d['matches'] if m.get('status') == 'finished')
scheduled = sum(1 for m in d['matches'] if m.get('status') == 'scheduled')
print(f'Total: {len(d["matches"])} | Finished: {finished} | Scheduled: {scheduled}')

# Champion
champion = m104['winner']
print(f'Champion: {champion}')