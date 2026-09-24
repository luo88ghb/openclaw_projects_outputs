import sys, json
sys.stdout.reconfigure(encoding='utf-8')

with open('data/matches_104.json','r',encoding='utf-8') as f:
    d = json.load(f)
matches = d['matches']

def get_match(mid):
    return [x for x in matches if x['match_id']==mid][0]

def get_loser(m):
    if m.get('extra_time') and m['home_score'] == m['away_score']:
        return None  # PK needed
    if m['home_score'] > m['away_score']:
        return m['away_team']
    elif m['away_score'] > m['home_score']:
        return m['home_team']
    return None

bracket = [
    (97, 89, 90, 'winner'),
    (98, 91, 92, 'winner'),
    (99, 93, 94, 'winner'),
    (100, 95, 96, 'winner'),
    (101, 97, 98, 'winner'),
    (102, 99, 100, 'winner'),
    (103, 101, 102, 'loser'),
    (104, 101, 102, 'winner'),
]

for mid, h_from_id, a_from_id, mode in bracket:
    m = get_match(mid)
    h_from = get_match(h_from_id)
    a_from = get_match(a_from_id)
    
    if mode == 'winner':
        h_expected = h_from['winner']
        a_expected = a_from['winner']
    else:  # loser
        h_expected = get_loser(h_from)
        a_expected = get_loser(a_from)
    
    stage = m['stage']
    ht = m['home_team']
    at = m['away_team']
    print(f'#{mid} {stage}: {ht} vs {at}')
    if mode == 'winner':
        print(f'  Expected: {h_expected} (winner #{h_from_id}) vs {a_expected} (winner #{a_from_id})')
    else:
        print(f'  Expected: {h_expected} (loser #{h_from_id}) vs {a_expected} (loser #{a_from_id})')
    
    ok = (ht == h_expected and at == a_expected) or (ht == a_expected and at == h_expected)
    status = 'OK' if ok else 'MISMATCH'
    print(f'  Status: {status}')
    
    # Show result
    hs = m.get('home_score')
    as_ = m.get('away_score')
    st = m.get('status')
    w = m.get('winner')
    print(f'  Result: HS={hs} AS={as_} status={st} winner={w}')
    print()