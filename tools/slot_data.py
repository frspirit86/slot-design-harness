"""데이터 읽기와 구조 검사. 당첨 판정은 여기에 두지 않는다(계산기와 시뮬레이터가 각자 구현)."""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WILD, SCATTER = "WILD", "SCATTER"
REELS = 5


def use_utf8():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")


def _rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_counts(folder=DATA):
    return {r["symbol"]: [int(r[f"reel{i+1}"]) for i in range(REELS)]
            for r in _rows(Path(folder) / "symbol_counts.csv")}


def load(folder=DATA):
    folder = Path(folder)
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    pays, scatter = {}, {}
    for r in _rows(folder / "paytable.csv"):
        table = {k: int(r[f"pay{k}"]) for k in (3, 4, 5)}
        if r["symbol"] == SCATTER:
            scatter = table
        else:
            pays[r["symbol"]] = table
    strips = [[] for _ in range(REELS)]
    for r in _rows(folder / "reels.csv"):
        for i in range(REELS):
            strips[i].append(r[f"reel{i+1}"])
    lines = [tuple(int(r[f"reel{i+1}"]) for i in range(REELS))
             for r in _rows(folder / "paylines.csv")]
    return {"config": config, "pays": pays, "scatter": scatter,
            "strips": strips, "lines": lines, "counts": load_counts(folder)}


def fingerprint():
    """데이터와 도구의 해시. 보고서가 현재 파일로 만든 것인지 확인하는 데 쓴다."""
    h = hashlib.sha256()
    for path in sorted([*DATA.glob("*.*"), *(ROOT / "tools").glob("*.py")]):
        h.update(path.name.encode())
        h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def structure_errors(d):
    errors = []
    rows, length = d["config"]["rows"], d["config"]["reel_length"]
    known = set(d["pays"]) | {WILD, SCATTER}
    for i, strip in enumerate(d["strips"], 1):
        if len(strip) != length:
            errors.append(f"릴 {i}: 길이 {len(strip)} (기준 {length})")
        unknown = set(strip) - known
        if unknown:
            errors.append(f"릴 {i}: 배당표에 없는 심볼 {sorted(unknown)}")
        if i in (1, 5) and WILD in strip:
            errors.append(f"릴 {i}: WILD는 2, 3, 4번 릴에만 허용")
        for s, counts in d["counts"].items():
            if strip.count(s) != counts[i - 1]:
                errors.append(f"릴 {i}: {s} {strip.count(s)}개 (symbol_counts.csv는 "
                              f"{counts[i-1]}개). build_reels.py 재실행 필요")
        if any([strip[(p + k) % len(strip)] for k in range(rows)].count(SCATTER) > 1
               for p in range(len(strip))):
            errors.append(f"릴 {i}: 한 화면에 SCATTER가 2개 이상 보임")
    if len(set(d["lines"])) != len(d["lines"]):
        errors.append("페이라인: 중복된 라인이 있음")
    if any(not 0 <= row < rows for line in d["lines"] for row in line):
        errors.append("페이라인: 화면 밖의 행 번호가 있음")
    for s, t in {**d["pays"], SCATTER: d["scatter"]}.items():
        if not 0 < t[3] < t[4] < t[5]:
            errors.append(f"배당표: {s}의 배당이 3개 < 4개 < 5개 순서가 아님")
    return errors
