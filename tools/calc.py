"""확률식으로 환수율을 정확히 계산한다. simulate.py의 당첨 판정을 가져다 쓰지 말 것."""
from fractions import Fraction as F

from slot_data import REELS, SCATTER, WILD, load, use_utf8


def calculate(d):
    cfg, strips = d["config"], d["strips"]
    # 라인의 각 칸에는 릴의 모든 위치가 같은 확률로 온다. 따라서 라인 모양은 기댓값에 영향이 없다.
    parts = {}
    for s, table in d["pays"].items():
        match = [F(sum(x in (s, WILD) for x in strip), len(strip)) for strip in strips]
        match[0] = F(strips[0].count(s), len(strips[0]))
        total, run = F(0), match[0] * match[1]
        for k in (3, 4, 5):
            run *= match[k - 1]
            stop = 1 - match[k] if k < REELS else 1
            total += run * stop * table[k]
        parts[s] = total
    # SCATTER: 릴마다 보일 확률은 (개수 x 행 수) / 릴 길이
    dist = [F(1)] + [F(0)] * REELS
    for strip in strips:
        p = F(strip.count(SCATTER) * cfg["rows"], len(strip))
        dist = [dist[n] * (1 - p) + (dist[n - 1] * p if n else 0) for n in range(REELS + 1)]
    trigger = sum(dist[3:])
    parts[SCATTER] = sum(dist[k] * d["scatter"][k] for k in (3, 4, 5))
    base = sum(parts.values())
    n, mult = cfg["free_spins"], cfg["free_spin_multiplier"]
    if n * trigger >= 1:
        raise ValueError("프리스핀이 끝나지 않는 구성")
    spins = n * trigger / (1 - n * trigger)  # 재발동을 포함한 유료 스핀당 평균 프리스핀 수
    free = spins * mult * base
    return {"base": base, "free": free, "rtp": base + free, "trigger": trigger, "parts": parts}


if __name__ == "__main__":
    use_utf8()
    r = calculate(load())
    for s, v in r["parts"].items():
        print(f"  {s:8} {float(v):8.4%}")
    print(f"기본 {float(r['base']):.4%} + 프리스핀 {float(r['free']):.4%} = RTP {float(r['rtp']):.4%}")
    print(f"프리스핀 발동: {float(1 / r['trigger']):.1f}스핀에 1회")
