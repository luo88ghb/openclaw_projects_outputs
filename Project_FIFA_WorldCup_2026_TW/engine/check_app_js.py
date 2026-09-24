import sys
sys.stdout.reconfigure(encoding='utf-8')

path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\dashboard\js\app.js'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find lines related to prediction data loading
keywords = ['prediction', 'fetch', 'stage', 'json', 'match', 'stagePrediction']
for i, line in enumerate(lines, 1):
    stripped = line.strip()
    if any(kw in stripped.lower() for kw in keywords):
        print(f"L{i}: {stripped}")