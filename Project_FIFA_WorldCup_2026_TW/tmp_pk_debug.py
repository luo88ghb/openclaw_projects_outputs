# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import urllib.request
from bs4 import BeautifulSoup
import re

req = urllib.request.Request(
    'https://zh.wikipedia.org/zh-tw/2026%E5%B9%B4%E5%9C%8B%E9%9A%9B%E8%B6%B3%E5%8D%94%E4%B8%96%E7%95%8C%E7%9B%83',
    headers={'User-Agent': 'Mozilla/5.0'}
)
html = urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
soup = BeautifulSoup(html, 'html.parser')

# Find all rows containing PK and print their full text
for row in soup.find_all('tr'):
    row_text = row.get_text(' ', strip=True)
    if 'PK' in row_text and len(row_text) < 300:
        print(f'ROW TEXT: [{row_text}]')
        print(f'LENGTH: {len(row_text)}')
        # Try regex
        m1 = re.search(r'([\u4e00-\u9fa5\u00b7\w]+).*?PK.*?(\d+)\s*\((\d+)\)', row_text)
        if m1:
            print(f'  WINNER MATCH: team={m1.group(1)}, reg={m1.group(2)}, pen={m1.group(3)}')
        else:
            print(f'  WINNER MATCH: None')
        m2 = re.search(r'([\u4e00-\u9fa5\u00b7\w]+)\s+(\d+)\s*\((\d+)\)', row_text)
        if m2:
            print(f'  LOSER MATCH: team={m2.group(1)}, reg={m2.group(2)}, pen={m2.group(3)}')
        else:
            print(f'  LOSER MATCH: None')
        print('---')