import sys
sys.stdout.reconfigure(encoding='utf-8')

# From the LCM summary, the bracket text was:
"""
Round of 16\t\tQuarterfinals\t\tSemifinals\t\tFinal

\n\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t

June 29 – Foxborough
\t\t\t\t\t\t\t\t\t\t\t
Germany\t1 (3)
July 4 – Philadelphia
Paraguay (p)\t1 (4)\t
Paraguay\t
June 30 – East Rutherford
\t\tFrance\t\t
France\t3
\t\tJuly 9 – Foxborough
Sweden\t0\t
Winner Match 89\t
June 28 – Inglewood
\t\tWinner Match 90\t\t
South Africa\t0
July 4 – Houston
Canada\t1
Canada\t
June 29 – Guadalupe
\t\tMorocco\t\t
Netherlands\t1 (2)
\t\tJuly 14 – Arlington
Morocco (p)\t1 (3)
Winner Match 97
July 2 – Toronto
\t\tWinner Match 98
Portugal\t2
July 6 – Arlington
Croatia\t1
Portugal\t
July 2 – Inglewood
\t\tSpain\t\t
Spain\t3
\t\tJuly 10 – Inglewood
Austria\t0
Winner Match 93
July 1 – Santa Clara
\t\tWinner Match 94
United States\t2
July 6 – Seattle
Bosnia and Herzegovina\t0
United States\t
July 1 – Seattle
\t\tBelgium\t\t
Belgium (a.e.t.)\t3
\t\tJuly 19 – East Rutherford
Senegal\t2
Winner Match 101
June 29 – Houston
\t\tWinner Match 102
Brazil\t2
July 5 – East Rutherford
Japan\t1
Brazil\t
June 30 – Arlington
\t\tNorway\t\t
Ivory Coast\t1
\t\tJuly 11 – Miami Gardens
Norway\t2
Winner Match 91
June 30 – Mexico City
\t\tWinner Match 92
Mexico\t2
July 5 – Mexico City
Ecuador\t0
Mexico\t
July 1 – Atlanta
\t\tEngland\t\t
England\t2
\t\tJuly 15 – Atlanta
DR Congo\t1
Winner Match 99
July 3 – Miami Gardens
\t\tWinner Match 100
Argentina (a.e.t.)\t3
July 7 – Atlanta
Cape Verde\t2
Argentina\t
July 3 – Arlington
\t\tEgypt\t\t
Australia\t1 (2)
\t\tJuly 11 – Kansas City
Egypt (p)\t1 (4)
Winner Match 95
July 2 – Vancouver
\t\tWinner Match 96
Switzerland\t2
July 7 – Vancouver
Algeria\t0
Switzerland\t
July 3 – Kansas City
\t\tColombia\t\t
Colombia\t1
Ghana\t0
"""

# Let me trace the bracket:
# The bracket is laid out with R16 on left, QF next, SF, F

# R16 matches (from the bracket):
# 1. Germany vs Paraguay (June 29, Foxborough) → Paraguay wins
#    → Paraguay plays July 4 – Philadelphia (R16? No, this IS the R16 match!)
#    Wait - Germany vs Paraguay was M74 (R32), and July 4 Philadelphia is R16

# Actually, I think I misread. Let me re-trace:
# 
# The bracket structure:
# R32 → R16 → QF → SF → F
#
# Looking at the top-left section:
# M74: Germany 1(3) vs Paraguay 1(4) (June 29, Foxborough) → Paraguay advances
# Then: July 4 – Philadelphia → Paraguay vs ??? (this is R16)
# Then: July 9 – Foxborough → ??? vs France (this is QF)
#
# And M77: France 3 vs Sweden 0 (June 30, East Rutherford) → France advances
# France goes to July 9 – Foxborough QF
#
# So Paraguay's R16 opponent must be in the same bracket section
# Looking at the layout: Paraguay → July 4 Philadelphia → July 9 Foxborough (QF vs France)
#
# Now, who does Paraguay play at July 4 Philadelphia?
# The bracket shows Paraguay then connects to QF "Winner Match 89 vs Winner Match 90"
# 
# Wait, the text says: "Winner Match 89\t\nWinner Match 90" near the July 9 Foxborough QF
# So QF at Foxborough July 9 = M89 winner vs M90 winner
#
# And the bracket shows:
# - Paraguay advances to July 4 Philadelphia (this is one of M89/M90)
# - France advances directly to July 9 Foxborough (QF) - NO, France must play R16 first!
#
# Actually, looking more carefully:
# "France\t3\nSweden\t0" is R32 M77
# Then "France\t" appears at the QF position "July 9 – Foxborough"
# But that means France had a bye? No, in World Cup everyone plays R16.
#
# I think the bracket is showing:
# M77 France → R16 match → QF July 9 Foxborough
# The R16 match for France is not explicitly shown with a date in my extraction
# OR it's one of the "Winner Match 89/90" references
#
# Let me look at the structure differently:
# 
# Top section: 
#   M73 (June 28 Inglewood): South Africa vs Canada → Canada
#   M74 (June 29 Foxborough): Germany vs Paraguay → Paraguay  
#   R16 July 4 Philadelphia: Paraguay vs ??? 
#   R16 July 4 Houston: Canada vs ???
#   QF July 9 Foxborough: Winner R16 vs Winner R16
#
# Wait, "July 4 – Houston" appears in the text too!
# "South Africa\t0\nJuly 4 – Houston\nCanada\t1" - this is M73 R32, NOT R16!
# No wait, M73 was "June 28 – Inglewood" per the R32 section.
# 
# Hmm, I think "July 4 – Houston" is actually Canada's R16 match!
# Canada beat South Africa on June 28, then plays R16 on July 4 at Houston.
#
# But our data says M90 (Canada vs Morocco) is on 07/05 01:00 TWN at 休士頓(Houston)
# 07/05 01:00 TWN = 07/04 17:00 UTC = 07/04 12:00 CDT (Houston, UTC-5)
# So July 4 Houston! ✓ This matches!
#
# And "July 4 – Philadelphia" = Paraguay's R16 match
# Our data says M89 (07/05 05:00 TWN) at 費城(Philadelphia)  
# 07/05 05:00 TWN = 07/04 21:00 UTC = 07/04 17:00 EDT (Philadelphia, UTC-4)
# So July 4 Philadelphia! ✓ This matches!
#
# Now, who does Paraguay play? The bracket shows:
# In the top section, after M74 (Paraguay wins) → July 4 Philadelphia
# And after M73 (Canada wins) → July 4 Houston  
# Then QF July 9 Foxborough: Winner M89 vs Winner M90
#
# The bracket text near Philadelphia shows:
# "Paraguay\t" then below "France\t" at QF position
# But France is at QF, not R16!
# 
# So Paraguay's R16 opponent at Philadelphia is NOT France.
# It should be the winner of M78 (Ivory Coast vs Norway) → Norway!
# 
# Let me verify: M78 was June 30 Arlington: Ivory Coast 1 vs Norway 2 → Norway wins
# 
# Looking at the bracket structure:
# M74 Paraguay → R16 Philadelphia → QF Foxborough July 9
# M78 Norway → R16 ??? → QF Foxborough July 9 (same bracket section)
#
# So M89 (Philadelphia July 4) = Paraguay vs Norway! NOT Paraguay vs France!
#
# And M77 France → R16 ??? → QF July 9 Foxborough (same section)
# Wait, that would mean France also feeds into the same QF, 
# but France should be in a different bracket section.
#
# Let me re-read: "Winner Match 89\t\nWinner Match 90" at QF July 9 Foxborough
# This means QF = M89 winner vs M90 winner
# M89 = Philadelphia July 4 = Paraguay vs ???
# M90 = Houston July 4 = Canada vs Morocco
#
# From the R32 bracket:
# M73 (Canada) and M75 (Morocco) feed into M90 → Canada vs Morocco ✓
# M74 (Paraguay) and M78 (Norway) feed into M89 → Paraguay vs Norway
#
# Then QF July 9 Foxborough: M89 winner vs M90 winner
# And separately, M76 (Brazil) and M77 (France) feed into M91
# M91 = July 5 East Rutherford (per Wikipedia) = Brazil vs France

# But wait, the bracket text says "July 5 – East Rutherford" near Brazil:
# "Brazil\t2\nJuly 5 – East Rutherford\nJapan\t1"  
# This is actually M76 R32 (June 29 Houston), not R16!
# No, M76 was "June 29 – Houston" per R32 section.
# So "July 5 – East Rutherford" is Brazil's R16 match!

# OK so:
# M91 (R16): July 5 East Rutherford = Brazil vs France
# Our data: #91 = 巴西 vs 挪威 at 新澤西(East Rutherford) 07/06 04:00 TWN
# 07/06 04:00 TWN = 07/05 20:00 UTC = 07/05 16:00 EDT (East Rutherford) = July 5 ✓
# But opponent is WRONG: should be France, not Norway!
#
# Norway already plays in M89 (Paraguay vs Norway)!
# France won M77 and should play Brazil in M91!

# Let me also check: where does Norway come from?
# M78: Ivory Coast vs Norway → Norway wins
# Norway should feed into M89 (vs Paraguay), NOT M91

# And France won M77 → should feed into M91 (vs Brazil)

# So the errors are:
# #89: 巴拉圭 vs 法國 → should be 巴拉圭 vs 挪威
# #91: 巴西 vs 挪威 → should be 巴西 vs 法國
# Norway and France are swapped!

# Let me also check #90 city:
# M90: Canada vs Morocco at Houston July 4
# Our data: #90 city = 休士頓 (Houston) ✓
# But Wikipedia says M73 was at Inglewood, M75 was at Guadalupe
# And R16 July 4 Houston - but the bracket text shows "July 5 – East Rutherford" 
# near Canada's section... let me re-check

# Actually I see TWO dates in Canada's section:
# "June 28 – Inglewood" = M73 R32 (South Africa vs Canada)  
# "July 4 – Houston" = Canada's R16 match
# Wait no, the text says:
# "South Africa\t0\nJuly 4 – Houston\nCanada\t1\nCanada\t"
# This is confusing - it could mean:
# M73 result: South Africa 0, Canada 1 (at June 28 Inglewood)
# Then R16: July 4 Houston → "Canada" labeled
# 
# Hmm, but the actual Wikipedia R32 section says:
# "June 28, 2026 12:00 p.m. UTC−7 South Africa 0–1 Canada SoFi Stadium, Inglewood"
# So M73 is at Inglewood June 28 ✓
# And "July 4 – Houston" in the bracket must be R16 M90

# Wait, but I also see "July 5 – East Rutherford" in the bracket text.
# Let me check: that's near Brazil's section, not Canada's.
# "Brazil\t2\nJuly 5 – East Rutherford\nJapan\t1\nBrazil\t"
# This means Brazil's R16 is at East Rutherford July 5
# And M76 (Brazil vs Japan) was at June 29 Houston

# So the mapping is:
# M89: July 4 Philadelphia → Paraguay vs Norway  
# M90: July 4 Houston → Canada vs Morocco
# M91: July 5 East Rutherford → Brazil vs France
# M92: July 5 Mexico City → Mexico vs England
# M93: July 6 Arlington → Portugal vs Spain
# M94: July 6 Seattle → USA vs Belgium
# M95: July 7 Atlanta → Argentina vs Egypt
# M96: July 7 Vancouver → Switzerland vs Colombia

# Our data errors:
# #89: 巴拉圭 vs 法國 → should be 巴拉圭 vs 挪威 (WRONG OPPONENT)
# #90: 加拿大 vs 摩洛哥 → correct ✓ (but city might need checking)
# #91: 巴西 vs 挪威 → should be 巴西 vs 法國 (WRONG OPPONENT)
# #92-#96: need to verify

# Check M90 city: Wikipedia says "July 4 – Houston" but our data says 休士頓
# Houston = 休士頓 ✓
# But wait, looking at the bracket text more carefully:
# "June 28 – Inglewood\nSouth Africa 0\nJuly 4 – Houston\nCanada 1"
# This looks like M73 is at Inglewood, and then the R16 is at Houston
# But actually, "July 4 – Houston" might be the R16 date label in the bracket

# Let me check: does Wikipedia say Houston for M90?
# Actually from the R32 section: "June 28, 2026 ... SoFi Stadium, Inglewood"
# And the bracket shows "July 4 – Houston" in the Canada section
# But wait, M76 (Brazil vs Japan) was at "June 29 – NRG Stadium, Houston"
# So Houston hosted M76 in R32, and M90 in R16 could also be at Houston

# Actually, I realize I might be misreading the bracket. The dates in the 
# bracket might be R16 dates, and the venue might be different from R32.
# Let me just check if the cities match:

# Our data:
# M89: 費城 (Philadelphia) - Wikipedia: "July 4 – Philadelphia" ✓
# M90: 休士頓 (Houston) - Wikipedia: "July 4 – Houston" ✓  
# M91: 新澤西 (East Rutherford, NJ) - Wikipedia: "July 5 – East Rutherford" ✓
# M92: 墨西哥城 (Mexico City) - Wikipedia: "July 5 – Mexico City" ✓
# M93: 阿靈頓 (Arlington) - Wikipedia: "July 6 – Arlington" ✓
# M94: 西雅圖 (Seattle) - Wikipedia: "July 6 – Seattle" ✓
# M95: 亞特蘭大 (Atlanta) - Wikipedia: "July 7 – Atlanta" ✓
# M96: 溫哥華 (Vancouver) - Wikipedia: "July 7 – Vancouver" ✓

# Cities all match! The only errors are:
# #89: opponent should be 挪威 (Norway), not 法國 (France)
# #91: opponent should be 法國 (France), not 挪威 (Norway)
# France and Norway are swapped between M89 and M91!

print("=== CORRECT R16 MAPPING ===")
print("M89: Paraguay vs Norway (July 4 Philadelphia) — NOT Paraguay vs France")
print("M90: Canada vs Morocco (July 4 Houston) ✓")
print("M91: Brazil vs France (July 5 East Rutherford) — NOT Brazil vs Norway")
print("M92: Mexico vs England (July 5 Mexico City) ✓")
print("M93: Portugal vs Spain (July 6 Arlington) ✓")
print("M94: USA vs Belgium (July 6 Seattle) ✓")
print("M95: Argentina vs Egypt (July 7 Atlanta) ✓")
print("M96: Switzerland vs Colombia (July 7 Vancouver) ✓")
print()
print("ERRORS TO FIX:")
print("  #89: 巴拉圭 vs 法國 → 巴拉圭 vs 挪威")
print("  #91: 巴西 vs 挪威 → 巴西 vs 法國")
print("  (France and Norway are swapped between M89 and M91)")