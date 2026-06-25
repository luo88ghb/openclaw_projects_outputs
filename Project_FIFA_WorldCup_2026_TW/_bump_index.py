import re

path = 'dashboard/index.html'
with open(path, 'r', encoding='utf-8') as f:
    c = f.read()

# update download timestamp line
c = c.replace('<!-- 下載時間: 2026-06-25 07:50:00 Asia/Taipei | 版本: v2.2.14 -->',
              '<!-- 下載時間: 2026-06-25 19:40:00 Asia/Taipei | 版本: v2.2.14 -->')

# update last-update span
c = c.replace('2026-06-25 07:50:00（台北時間）', '2026-06-25 19:40:00（台北時間）')

# bump JS cache-buster
c = c.replace('<script src="js/app.js?v=2.2.13"></script>', '<script src="js/app.js?v=2.2.14"></script>')

with open(path, 'w', encoding='utf-8') as f:
    f.write(c)

print('updated', path)
