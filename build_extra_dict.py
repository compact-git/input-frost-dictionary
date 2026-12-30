#!/usr/bin/env python3
"""公開辞書(Mozc UT系)から、Android用の追加辞書 dictionary_extra.txt を作る。

使う辞書とライセンス:
  jawiki(CC BY-SA) / sudachidict(Apache-2.0) / personal-names(Apache-2.0) / place-names(日本郵便, 著作権主張なし)
使い方: build_extra_dict.py <UT辞書のフォルダ> <mozcのdictionary_ossフォルダ> <出力>
"""
import bz2, collections, glob, re, sys, unicodedata

ut, oss, out = sys.argv[1:4]
BOOST = int(sys.argv[4]) if len(sys.argv) > 4 else 0   # 長い読みの固有名詞を強める量(1文字あたり)
NAME = int(sys.argv[5]) if len(sys.argv) > 5 else 0    # Wikipediaに項目がある人名を強める量
READ = re.compile(r'^[ぁ-ゖー]+$')
BAD = re.compile(r'[☆★♡♥♪♫※◆■●○△▲→←↑↓\t"]')
KANA_ONLY = re.compile(r'^[ぁ-ゖァ-ヺー・]+$')
EXCLUDE = {'彼方側'}              # 普段の表記を押しのける語

def norm(s):
    return unicodedata.normalize('NFKC', s).replace('~', '〜')

def h2k(s):
    return ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)

ids = {}
for line in open(f'{oss}/id.def', encoding='utf-8'):
    i, name = line.rstrip('\n').split(' ', 1)
    ids[name] = i
NOUN = ids['名詞,一般,*,*,*,*,*']
PERSON = ids['名詞,固有名詞,人名,一般,*,*,*']
SEI, MEI = ids['名詞,固有名詞,人名,姓,*,*,*'], ids['名詞,固有名詞,人名,名,*,*,*']
PLACE = ids['名詞,固有名詞,地域,一般,*,*,*']

have = set()
known = set()                 # mozcが既に持つ読み
surname = collections.defaultdict(set)
for f in glob.glob(f'{oss}/dictionary0*.txt'):
    for line in open(f, encoding='utf-8'):
        c = line.rstrip('\n').split('\t')
        have.add((c[0], norm(c[4])))
        known.add(c[0])
        if c[1] == c[2] == SEI: surname[c[0]].add(c[4])

def load(name):
    with bz2.open(f'{ut}/mozcdic-ut-{name}/mozcdic-ut-{name}.txt.bz2', 'rt', encoding='utf-8') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            if len(c) == 5:
                yield c[0], int(c[3]), norm(c[4])

jawiki = list(load('jawiki'))
# Wikipediaの項目名で「その語で始まる項目」の数を数え、知名度の目安にする
titles = sorted({s for _, _, s in jawiki})
hits = {}
n = len(titles)
for i, t in enumerate(titles):
    c = 1
    while c < 30 and i + c < n and titles[i + c].startswith(t):
        c += 1
    hits[t] = c

def japanese_name(y, s):
    """mozcが知っている姓で始まる氏名か(中国人名などが普通の語を押しのけるのを防ぐ)"""
    return any(any(s.startswith(x) for x in surname.get(y[:i], ())) for i in range(2, len(y)))

stat = collections.Counter()
res = {}
def add(src, y, cost, s, lid, rid):
    if (y, s) in have:
        stat[src, '既にある'] += 1; return
    if not READ.match(y) or not 2 < len(y) <= 24 or not 2 <= len(s) <= 25 or BAD.search(s) or s in EXCLUDE:
        stat[src, '不要'] += 1; return
    if s == h2k(y) and y in known:       # 単なるカタカナ書きは候補に自動で出る
        stat[src, '不要'] += 1; return
    h = hits.get(s, 0)
    if len(y) == 3 and h < 2:            # 短い読みは普段の変換の邪魔になりやすい
        stat[src, '不要'] += 1; return
    if s == y:                            # ひらがなだけの語は分節を壊しやすい
        stat[src, '不要'] += 1; return
    if s.isascii():
        if h == 0:
            stat[src, '不要'] += 1; return
        cost = 9000 + cost // 20
    elif h == 0:
        cost = 9000 + cost // 20
    elif h == 1:
        cost = 8000 + cost // 20
    else:
        cost = 8000 - h * 10
    if len(y) <= 4:
        cost += 700
    elif h and not s.isascii():           # 長い読みほど同音語が少なく、強めても安全
        cost -= min(5, len(y) - 4) * BOOST
    if y in known and lid == NOUN:        # mozcが知っている読みでは控えめにする
        cost += 1200
    if NAME and h and lid in (SEI, PERSON) and len(y) >= 5 and japanese_name(y, s):   # Wikipediaに項目がある人名
        cost -= NAME
    old = res.get((y, s))
    if old:
        # 人名・地名として分かっているものはその品詞を優先する
        if old[0] == NOUN and lid != NOUN: res[y, s] = (lid, rid, min(cost, old[2]))
        stat[src, '重複'] += 1; return
    res[y, s] = (lid, rid, cost)
    stat[src, '採用'] += 1

for y, c, s in load('personal-names'):
    if re.fullmatch(r'[々〆一-鿿]{3,6}', s): pos = (SEI, MEI)   # 漢字だけの氏名
    elif 'の' in s or len(s) > 10: pos = (NOUN, NOUN)          # グループ名など
    else: pos = (PERSON, PERSON)
    add('人名', y, c, s, *pos)
for y, c, s in load('place-names'): add('地名', y, c, s, PLACE, PLACE)
for y, c, s in jawiki: add('Wikipedia', y, c, s, NOUN, NOUN)
for y, c, s in load('sudachidict'): add('SudachiDict', y, c, s, NOUN, NOUN)

with open(out, 'w', encoding='utf-8') as f:
    for (y, s), (l, r, c) in sorted(res.items()):
        f.write(f'{y}\t{l}\t{r}\t{c}\t{s}\n')
for k, v in sorted(stat.items()): print(*k, v)
print('合計', len(res))
