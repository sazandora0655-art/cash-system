# -*- coding: utf-8 -*-
"""取引履歴サイトに「2つの自動ツール」の6口座を足すデータ jiseki.js を書き出す。

・ビットコイン自動ツール（BTCUSD）とゴトー日自動ツール（USDJPY）を、元手10万円で動かした場合のバックテスト
  （過去の値動きでの計算）。リスクレベル 高・中・低 は1回の取引の大きさのちがいで、入る日と手じまう日は同じ。
  期間: ビットコイン 2025-11-01〜2026-09-30（49回）／ゴトー日 2024-12-01〜2026-09-30（80回）。
・元データ: システム関連/10_不労所得サロン/実績表_2つの自動ツール_2026-12/ページ/levels_data.json（実績表と同じ数字）。
  1件の損益は「決済後の残高の差」にする（ゴトー日は銭まである値を円に丸めてあるので、元データの損益と1円ずれることがある。
  残高はそのまま＝合計は元データと同じ）。
・history.js とは別のファイル。index.html が apexgrid.js のあとに読み、window.EVE_HISTORY.accounts に6口座足す。
  企画・メイン・ApexGrid・追加口座の数字にはさわらない。
・この6口座だけが持つ項目（index.html がこれを見て切りかえる。ほかの口座には無いので、ほかの見た目は変わらない）:
    tool / lv  … 残高の上の「ツール」と「リスクレベル 高・中・低」のボタン
    noLots     … 取引の一覧に大きさの列を出さない
    hideDd     … 落ち込みのグラフ・最大の落ち込み・1回に賭けている額・リカバリーファクターを出さない
    days7      … 曜日のグラフに日曜も（ビットコインは土日も取引がある）
    calShort   … カレンダーのマスは万円でまとめる（メイン・ApexGrid と同じ出し方）
    asofFixed  … 「今日として扱う日付」をデータの終わりの日に固定する
・出してはいけない物（大きさの数字・言わない言葉）が入ったら止まる。

  python build_jiseki.py
"""
import io
import json
import sys
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = Path(__file__).resolve().parent
OUT = HERE / "jiseki.js"
SRC = (HERE.parents[4] / "システム関連" / "10_不労所得サロン" / "実績表_2つの自動ツール_2026-12"
       / "ページ" / "levels_data.json")
BASE = datetime(2024, 9, 2, 0, 0)        # history.js の base（時刻はここからの分）
START = 100000
LAST_DAY = "2026-09-30"
TOOLS = [
    ("btc", "ビットコイン自動ツール", "BTCUSD", "2025年11月1日〜2026年9月30日", dict(hours24=True, days7=True)),
    ("goto", "ゴトー日自動ツール", "USDJPY", "2024年12月1日〜2026年9月30日", dict()),
]
LVS = [("hi", "高"), ("mid", "中"), ("lo", "低")]
NG = ["ロット", "必ず", "確実", "稼げる", "無料", "最後", "二度と", "候補", "いちばん減った", "へこみ", "節目"]

HEAD = """// 自動生成: python build_jiseki.py （手で編集しない）
// ビットコイン自動ツール・ゴトー日自動ツールのバックテスト（過去の値動きでの計算）。元手10万円。
// リスクレベル 高・中・低 の6口座（id: btc-hi・btc-mid・btc-lo・goto-hi・goto-mid・goto-lo）。レベルは1回の取引の大きさのちがいで、入る日と手じまう日は同じ。
// ビットコイン 2025-11-01〜2026-09-30（%d回）・ゴトー日 2024-12-01〜2026-09-30（%d回）。
// rows: [約定, 決済, 銘柄, 売買(0=買い), 0, 損益, 決済後の残高]  時刻は history.js と同じ 2024-09-02 00:00 からの分（日本時間）
"""

BODY = r"""(function(){
  var H = window.EVE_HISTORY; if(!H || !H.accounts) return;
  var D = @@DATA@@;
  function bd(s){ var m = /(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(s || ''); return m ? new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) : new Date(2024, 8, 2); }
  var sh = Math.round((bd(D.base) - bd(H.base)) / 60000);
  D.accounts.forEach(function(a){
    if(H.accounts.some(function(b){ return b.id === a.id; })) return;
    if(sh) a.rows = a.rows.map(function(r){ return [r[0] + sh, r[1] + sh].concat(r.slice(2)); });
    H.accounts.push(a);
  });
})();
"""


def minutes(s):
    t = datetime.strptime(s, "%Y-%m-%d %H:%M")
    return int(round((t - BASE).total_seconds() / 60))


def accounts():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    out = []
    for tool, name, sym, span, flags in TOOLS:
        for lv, lvname in LVS:
            L = d[tool]["lv"][lvname]
            rows, prev = [], START
            for t0, t1, pl, b in L["trades"]:
                p = int(b) - prev
                if abs(p - pl) > 2:
                    raise SystemExit("損益と残高が合わない: %s %s %s（%d円ずれ）" % (tool, lvname, t1, p - pl))
                prev = int(b)
                rows.append([minutes(t0), minutes(t1), 0, 0, 0, p, int(b)])
            if rows[-1][6] != L["last"]:
                raise SystemExit("終わりの残高が合わない: %s %s" % (tool, lvname))
            a = dict(
                id="%s-%s" % (tool, lv), tool=tool, lv=lv,
                label="%s（リスクレベル%s）" % (name, lvname),
                kind="backtest", badge="バックテスト", deposit=START,
                caption="%s（リスクレベル%s）のバックテストです。元手10万円・%s。" % (name, lvname, span),
                chLabels=[sym], chWord="銘柄", lotDp=2,
                noLots=True, hideDd=True, calShort=True, asofFixed=LAST_DAY,
                rows=rows,
            )
            a.update(flags)
            out.append(a)
    return out


def main():
    acc = accounts()
    if any(r[4] for a in acc for r in a["rows"]):
        raise SystemExit("大きさの数字が入っている")
    for k in ("lot", "run", "low", "low_at", "dd", "dd_pct", "milestones"):
        if any(k in a for a in acc):
            raise SystemExit("出さない項目が入っている: %s" % k)
    lines = ",\n    ".join(json.dumps(a, ensure_ascii=False, separators=(",", ":")) for a in acc)
    data = '{"base":"%s","accounts":[\n    %s\n  ]}' % (BASE.strftime("%Y-%m-%dT%H:%M"), lines)
    n_btc = len(acc[0]["rows"])
    n_goto = len(acc[3]["rows"])
    s = HEAD % (n_btc, n_goto) + BODY.replace("@@DATA@@", data)
    for w in NG:
        if w in s:
            raise SystemExit("言わない字が入っている: %s" % w)
    OUT.write_text(s, encoding="utf-8", newline="\n")
    print("jiseki.js: %d 文字・口座 %d" % (len(s), len(acc)))
    for a in acc:
        print("  %-9s %d回  10万円 → %s円" % (a["id"], len(a["rows"]), format(a["rows"][-1][6], ",")))


if __name__ == "__main__":
    main()
