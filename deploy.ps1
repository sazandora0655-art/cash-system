# CASH SYSTEM を GitHub Pages へ公開する（このフォルダが正・github/cash-system は鏡）
#   使い方: PowerShell で  .\deploy.ps1
#   公開URL: https://sazandora0655-art.github.io/cash-system/
$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$dst = Join-Path $env:USERPROFILE "github\cash-system"
if (-not (Test-Path $dst)) { git clone https://github.com/sazandora0655-art/cash-system.git $dst }
# 鏡を GitHub の最新にそろえる（Mac と Windows の両方から公開するので、古いままだと push がはねられる。2026-10-03）
git -C $dst pull --ff-only -q
Push-Location $src
python build_data.py
Pop-Location
foreach ($f in @("index.html", "data.js", "README.md", "build_data.py", "build_winter_plans.py", "残高スケジュール.md", "残高スケジュール_メイン口座.md", "収益計画_2026年12月以降_案.md", "日別収益計画_2026年12月から2027年2月.csv")) {
  Copy-Item -Force (Join-Path $src $f) (Join-Path $dst $f)
}
Get-ChildItem -LiteralPath $src -Filter '*-plan.json' -File | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $dst -Force }
# 取引履歴サイト（/history/）
Push-Location (Join-Path $src "history")
python build_history.py
Pop-Location
New-Item -ItemType Directory -Force -Path (Join-Path $dst "history") | Out-Null
foreach ($f in @("index.html", "history.js", "build_history.py", "samples.js", "build_samples.py", "README.md")) {
  Copy-Item -Force (Join-Path $src "history\$f") (Join-Path $dst "history\$f")
}
# 3つ目の口座＝ApexGrid（バックテスト）。apexgrid.js は build_apexgrid.py で作ってあるものをそのまま上げる
# （元データは システム関連/20_ApexGrid… にあり、ここでは作り直さない。更新のしかたは history/README.md）
# 2つの自動ツール（バックテスト6口座）＝ jiseki.js も同じ（build_jiseki.py で作ってあるものを上げる。元データは システム関連/10_不労所得サロン/実績表_2つの自動ツール_2026-12）
foreach ($f in @("apexgrid.js", "build_apexgrid.py", "apexgrid_extra.py", "jiseki.js", "build_jiseki.py")) {
  if (Test-Path (Join-Path $src "history\$f")) { Copy-Item -Force (Join-Path $src "history\$f") (Join-Path $dst "history\$f") }
}
Push-Location $dst
git add -A
$msg = "update " + (Get-Date -Format "yyyy-MM-dd HH:mm")
git -c user.name="sazandora0655-art" -c user.email="sazandora0655@gmail.com" commit -m $msg
git push
Pop-Location
Write-Host "pushed. 数十秒後に https://sazandora0655-art.github.io/cash-system/ に反映"
