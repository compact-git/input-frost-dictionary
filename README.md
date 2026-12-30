# input-frost-dictionary

Android用の日本語キーボード「Input Frost」の変換辞書です。毎週土曜日に自動で材料の更新を確かめ、変わっていれば組み立て直して [Releases](../../releases/latest) に公開します。アプリはそれを受け取って、辞書を入れ替えます。

- **材料**: [google/mozc](https://github.com/google/mozc) の辞書データと、[Mozc UT Dictionaries](https://github.com/utuhiro78/merge-ut-dictionaries) の jawiki / sudachidict / personal-names / place-names
- **検査**: 固有名詞・日常文・mozc標準問題を実際に変換し、下限を下回ったものは公開しません
- **形式**: 組み立てる道具は `ENGINE` の版に固定しています。アプリの変換エンジンを新しくしたときは、`ENGINE` と `check.py` の `FORMAT` を合わせて変えます

| ファイル | 内容 |
|---|---|
| `build.sh` | 材料を集めて組み立てる |
| `build_extra_dict.py` | 追加辞書(固有名詞)の選別と優先度の調整 |
| `check.py` | 変換の検査と、公開用の情報の作成 |
| `status.txt` | 最後に動いた結果 |

今すぐ作り直すときは、Actions の「辞書の更新」→「Run workflow」を押します。

これはMozcやGoogleの公式の辞書ではありません。材料のライセンスは [LICENSES.txt](LICENSES.txt) にあります。追加辞書の部分は CC BY-SA 4.0 です。スクリプトは BSD-3-Clause です。

© compact
