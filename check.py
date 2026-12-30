#!/usr/bin/env python3
"""辞書の検査と、公開用の情報(manifest-1.json)の作成。"""
import datetime, gzip, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('GITHUB_REPOSITORY', 'compact-git/input-frost-dictionary')
FORMAT = 1                      # アプリと辞書の組み合わせの番号。ENGINE を変えるときに増やす
# 合格の下限(最初の辞書は 固有名詞44/50・日常文16/20・mozc標準問題592/611)
LEAST = {'固有名詞': 41, '日常文': 14, 'mozc標準問題': 580}


def same(old, src):
    try:
        with open(old, encoding='utf-8') as f:
            return json.load(f).get('sources') == src
    except ValueError:          # まだ公開していないとき
        return False


def run(tool, data, questions, work):
    path = os.path.join(work, 'questions.tsv')
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(questions)
    r = subprocess.run([tool, '--data_file=' + data, '--data_type=oss', '--engine_type=mobile', '--test_files=' + path],
                       capture_output=True, text=True)
    # 不正解があるだけでも終了コードは0にならないので、答えの数で確かめる
    rows = [l.split('\t') for l in r.stdout.splitlines() if l.startswith(('OK', 'FAILED'))]
    if len(rows) < len(questions) * 0.8:
        sys.exit(f'検査を実行できません({len(rows)}/{len(questions)})\n' + r.stderr[-2000:])
    return rows


def test(tool, data, evaluation, work):
    size = os.path.getsize(data)
    if not 35_000_000 < size < 70_000_000:
        sys.exit(f'辞書の大きさがおかしい: {size}')
    sets = {}
    for name, file in (('固有名詞', 'proper.tsv'), ('日常文', 'daily.tsv')):
        with open(os.path.join(HERE, 'tests', file), encoding='utf-8') as f:
            pairs = [l.rstrip('\n').split('\t') for l in f]
        sets[name] = [f'OK:\t{a}\t{b}\tConversion Match\t^{b}$\t2.26.0\n' for a, b in pairs]
    std = []
    with open(evaluation, encoding='utf-8') as f:
        for l in f:
            c = l.rstrip('\n').split('\t')
            if l[0] == '#' or len(c) < 4:
                continue
            std.append('\t'.join(['OK:', c[1], c[4] if 'Match' in c[3] else c[2], c[3]]) + '\n')
    sets['mozc標準問題'] = std
    ok = True
    for name, q in sets.items():
        r = run(tool, data, q, work)
        good = sum(x[0] == 'OK:' for x in r)
        print(f'{name}: {good}/{len(r)} (下限 {LEAST[name]})', '合格' if good >= LEAST[name] else '不合格')
        ok &= good >= LEAST[name]
    if not ok:
        sys.exit('変換の質が下がったので、公開しません')


def pack(out, src):
    with open(os.path.join(out, 'mozc.data'), 'rb') as f:
        data = f.read()
    gz = gzip.compress(data, 9, mtime=0)
    with open(os.path.join(out, 'mozc.data.gz'), 'wb') as f:
        f.write(gz)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    version = int(now.strftime('%Y%m%d%H'))
    m = {'format': FORMAT, 'version': version, 'date': now.strftime('%Y-%m-%d'),
         'url': f'https://github.com/{REPO}/releases/download/v{version}/mozc.data.gz',
         'download_size': len(gz), 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'sources': src}
    with open(os.path.join(out, f'manifest-{FORMAT}.json'), 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'version'), 'w') as f:
        f.write(str(version))
    print(json.dumps(m, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'same':
        sys.exit(0 if same(*args) else 1)
    {'test': test, 'pack': pack}[cmd](*args)
