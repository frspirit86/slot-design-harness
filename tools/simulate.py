"""실제 릴을 돌려 화면을 판정하는 시뮬레이터. calc.py의 확률식을 가져다 쓰지 말 것."""
import math
import os
import random
from concurrent.futures import ProcessPoolExecutor

from slot_data import SCATTER, WILD, load


def windows(d):
    rows = d["config"]["rows"]
    return [[tuple(strip[(p + k) % len(strip)] for k in range(rows)) for p in range(len(strip))]
            for strip in d["strips"]]


def evaluate(d, screen):
    """화면 하나의 당첨금(라인 베팅 단위)과 SCATTER 개수."""
    win = 0
    for line in d["lines"]:
        first = screen[0][line[0]]
        if first == SCATTER:
            continue
        n = 1
        while n < 5 and screen[n][line[n]] in (first, WILD):
            n += 1
        if n >= 3:
            win += d["pays"][first][n]
    scatters = sum(col.count(SCATTER) for col in screen)
    if scatters >= 3:
        win += d["scatter"][scatters] * len(d["lines"])
    return win, scatters


def run_chunk(args):
    d, spins, seed = args
    rng, reels = random.Random(seed), windows(d)
    bet, cfg = len(d["lines"]), d["config"]
    out = dict(spins=spins, base=0, total=0, square=0, hits=0, even=0, profit=0, triggers=0, best=0, dry=0,
               sessions=0, busts=0)
    dry, wallet, played = 0, 100 * bet, 0
    for _ in range(spins):
        win, scatters = evaluate(d, [rng.choice(r) for r in reels])
        out["base"] += win
        total, left = win, 0
        if scatters >= 3:
            out["triggers"] += 1
            left = cfg["free_spins"]
        while left:
            left -= 1
            w, sc = evaluate(d, [rng.choice(r) for r in reels])
            total += w * cfg["free_spin_multiplier"]
            if sc >= 3:
                left += cfg["free_spins"]
        out["total"] += total
        out["square"] += total * total
        out["best"] = max(out["best"], total)
        out["hits"] += total > 0
        out["even"] += total >= bet
        out["profit"] += total > bet
        dry = 0 if total else dry + 1
        out["dry"] = max(out["dry"], dry)
        # 체감 지표: 베팅의 100배를 들고 300스핀을 버티는가
        wallet += total - bet
        played += 1
        if wallet < bet or played == 300:
            out["sessions"] += 1
            out["busts"] += wallet < bet
            wallet, played = 100 * bet, 0
    return out


def simulate(d, spins=4_000_000, seed=20261225, workers=None):
    chunks = 16  # 코어 수와 무관하게 같은 결과가 나오도록 고정
    jobs = [(d, spins // chunks, seed + i) for i in range(chunks)]
    with ProcessPoolExecutor(workers or min(chunks, os.cpu_count() or 1)) as pool:
        res = list(pool.map(run_chunk, jobs))
    tot = {k: (max if k in ("best", "dry") else sum)(r[k] for r in res) for k in res[0]}
    n, bet = tot["spins"], len(d["lines"])
    mean = tot["total"] / n
    sd = math.sqrt(tot["square"] / n - mean * mean) / bet
    trig = tot["triggers"] / n
    return {"spins": n, "seed": seed, "rtp": mean / bet, "base": tot["base"] / n / bet,
            "sd": sd, "se": sd / math.sqrt(n), "trigger": trig,
            "trigger_se": math.sqrt(trig * (1 - trig) / n), "hit_rate": tot["hits"] / n, "even_rate": tot["even"] / n,
            "profit_rate": tot["profit"] / n,
            "best": tot["best"] / bet, "longest_dry": tot["dry"],
            "bust_rate": tot["busts"] / tot["sessions"]}


if __name__ == "__main__":
    for k, v in simulate(load()).items():
        print(f"{k:12} {v}")
