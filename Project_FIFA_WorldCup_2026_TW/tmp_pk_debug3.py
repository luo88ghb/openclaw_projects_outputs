# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import re

# The actual row texts from the bracket
loser_texts = [
    '德國 1 (3)',
    '荷蘭 1 (2)',
]

for text in loser_texts:
    print(f'Text: [{text}]')
    # The issue might be the space character - check what kind of space
    for i, ch in enumerate(text):
        print(f'  pos {i}: [{ch}] ord={ord(ch)}')
    # Try regex
    m = re.search(r'([\u4e00-\u9fa5\u00b7\w]+)\s+(\d+)\s*\((\d+)\)', text)
    if m:
        print(f'  MATCH: team={m.group(1)}, reg={m.group(2)}, pen={m.group(3)}')
    else:
        print(f'  NO MATCH')
    # Try alternate regex - the space might be \xa0 (non-breaking space)
    m2 = re.search(r'([\u4e00-\u9fa5\u00b7\w]+)[\s\xa0]+(\d+)\s*\((\d+)\)', text)
    if m2:
        print(f'  MATCH2: team={m2.group(1)}, reg={m2.group(2)}, pen={m2.group(3)}')
    print('---')