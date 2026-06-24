"""Simulate bracket prediction for L1/L2 to verify output."""
import json
import urllib.request

BASE = 'http://127.0.0.1:8765'

def fetch(path):
    return json.loads(urllib.request.urlopen(BASE + path).read())

matches = fetch('/api/matches')['matches']
teams = {t['name_zh']: t for t in fetch('/api/teams')['teams']}
elo = fetch('/api/elo_ratings')
for t in teams.values():
    t['elo_rating'] = elo.get(t['name_zh'], elo.get(t['name_en'], 1500))


def is_finished(m):
    return m.get('status') == 'finished' or (
        m.get('home_score') is not None and m.get('away_score') is not None
    )


def compute_groups(model):
    """model: 'l1' or 'l2'."""
    def strength(name):
        t = teams.get(name, {})
        if model == 'l2':
            rating = t.get('elo_rating') or t.get('fifa_ranking') or 999
            return max(0, (rating - 1200) / 12)
        return max(0, 100 - (t.get('fifa_ranking') or 999))

    groups = {}
    for m in matches:
        if m.get('group'):
            groups.setdefault(m['group'], []).append(m)

    result = []
    for g in sorted(groups):
        standings = {}
        for m in groups[g]:
            for side in ('home_team', 'away_team'):
                name = m[side]
                if name not in standings:
                    t = teams.get(name, {})
                    standings[name] = {
                        'team': name,
                        'flag': t.get('flag', ''),
                        'fifa_ranking': t.get('fifa_ranking', 999),
                        'elo_rating': t.get('elo_rating', 1500),
                        'p': 0, 'w': 0, 'd': 0, 'l': 0,
                        'gf': 0, 'ga': 0, 'pts': 0,
                    }
            if is_finished(m):
                hs, aws = m['home_score'], m['away_score']
                standings[m['home_team']]['p'] += 1
                standings[m['away_team']]['p'] += 1
                standings[m['home_team']]['gf'] += hs
                standings[m['home_team']]['ga'] += aws
                standings[m['away_team']]['gf'] += aws
                standings[m['away_team']]['ga'] += hs
                if hs > aws:
                    standings[m['home_team']]['w'] += 1
                    standings[m['home_team']]['pts'] += 3
                    standings[m['away_team']]['l'] += 1
                elif hs == aws:
                    for side in (m['home_team'], m['away_team']):
                        standings[side]['d'] += 1
                        standings[side]['pts'] += 1
                else:
                    standings[m['away_team']]['w'] += 1
                    standings[m['away_team']]['pts'] += 3
                    standings[m['home_team']]['l'] += 1
            else:
                home_s = strength(m['home_team'])
                away_s = strength(m['away_team'])
                total = home_s + away_s
                home_win = home_s / total if total else 0.5
                away_win = away_s / total if total else 0.5
                draw = 0.25
                nh = home_win * (1 - draw)
                na = away_win * (1 - draw)
                standings[m['home_team']]['pts'] += nh * 3 + draw * 1
                standings[m['away_team']]['pts'] += na * 3 + draw * 1
                standings[m['home_team']]['p'] += 1
                standings[m['away_team']]['p'] += 1

        rows = sorted(
            standings.values(),
            key=lambda r: (r['pts'], r['gf'] - r['ga']),
            reverse=True,
        )
        result.append({'group': g, 'rows': rows})
    return result


def bracket_for(model):
    rank_field = 'elo_rating' if model == 'l2' else 'fifa_ranking'
    groups = compute_groups(model)
    top2 = []
    for g in groups:
        for idx, r in enumerate(g['rows'][:2]):
            r['seed'] = f"{g['group']}{idx+1}"
            r['modelRank'] = r.get(rank_field, 999)
            r['source'] = 'group_top2'
            top2.append(r)

    third = []
    for g in groups:
        r = g['rows'][2] if len(g['rows']) > 2 else None
        if r:
            r['seed'] = f"{g['group']}3"
            r['modelRank'] = r.get(rank_field, 999)
            r['source'] = 'best_third'
            third.append(r)
    third.sort(key=lambda r: (r['pts'], r['gf'] - r['ga']), reverse=True)
    third = third[:8]

    qualified = top2 + third

    if model == 'l2':
        qualified.sort(key=lambda r: r['modelRank'], reverse=True)
    else:
        qualified.sort(key=lambda r: r['modelRank'])

    return qualified[:4]


def strength_score(team, model):
    if model == 'l2':
        elo = team.get('elo_rating') or 1500
        return max(0, min(1, (elo - 1200) / 1200))
    rank = team.get('fifa_ranking') or 200
    return max(0, min(1, 1 - (rank - 1) / 200))


def prob(team, model):
    return max(5, min(95, round(strength_score(team, model) * 100)))


if __name__ == '__main__':
    for model in ('l1', 'l2'):
        top4 = bracket_for(model)
        print(f'{model.upper()} top4:')
        for r in top4:
            print(f"  {r['team']:12s} FIFA={r['fifa_ranking']:3d} Elo={r['elo_rating']:4d} prob={prob(r, model)}%")
        champ, runner, third = top4[0], top4[1], top4[2]
        cp = prob(champ, model)
        rp = max(5, min(cp - 5, prob(runner, model)))
        tp = max(5, min(rp - 5, prob(third, model)))
        print(f"  Champion: {champ['team']} {cp}%, Runner-up: {runner['team']} {rp}%, Third: {third['team']} {tp}%")
        print()
