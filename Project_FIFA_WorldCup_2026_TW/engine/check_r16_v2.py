import json, sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\data\matches_104.json'
f = open(path, 'r', encoding='utf-8')
data = json.load(f)
f.close()

print("=== R16 詳細資料 (#89-#96) ===")
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        ht = m.get('home_team', '')
        at = m.get('away_team', '')
        d = m.get('date', '')
        t = m.get('time_taiwan', '')
        city = m.get('city', '')
        stage = m.get('stage', '')
        venue = m.get('venue', '')
        print(f"  #{mid}: {ht} vs {at}")
        print(f"       日期: {d} {t} | 城市: {city} | 場館: {venue} | 階段: {stage}")
        print()

# Now compare with Wikipedia bracket:
# From the text extraction:
# "July 5 – East Rutherford" → Winner M89 and Winner M90 play in QF
# Wait, that's QF not R16. Let me re-read the bracket more carefully.

# The bracket text shows:
# June 28 – Inglewood: South Africa 0 vs Canada 1 (M73)
# June 29 – Houston: Brazil 2 vs Japan 1 (M76)  
# June 29 – Foxborough: Germany 1(3) vs Paraguay 1(4) (M74)
# June 29 – Guadalupe: Netherlands 1(2) vs Morocco 1(3) (M75)
# June 30 – Arlington: Ivory Coast 1 vs Norway 2 (M78)
# June 30 – East Rutherford: France 3 vs Sweden 0 (M77)
# June 30 – Mexico City: Mexico 2 vs Ecuador 0 (M79)
# July 1 – Atlanta: England 2 vs DR Congo 1 (M80)
# July 1 – Santa Clara: USA 2 vs Bosnia 0 (M81)
# July 1 – Seattle: Belgium 3 vs Senegal 2 (M82)
# July 2 – Toronto: Portugal 2 vs Croatia 1 (M83)
# July 2 – Inglewood: Spain 3 vs Austria 0 (M84)
# July 2 – Vancouver: Switzerland 2 vs Algeria 0 (M85)
# July 3 – Miami Gardens: Argentina 3 vs Cape Verde 2 (M86)
# July 3 – Arlington: Australia 1(2) vs Egypt 1(4) (M88)
# July 3 – Kansas City: Colombia 1 vs Ghana 0 (M87)

# R16 bracket from Wikipedia text:
# "July 5 – East Rutherford" → Paraguay vs ???
# Wait, looking at the bracket text more carefully:

# The bracket shows:
# Winner M89 vs Winner M90 → QF at "July 9 – Foxborough"  
# Winner M91 vs Winner M92 → QF at "July 10 – Inglewood"
# Winner M93 vs Winner M94 → QF at "July 11 – Miami Gardens"  
# Winner M95 vs Winner M96 → QF at "July 11 – Kansas City"

# R16 dates from bracket:
# "July 5 – East Rutherford" → in the Canada/Paraguay bracket section
# "July 5 – Mexico City" → in the Paraguay/Norway section  
# "July 6 – Arlington" → Brazil/Norway section
# "July 6 – Seattle" → Mexico/England section

# Actually, I need to trace the bracket more carefully.
# From the extracted text:
# 
# Germany 1(3) vs Paraguay 1(4) → Paraguay advances
#   → "July 4 – Philadelphia" → Paraguay vs ??? (this seems like R16!)
#   Actually "July 4" - but R16 starts July 5 per our data
# 
# France 3 vs Sweden 0 → France advances  
#   → France goes to "July 9 – Foxborough" QF
#
# Wait - "July 4 – Philadelphia" must be R16 M89 or M90
# Let me look at the dates more carefully:
# M89: 2026-07-05 01:00 (Taiwan) = July 4 ~17:00 UTC = July 4 evening local?
# Actually 01:00 Taiwan = 17:00 UTC previous day = July 4 12:00 ET (UTC-4) → July 4 EST!
# So M89 is July 4 local time, not July 5!

# Let me check: 2026-07-05 01:00 Taiwan (UTC+8) 
# = 2026-07-04 17:00 UTC
# = 2026-07-04 13:00 EDT (UTC-4) → Philadelphia is EDT!
# So M89 = July 4 Philadelphia → Paraguay vs ???

# And 2026-07-05 05:00 Taiwan = 2026-07-04 21:00 UTC = 2026-07-04 17:00 EDT → East Rutherford?
# Hmm, but the bracket says "July 5 – East Rutherford" for one match

# Let me check what the Wikipedia bracket actually maps:
# "July 4 – Philadelphia" → in the bracket, this is in the top section
#   Germany/Paraguay winner → Paraguay → plays at Philadelphia July 4
#   This should be M89 or M90

# Looking at bracket structure:
# Top section: M73 (Canada) → M89 → QF
#              M74 (Paraguay) → M89 or M90?
# 
# Actually from the bracket text:
# "June 29 – Foxborough: Germany vs Paraguay" → Paraguay wins
# "July 4 – Philadelphia" → Paraguay vs ??? 
# Then "July 9 – Foxborough" → Paraguay vs France (QF)

# So Paraguay plays at Philadelphia July 4, then at Foxborough July 9 (QF vs France)
# That means Paraguay's R16 match is M89 (July 4 Philadelphia)

# And Canada:
# "June 28 – Inglewood: South Africa vs Canada" → Canada wins  
# "July 5 – East Rutherford" → Canada vs Morocco
# Wait no - looking more carefully at bracket:
# Canada is in a different bracket section from Paraguay

# Let me trace the bracket connections:
# Section 1: M73 winner (Canada) → R16 → QF "July 9 Foxborough" vs M74 winner (Paraguay)
# Wait, that can't be right - they'd meet in QF not R16

# Actually, re-reading the bracket:
# M74 Paraguay → "July 4 Philadelphia" R16 → "July 9 Foxborough" QF vs France
# M73 Canada → "July 5 East Rutherford" R16 → same QF bracket

# So:
# M89 (July 4 Philadelphia): Paraguay vs ??? → winner goes to QF vs France
# M90 (July 5 East Rutherford): Canada vs Morocco → winner goes to QF vs M89 winner

# But wait, the bracket says:
# "Paraguay vs France" at QF "July 9 Foxborough"
# That means M89 winner = Paraguay, and QF opponent = France
# France won M77, so France must come from M91 or another R16 match

# Let me re-trace:
# M77 France → R16 → QF "July 9 Foxborough" vs M89 winner (Paraguay)
# So France's R16 match feeds into the same QF as Paraguay's R16 match

# From bracket text:
# "France 3 vs Sweden 0" → France → "July 9 – Foxborough" (QF)
# But France needs to play R16 first!
# Actually, looking at the bracket again:
# The "July 9 – Foxborough" is QF, and it says "Winner Match 89 vs Winner Match 90"
# And France appears to be in a different section

# I think the issue is that the bracket text I have is ambiguous.
# Let me just check: what does FIFA's official match schedule say?

print()
print("=== Time conversion check ===")
# M89: 2026-07-05 01:00 Taiwan = 2026-07-04 17:00 UTC
# M90: 2026-07-05 05:00 Taiwan = 2026-07-04 21:00 UTC

# From Wikipedia bracket:
# "July 5 – East Rutherford" and "July 5 – Mexico City" for R16
# But also "July 4 – Philadelphia" for another R16 match

# Actually wait - there might be a July 4 match that I'm not seeing
# because of timezone conversion. Let me check ALL R16 match dates:
for m in data['matches']:
    mid = m.get('match_id', 0)
    if 89 <= mid <= 96:
        d = m.get('date', '')
        t = m.get('time_taiwan', '')
        city = m.get('city', '')
        ht = m.get('home_team', '')
        at = m.get('away_team', '')
        # Convert to UTC
        from datetime import datetime, timedelta
        try:
            dt_str = f"{d} {t}"
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
            utc = dt - timedelta(hours=8)
            print(f"  #{mid}: {ht} vs {at} | Taiwan={d} {t} | UTC={utc.strftime('%Y-%m-%d %H:%M')} | City={city}")
        except:
            print(f"  #{mid}: {ht} vs {at} | {d} {t} | City={city}")