"""data/의 릴과 배당을 넣어 play/index.html을 만든다.
  python play/build.py           빌드
  python play/build.py --status  index.html이 지금 데이터로 만든 것인지 확인
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from calc import calculate  # noqa: E402
from simulate import evaluate, windows  # noqa: E402
from slot_data import DATA, load, structure_errors, use_utf8  # noqa: E402

M = 0xFFFFFFFF
CHECK_SEED, CHECK_SPINS = 20261226, 50_000


def mulberry32(seed):
    """template.html의 난수 생성기와 같은 수열을 만든다."""
    a = seed & M
    while True:
        a = (a + 0x6D2B79F5) & M
        t = ((a ^ (a >> 15)) * (a | 1)) & M
        t = ((t + ((t ^ (t >> 7)) * (t | 61))) & M) ^ t
        yield (t ^ (t >> 14)) & M


def expected(d):
    """웹의 당첨 판정과 비교할 정답. 판정은 검증을 마친 simulate.py의 것을 쓴다."""
    rng, reels, cfg = mulberry32(CHECK_SEED), windows(d), d["config"]

    def screen():
        return [r[(next(rng) * len(r)) >> 32] for r in reels]

    total = triggers = digest = 0
    for _ in range(CHECK_SPINS):
        win, sc = evaluate(d, screen())
        left = cfg["free_spins"] if sc >= 3 else 0
        triggers += sc >= 3
        while left:
            left -= 1
            w, sc = evaluate(d, screen())
            win += w * cfg["free_spin_multiplier"]
            left += cfg["free_spins"] if sc >= 3 else 0
        total += win
        digest = (digest * 31 + win) & M
    return {"total": total, "triggers": triggers, "digest": digest}


def load_with(paytable):
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(DATA, tmp, dirs_exist_ok=True)
        shutil.copy(paytable, Path(tmp) / "paytable.csv")
        return load(tmp)


def source_hash():
    h = hashlib.sha256()
    for p in sorted([*DATA.glob("*.*"), *(HERE / "variants").glob("*.csv"),
                     HERE / "template.html", HERE / "build.py"]):
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def main():
    out, stamp = HERE / "index.html", source_hash()
    if "--status" in sys.argv:
        fresh = out.exists() and stamp in out.read_text(encoding="utf-8")
        print("플레이 빌드:", "최신" if fresh else "오래됨 또는 없음")
        return 0 if fresh else 1
    after, before = load(), load_with(HERE / "variants" / "paytable_before.csv")
    tables = {}
    for key, name, d in (("before", "이전 배당", before), ("after", "새 배당", after)):
        errors = structure_errors(d)
        if errors:
            print(name, *errors, sep="\n")
            return 1
        tables[key] = {"name": name, "pays": d["pays"], "scatter": d["scatter"],
                       "rtp": float(calculate(d)["rtp"]), "check": expected(d)}
    payload = {"hash": stamp, "strips": after["strips"], "lines": after["lines"],
               "rows": after["config"]["rows"], "freeSpins": after["config"]["free_spins"],
               "freeMult": after["config"]["free_spin_multiplier"], "tables": tables,
               "check": {"seed": CHECK_SEED, "spins": CHECK_SPINS}}
    html = (HERE / "template.html").read_text(encoding="utf-8")
    out.write_text(html.replace("/*DATA*/null", json.dumps(payload, ensure_ascii=False)),
                   encoding="utf-8", newline="\n")
    print(f"index.html 작성 ({stamp})")
    return 0


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
