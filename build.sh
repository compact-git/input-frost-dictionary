#!/bin/bash
# 辞書(mozc.data)を組み立てて検査する。使い方: build.sh <作業フォルダ>
#   <作業フォルダ>/out に mozc.data.gz と manifest-1.json ができる。
#   前回公開したものと材料が同じなら、何も作らずに out/unchanged を置いて終わる。FORCE=1 で必ず作る。
# 組み立てる道具はアプリと同じ版(ENGINE)に固定し、辞書の材料だけを最新にする。
# こうすると、mozc本体の形式が変わっても、アプリで読めない辞書はできない。
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1/out"; WORK=$(cd "$1" && pwd); OUT=$WORK/out
BAZEL=${BAZEL:-bazelisk}
ENGINE=$(cat "$HERE/ENGINE")
UT="jawiki sudachidict personal-names place-names"
# 材料にする mozc の辞書データ
DATA="dictionary_oss rules single_kanji symbol emoji emoticon zero_query a11y_description"

fetch() { # <リポジトリ> <フォルダ> [コミット]
  [ -d "$2/.git" ] || git init -q "$2"
  git -C "$2" fetch -q --depth 1 "https://github.com/$1" "${3:-HEAD}"
  git -C "$2" checkout -q -f FETCH_HEAD
}
fetch google/mozc "$WORK/new"
SRC="engine:$ENGINE tool:$(cat "$HERE/build.sh" "$HERE/build_extra_dict.py" "$HERE/check.py" | sha256sum | cut -c1-12)"
for d in $DATA; do SRC+=" $d:$(git -C "$WORK/new" rev-parse "HEAD:src/data/$d" | cut -c1-12)"; done
for u in $UT; do
  fetch "utuhiro78/mozcdic-ut-$u" "$WORK/ut/mozcdic-ut-$u"
  SRC+=" $u:$(git -C "$WORK/ut/mozcdic-ut-$u" rev-parse "HEAD:mozcdic-ut-$u.txt.bz2" | cut -c1-12)"
done
echo "材料: $SRC"
OLD=${OLD_MANIFEST:-/dev/null}
if [ -z "${FORCE:-}" ] && python3 "$HERE/check.py" same "$OLD" "$SRC"; then
  echo "前回から変わっていません"; touch "$OUT/unchanged"; exit 0
fi

fetch google/mozc "$WORK/mozc" "$ENGINE"
git -C "$WORK/mozc" checkout -q -f -- src/data
for d in $DATA; do
  # BUILD.bazel は道具の側なので、固定した版のまま使う
  (cd "$WORK/new/src/data/$d" && find . -type f ! -name BUILD.bazel -exec cp --parents {} "$WORK/mozc/src/data/$d/" \;)
done
OSS=$WORK/mozc/src/data/dictionary_oss
sed -i 's#^\( *\)"dictionary09.txt",#&\n\1"dictionary_extra.txt",#' "$OSS/BUILD.bazel"
grep -q dictionary_extra "$OSS/BUILD.bazel"
python3 "$HERE/build_extra_dict.py" "$WORK/ut" "$OSS" "$OSS/dictionary_extra.txt" 200 1800
# mozcの標準問題は、固定した版の問題で測る
git -C "$WORK/mozc" show "$ENGINE:src/data/dictionary_oss/evaluation.tsv" > "$WORK/evaluation.tsv"

[ -z "${PREPARE:-}" ] || . "$PREPARE"
cd "$WORK/mozc/src"
$BAZEL build ${BAZEL_ARGS:-} --config oss_linux --config release_build \
  //data_manager/oss:mozc_dataset_for_oss //converter:quality_regression_main
install -m 644 bazel-bin/data_manager/oss/mozc.data "$OUT/mozc.data"
python3 "$HERE/check.py" test "$PWD/bazel-bin/converter/quality_regression_main" "$OUT/mozc.data" "$WORK/evaluation.tsv" "$WORK"
python3 "$HERE/check.py" pack "$OUT" "$SRC"
