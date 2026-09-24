import sys, re
sys.stdout.reconfigure(encoding='utf-8')
path = r'C:\Users\danny\.openclaw\workspace\projects\Project_FIFA_WorldCup_2026_TW\dashboard\index.html'
f = open(path, 'r', encoding='utf-8')
content = f.read()
f.close()

scripts = re.findall(r'<script[^>]*src=["\']([^"\']*)["\'][^>]*>', content)
print('External scripts:')
for s in scripts:
    print(f'  {s}')

links = re.findall(r'<link[^>]*href=["\']([^"\']*)["\'][^>]*>', content)
print('CSS links:')
for l in links:
    print(f'  {l}')

# Also check for inline script
if '<script>' in content or '<script type' in content:
    print('\nHas inline script: YES')
else:
    print('\nHas inline script: NO')