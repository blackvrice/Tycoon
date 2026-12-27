"""GAME_DESIGN.md의 경제 수치가 28일 캠페인으로 성립하는지 확인하는 간이 시뮬레이터.

실행: python docs/balance_sim.py          시나리오 요약
      python docs/balance_sim.py --days   보통 플레이의 일자별 진행표

탐욕 전략으로 심고 투자하는 봇이다. 사람의 실력 차이나 재미를 증명하지 않으며,
수치가 막히거나 너무 헐거운지만 본다. 목재 비용, 작업장은 모델에 없다.
실제 게임 규칙과 데이터로 같은 조건을 돌리는 것은 CampaignBotEditModeTests다.
"""
import random
import statistics
import sys

# 성장일, 재수확 간격(0=한 번 수확), 씨앗값, 판매가, 해금 등급, 정가로 팔리는 하루 수요
CROPS = {
    "wheat": (2, 0, 4, 11, 1, 30), "carrot": (3, 0, 7, 21, 1, 20), "tomato": (4, 2, 16, 15, 1, 18),
    "potato": (4, 0, 12, 38, 2, 18), "corn": (5, 2, 30, 25, 2, 16), "sunflower": (5, 0, 20, 62, 2, 12),
    "eggplant": (5, 2, 40, 42, 3, 16), "pumpkin": (6, 0, 40, 130, 3, 12),
    "melon": (7, 0, 60, 205, 4, 10), "pineapple": (7, 3, 110, 115, 4, 10),
}
RANK_REVENUE = [0, 400, 1500, 4000, 8500]           # 등급별 누적 매출
PLOTS = [(0, 1), (250, 2), (800, 3), (2000, 4)]     # 구획 가격, 해금 등급
PLOT_TILES = 48
TOOLS = [(0, 1, 1.0), (200, 2, 2.5), (700, 3, 6.0)]  # 가격, 등급, 동작 한 번에 처리하는 실효 칸 수
SPRINKLER = (90, 3, 8)                              # 가격, 등급, 급수 칸 수
COOP = (200, 2, 6, 35, 14, 4)                       # 건물값, 등급, 수용, 동물값, 하루 생산액, 사료비
BARN = (700, 3, 4, 150, 50, 12)
LOAN = 5000
INSTALLMENTS = {7: 200, 14: 700, 21: 1500, 28: None}  # None = 잔액 전부
LATE_FEE = 0.10
DAY_SECONDS = 240
OVERHEAD = 55                                       # 이동, 상점, 정산에 쓰는 하루 고정 시간
# 도구 동작 0.45초와 이동 5칸/초(PlayerController)에서 계산한 칸당 시간
T_TOOL, T_PLANT, T_HARVEST = 0.65, 0.35, 0.35


def play(speed, invest, seed, orders=True, livestock=True, lost_days=0, max_day=45, log=None):
    """speed: 하루 시간 활용률, invest: 여윳돈 중 하루에 쓰는 비율."""
    rng = random.Random(seed)
    gold, revenue, plots, tool, sprinklers = 100, 0, 1, 0, 0
    loan, missed, paid_on = LOAN, 0, None
    field = [["wheat", 2] for _ in range(12)] + [["tomato", 4] for _ in range(8)]
    tilled, stock, chickens, cows, has_coop, has_barn = 20, {}, 0, 0, False, False
    busy = []

    def rank():
        return sum(revenue >= r for r in RANK_REVENUE)

    for day in range(1, max_day + 1):
        if day <= lost_days:                        # 초반에 헤맨 날: 물을 못 줘 성장도 없다
            continue
        time, demand, income = DAY_SECONDS * speed - OVERHEAD, 1 + 0.25 * (rank() - 1), 0

        for crop in [f for f in field if f[1] <= 0]:
            if time < T_HARVEST:
                break
            time -= T_HARVEST
            stock[crop[0]] = stock.get(crop[0], 0) + 1
            if CROPS[crop[0]][1]:
                crop[1] = CROPS[crop[0]][1]
            else:
                field.remove(crop)

        if orders and day > 2:
            for _ in range(2):
                name = rng.choice([c for c, d in CROPS.items() if d[4] <= rank()])
                amount = max(3, int(CROPS[name][5] * 0.3))
                if stock.get(name, 0) >= amount and rng.random() < invest:
                    stock[name] -= amount
                    income += int(amount * CROPS[name][3] * 1.4)
                    time -= 6
        for name in stock:
            full = int(CROPS[name][5] * demand)
            sold = min(stock[name], full)
            stock[name] -= sold
            income += sold * CROPS[name][3]
            if stock[name] > full:                  # 하루치 넘게 쌓인 재고만 60%에 처분
                income += int((stock[name] - full) * CROPS[name][3] * 0.6)
                stock[name] = full
        income += chickens * (COOP[4] - COOP[5]) + cows * (BARN[4] - BARN[5])
        time -= 8 * ((chickens > 0) + (cows > 0))
        gold, revenue = gold + income, revenue + income
        r, demand = rank(), 1 + 0.25 * (rank() - 1)

        if loan and day in INSTALLMENTS:
            due = loan if INSTALLMENTS[day] is None else min(INSTALLMENTS[day], loan)
            if gold >= due:
                gold, loan = gold - due, loan - due
            else:
                missed, loan = missed + 1, int(loan * (1 + LATE_FEE))
        if loan and gold >= loan + 50 * r:
            gold, loan = gold - loan, 0
        if loan and day > 28 and gold > 150 * r:
            part = min(loan, gold - 150 * r)
            gold, loan = gold - part, loan - part
        if not loan and paid_on is None:
            paid_on = day

        upcoming = min((d for d in INSTALLMENTS if d > day), default=None)
        hold = 0
        if loan and upcoming and upcoming - day <= 2:
            hold = loan if INSTALLMENTS[upcoming] is None else INSTALLMENTS[upcoming]
        budget = max(0, gold - hold) * invest

        def buy(price, allowed, keep):
            nonlocal gold, budget
            if not allowed or budget < price + keep:
                return False
            gold, budget = gold - price, budget - price
            return True

        irrigated = min(sprinklers * SPRINKLER[2], plots * PLOT_TILES)
        if tool < 2 and buy(TOOLS[tool + 1][0], r >= TOOLS[tool + 1][1] and len(field) > 25, 40 * r):
            tool += 1
        if plots < 4 and buy(PLOTS[plots][0], r >= PLOTS[plots][1] and len(field) > plots * PLOT_TILES * 0.7, 50 * r):
            plots += 1
        if livestock:
            has_coop = has_coop or buy(COOP[0], r >= COOP[1], 80 * r)
            while has_coop and chickens < COOP[2] and buy(COOP[3], True, 60 * r):
                chickens += 1
            has_barn = has_barn or buy(BARN[0], r >= BARN[1], 100 * r)
            while has_barn and cows < BARN[2] and buy(BARN[3], True, 80 * r):
                cows += 1
        while r >= SPRINKLER[1] and sprinklers * SPRINKLER[2] < plots * PLOT_TILES and buy(SPRINKLER[0], True, 120 * r):
            sprinklers += 1

        reach, horizon = TOOLS[tool][2], max(28, day + 8) - day
        time -= max(0, len(field) - irrigated) * T_TOOL / reach

        def value(name):                            # 칸·일당 순이익
            grow, regrow, cost, price, _, _ = CROPS[name]
            if grow > horizon:
                return -1
            if regrow:
                picks = 1 + min(6, (horizon - grow) // regrow)
                return (picks * price - cost) / (grow + (picks - 1) * regrow)
            return (price - cost) / grow

        for name in sorted((c for c, d in CROPS.items() if d[4] <= r), key=value, reverse=True):
            grow, regrow, cost, _, _, base = CROPS[name]
            limit, planted = int(base * demand * (regrow or grow)), sum(f[0] == name for f in field)
            water = 0 if len(field) < irrigated else T_TOOL / reach
            while (value(name) > 0 and len(field) < plots * PLOT_TILES and planted < limit and budget >= cost
                   and time > T_PLANT + water + T_TOOL / reach):
                gold, budget, planted = gold - cost, budget - cost, planted + 1
                if len(field) >= tilled:
                    time, tilled = time - T_TOOL / reach, tilled + 1
                time -= T_PLANT + water
                field.append([name, grow])
        for crop in field:
            crop[1] -= 1
        used = DAY_SECONDS * speed - max(0, time)
        busy.append(used)
        if log is not None:
            log.append((day, r, income, gold, loan, len(field), plots, tool + 1, sprinklers, chickens, cows, round(used)))
    return paid_on or 99, missed, busy[:28]


if __name__ == "__main__":
    if "--days" in sys.argv:
        rows = []
        play(0.8, 0.75, 1, log=rows)
        print("day rank income gold loan tiles plots tool sprinkler chicken cow seconds")
        for row in rows[:30]:
            print(*row)
        sys.exit()
    scenarios = {
        "공격적 (시간 100%, 투자 100%)": dict(speed=1.0, invest=1.0),
        "보통 (80%, 75%)": dict(speed=0.8, invest=0.75),
        "느긋 (65%, 50%)": dict(speed=0.65, invest=0.5),
        "보통, 주문 안 함": dict(speed=0.8, invest=0.75, orders=False),
        "보통, 축산 안 함": dict(speed=0.8, invest=0.75, livestock=False),
        "보통, 첫 3일 허비": dict(speed=0.8, invest=0.75, lost_days=3),
    }
    for label, kwargs in scenarios.items():
        runs = [play(seed=s, **kwargs) for s in range(100)]
        days = sorted(r[0] for r in runs)
        print(f"{label}: 완납일 p10/p50/p90 = {days[10]}/{days[50]}/{days[90]}, "
              f"28일 내 완납 {sum(d <= 28 for d in days)}%, 평균 연체 {statistics.mean(r[1] for r in runs):.2f}회, "
              f"하루 실사용 {statistics.mean(statistics.mean(r[2]) for r in runs):.0f}초")
