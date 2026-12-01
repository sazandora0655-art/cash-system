"""2026年12月〜2027年2月の創作設定を生成。既存月の設定は変更しない。"""
import calendar
import csv
import json
import random
from datetime import date
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGETS = [('2026-12', 'december-plan.json', 5113827),
           ('2027-01', 'january-plan.json', 8247593),
           ('2027-02', 'february-plan.json', 12386419)]
CLOSED = {'2026-12-24', '2026-12-25', '2026-12-31', '2027-01-01'}


def allocate(total, weights):
    """整数配分。合計を1円単位で保存し、端数は分散する。"""
    denom = sum(weights)
    values = [total * w // denom for w in weights]
    order = sorted(range(len(weights)), key=lambda i: total * weights[i] % denom, reverse=True)
    for i in order[:total - sum(values)]:
        values[i] += 1
    assert sum(values) == total
    return values


def make_trades(day, net, opening):
    rnd = random.Random(int(day.replace('-', '')))
    cap = opening * 6 // 1000
    for _ in range(10000):
        n = rnd.randint(9, 13)
        wins = rnd.randint(6, n-2) if net > 0 else rnd.randint(2, 4)
        losses = [-rnd.randint(cap * 28 // 100, cap) for _ in range(n-wins)]
        gross = net - sum(losses)
        if gross < wins * 700:
            continue
        profits = allocate(gross, [rnd.randint(15, 100) for _ in range(wins)])
        if min(profits) < 700 or max(profits) > cap * 2.6:
            continue
        break
    else:
        raise ValueError((day, net, opening))
    pnls = profits + losses
    rnd.shuffle(pnls)
    panes = rnd.choice([1, 2, 2, 3])
    # 9:00〜22:50に分散。同じ板の保有時間は重ならない。
    starts = [540 + (k * 790 // (n-1)) + rnd.randint(0, 8) for k in range(n)]
    bal = opening
    trades = []
    for k, (pnl, start) in enumerate(zip(pnls, starts)):
        end = start + rnd.randint(6, 30)
        bal += pnl
        trades.append(dict(entry=f'{start//60:02}:{start%60:02}', exit=f'{end//60:02}:{end%60:02}',
                           side=rnd.choice(['BUY', 'SELL']), pane=k % panes + 1,
                           pnl=pnl, balAfter=bal))
    return dict(date=day, net=net, wins=wins, losses=n-wins, panes=panes,
                cap=cap, balOpen=opening, balClose=bal, existing=False, trades=trades)


def main():
    november = json.loads((HERE / 'november-plan.json').read_text(encoding='utf-8'))
    opening, main_open = november['closingBalance'], november['mainClosingBalance']
    calendar_rows = []
    for month, filename, target in TARGETS:
        y, m = map(int, month.split('-'))
        dates = [date(y, m, d).isoformat() for d in range(1, calendar.monthrange(y, m)[1]+1)
                 if date(y, m, d).weekday() < 5 and date(y, m, d).isoformat() not in CLOSED]
        rnd = random.Random(y * 100 + m)
        # 約3分の1をマイナス日とし、連敗・回復を混ぜる。
        negative = set(rnd.sample(range(len(dates)), len(dates)//3))
        losses = {i: -rnd.randint(opening * 9 // 1000, opening * 24 // 1000) for i in negative}
        positive = [i for i in range(len(dates)) if i not in negative]
        profits = allocate(target-opening-sum(losses.values()), [rnd.randint(40, 130) for _ in positive])
        nets = dict(losses)
        nets.update(zip(positive, profits))
        bal = opening
        days = []
        for i, day in enumerate(dates):
            d = make_trades(day, nets[i], bal)
            days.append(d)
            bal = d['balClose']
        assert bal == target
        main_close = main_open + round(Fraction(main_open*(target-opening), opening)*Fraction(1, 2))
        plan = dict(month=month, status='confirmed', kind='simulation',
                    openingBalance=opening, closingBalance=target, mainReturnFraction=0.5,
                    closedDates=sorted(d for d in CLOSED if d.startswith(month)), days=days,
                    mainOpeningBalance=main_open, mainClosingBalance=main_close)
        (HERE / filename).write_text(json.dumps(plan, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        by_date = {d['date']: d for d in days}
        plan_bal, main_bal = opening, main_open
        for daynum in range(1, calendar.monthrange(y, m)[1]+1):
            day = date(y, m, daynum)
            d = by_date.get(day.isoformat())
            net = d['net'] if d else 0
            plan_bal += net
            next_main = main_open + round(Fraction(main_open*(plan_bal-opening), opening)*Fraction(1, 2))
            calendar_rows.append([day.isoformat(), '月火水木金土日'[day.weekday()],
                                  '取引あり' if d else '休場', net, plan_bal, next_main-main_bal, next_main,
                                  len(d['trades']) if d else 0, d['wins'] if d else 0, d['losses'] if d else 0])
            main_bal = next_main
        print(month, len(days), sum(len(d['trades']) for d in days), target, main_close)
        opening, main_open = target, main_close
    with (HERE / '日別収益計画_2026年12月から2027年2月.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['日付', '曜日', '状態', '企画損益', '企画終了残高', 'メイン損益', 'メイン終了残高', '取引回数', '勝ち', '負け'])
        writer.writerows(calendar_rows)


if __name__ == '__main__':
    main()
