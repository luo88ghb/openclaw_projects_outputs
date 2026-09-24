import json, sys
sys.stdout.reconfigure(encoding='utf-8')

# Check current QF/SF/Final placeholder text
path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

print("=== QF/SF/Final (#97-#104) ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 97 <= mid <= 104:
        ht = m.get('home_team', '')
        at = m.get('away_team', '')
        d = m.get('date', '')
        t = m.get('time_taiwan', '')
        st = m.get('status', '')
        print(f"  #{mid}: {ht} vs {at} | {d} {t} | {st}")

# These should remain as placeholders since R16 hasn't been played yet
# But let me verify they reference correct match numbers
# Per Wikipedia bracket:
# QF1 (M97): Winner M89 vs Winner M90 → July 9 Foxborough
# QF2 (M98): Winner M93 vs Winner M94 → July 10 Inglewood  
# QF3 (M99): Winner M91 vs Winner M92 → July 11 Miami Gardens
# QF4 (M100): Winner M95 vs Winner M96 → July 11 Kansas City
# SF1 (M101): Winner M97 vs Winner M98 → July 15 Atlanta
# SF2 (M102): Winner M99 vs Winner M100 → July 15 Atlanta (wait, check)
# Actually: SF at "July 14 – Arlington" and "July 15 – Atlanta"
# 3rd place (M103): Loser M101 vs Loser M102 → July 18 Miami Gardens  
# Final (M104): Winner M101 vs Winner M102 → July 19 East Rutherford

print()
print("=== Verifying QF/SF/Final structure ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if mid == 97:
        print(f"  M97 (QF1): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M89 vs Winner M90")
    elif mid == 98:
        print(f"  M98 (QF2): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M93 vs Winner M94")
    elif mid == 99:
        print(f"  M99 (QF3): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M91 vs Winner M92")
    elif mid == 100:
        print(f"  M100 (QF4): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M95 vs Winner M96")
    elif mid == 101:
        print(f"  M101 (SF1): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M97 vs Winner M98")
    elif mid == 102:
        print(f"  M102 (SF2): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M99 vs Winner M100")
    elif mid == 103:
        print(f"  M103 (3rd): {m.get('home_team','')} vs {m.get('away_team','')} → should be Loser M101 vs Loser M102")
    elif mid == 104:
        print(f"  M104 (Final): {m.get('home_team','')} vs {m.get('away_team','')} → should be Winner M101 vs Winner M102")