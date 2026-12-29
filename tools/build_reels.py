"""symbol_counts.csv의 개수대로 릴 순서를 만들어 reels.csv에 쓴다. 같은 입력이면 항상 같은 결과."""
import csv
import random

from slot_data import DATA, REELS, load_counts, use_utf8


def spread(counts, seed):
    """같은 심볼이 한 화면(3칸)에 겹치지 않는 배열을 찾는다."""
    rng = random.Random(seed)
    base = [s for s, n in counts.items() for _ in range(n)]
    for _ in range(20000):
        left, strip = base[:], []
        while left:
            ok = [s for s in left if s not in strip[-2:]]
            if not ok:
                break
            pick = rng.choice(ok)
            strip.append(pick)
            left.remove(pick)
        if not left and all(strip[i] not in (strip[(i + 1) % len(strip)], strip[(i + 2) % len(strip)])
                            for i in range(len(strip))):
            return strip
    raise SystemExit("조건에 맞는 릴 배열을 찾지 못함. 심볼 개수를 확인할 것")


if __name__ == "__main__":
    use_utf8()
    counts = load_counts()
    strips = [spread({s: c[i] for s, c in counts.items()}, seed=100 + i) for i in range(REELS)]
    if len({len(s) for s in strips}) != 1:
        raise SystemExit(f"릴마다 심볼 합계가 다름: {[len(s) for s in strips]}")
    with open(DATA / "reels.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stop"] + [f"reel{i+1}" for i in range(REELS)])
        w.writerows([n, *row] for n, row in enumerate(zip(*strips)))
    print(f"reels.csv 작성: {len(strips[0])}칸 x {REELS}릴")
