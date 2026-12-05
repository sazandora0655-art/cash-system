#!/bin/sh
# CASH SYSTEM を GitHub Pages へ公開する（Mac版。Windowsは deploy.ps1）
#   使い方: sh deploy.sh
#   公開URL: https://sazandora0655-art.github.io/cash-system/
#            https://sazandora0655-art.github.io/cash-system/history/
#
# ★このフォルダが正・~/github/cash-system は鏡。
#   Windows側は改行コードが CRLF なので、コピーするときに LF へ直している
#   （直さないと中身が同じでも全行が差分になり、Windowsとの往復で毎回ぶつかる）。
set -e

SRC="$(cd "$(dirname "$0")" && pwd)"
DST="$HOME/github/cash-system"

if [ ! -d "$DST" ]; then
  mkdir -p "$HOME/github"
  git clone git@github.com:sazandora0655-art/cash-system.git "$DST"
fi
# 鏡を GitHub の最新にそろえる（Mac と Windows の両方から公開するので、古いままだと push がはねられる。2026-10-03）
git -C "$DST" pull --ff-only -q || echo "（鏡を最新にできませんでした。そのまま続けます）"

# データを作り直す（台本＝trades.json を直したときに効く）
( cd "$SRC" && python3 build_data.py )
( cd "$SRC/history" && python3 build_history.py )

# 中身が同じならコピーしない（無駄なコミットを作らないため）
copy() {
  src="$1"; dst="$2"
  mkdir -p "$(dirname "$dst")"
  tmp="$(mktemp)"
  tr -d '\r' < "$src" > "$tmp"
  if [ -f "$dst" ] && cmp -s "$tmp" "$dst"; then
    rm -f "$tmp"
  else
    mv "$tmp" "$dst"
    echo "  更新 ${dst#$DST/}"
  fi
}

echo "コピー:"
for f in index.html data.js README.md build_data.py build_winter_plans.py 残高スケジュール.md 残高スケジュール_メイン口座.md 収益計画_2026年12月以降_案.md 日別収益計画_2026年12月から2027年2月.csv; do
  [ -f "$SRC/$f" ] && copy "$SRC/$f" "$DST/$f"
done
for f in "$SRC/"*-plan.json; do
  [ -f "$f" ] && copy "$f" "$DST/$(basename "$f")"
done
for f in index.html history.js build_history.py samples.js build_samples.py README.md; do
  copy "$SRC/history/$f" "$DST/history/$f"
done
# 3つ目の口座＝ApexGrid（バックテスト）。apexgrid.js は build_apexgrid.py で作ってあるものをそのまま上げる
# （元データは システム関連/20_ApexGrid… にあり、ここでは作り直さない。更新のしかたは history/README.md）
# 2つの自動ツール（バックテスト6口座）＝ jiseki.js も同じ（build_jiseki.py で作ってあるものを上げる。元データは システム関連/10_不労所得サロン/実績表_2つの自動ツール_2026-12）
for f in apexgrid.js build_apexgrid.py apexgrid_extra.py jiseki.js build_jiseki.py; do
  if [ -f "$SRC/history/$f" ]; then copy "$SRC/history/$f" "$DST/history/$f"; fi
done

cd "$DST"
if [ -z "$(git status --porcelain)" ]; then
  echo "変わったところはありません。"
  exit 0
fi
git add -A
git -c user.name="sazandora0655-art" -c user.email="sazandora0655@gmail.com" \
    commit -q -m "update $(date '+%Y-%m-%d %H:%M')"
git push -q
echo "pushed. 数十秒後に https://sazandora0655-art.github.io/cash-system/ に反映"
