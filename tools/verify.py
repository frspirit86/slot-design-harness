"""검증의 단일 입구.
  python tools/verify.py --quick   구조 + 확률식 (즉시)
  python tools/verify.py           위 항목 + 시뮬레이션, 통과 여부와 함께 results/ 갱신
  python tools/verify.py --status  현재 보고서가 지금의 데이터로 만든 것인지 확인
"""
import json
import sys

from calc import calculate
from simulate import simulate
from slot_data import ROOT, fingerprint, load, structure_errors, use_utf8

RESULTS = ROOT / "results"


def target_checks(d, r):
    t = d["config"]["targets"]
    rtp, gap = float(r["rtp"]), float(1 / r["trigger"])
    return [("이론 RTP가 목표 범위", t["rtp"][0] <= rtp <= t["rtp"][1],
             f"{rtp:.3%} (목표 {t['rtp'][0]:.1%}~{t['rtp'][1]:.1%})"),
            ("프리스핀 발동 간격", t["free_spin_interval"][0] <= gap <= t["free_spin_interval"][1],
             f"{gap:.1f}스핀 (목표 {t['free_spin_interval'][0]}~{t['free_spin_interval'][1]})")]


def agreement_checks(d, r, s):
    """허용 오차는 임의의 숫자가 아니라 표준오차의 3배."""
    diff, trig = abs(s["rtp"] - float(r["rtp"])), abs(s["trigger"] - float(r["trigger"]))
    return [("계산과 시뮬레이션의 RTP 일치", diff <= 3 * s["se"],
             f"차이 {diff:.3%}p (허용 {3*s['se']:.3%}p)"),
            ("프리스핀 발동률 일치", trig <= 3 * s["trigger_se"],
             f"차이 {trig:.4%}p (허용 {3*s['trigger_se']:.4%}p)")]


def experience_checks(d, s):
    """플레이어가 겪는 흐름. 확률식으로 구하지 않으므로 시뮬레이션 값으로 판정한다."""
    t = d["config"]["targets"]
    hit, vol = t["hit_rate"], t["volatility"]
    profit, bust = t["profit_rate_min"], t["bust_rate_max"]
    return [("적중률이 목표 범위", hit[0] <= s["hit_rate"] <= hit[1],
             f"{s['hit_rate']:.2%} (목표 {hit[0]:.0%}~{hit[1]:.0%})"),
            ("변동성(표준편차)이 목표 범위", vol[0] <= s["sd"] <= vol[1],
             f"{s['sd']:.2f} (목표 {vol[0]}~{vol[1]})"),
            ("본전 초과 당첨률", s["profit_rate"] >= profit,
             f"{s['profit_rate']:.2%} (목표 {profit:.0%} 이상)"),
            ("300스핀 전 파산율", s["bust_rate"] <= bust,
             f"{s['bust_rate']:.1%} (목표 {bust:.0%} 이하)")]


def quick(d):
    errors = structure_errors(d)
    if errors:
        return [("데이터 구조", False, e) for e in errors], None
    r = calculate(d)
    return [("데이터 구조", True, "이상 없음")] + target_checks(d, r), r


def write_report(checks, r, s, stamp):
    ok = all(c[1] for c in checks)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "report.json").write_text(json.dumps(
        {"passed": ok, "fingerprint": stamp, "theory_rtp": float(r["rtp"]), "simulation": s},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [f"# 슬롯 검증 보고서: {'통과' if ok else '실패'}", "",
          "`tools/verify.py`가 자동으로 쓴 파일입니다. 직접 고치지 않습니다.", "",
          f"- 데이터 지문: `{stamp}`", f"- 시뮬레이션: {s['spins']:,}스핀, 시드 {s['seed']}", "",
          "| 검사 | 결과 | 측정값 |", "|---|---|---|"]
    md += [f"| {n} | {'통과' if p else '**실패**'} | {v} |" for n, p, v in checks]
    md += ["", "## 환수율 구성 (확률식)", "", "| 항목 | 기여 |", "|---|---:|"]
    md += [f"| {k} | {float(v):.3%} |" for k, v in r["parts"].items()]
    md += [f"| 기본 게임 합계 | {float(r['base']):.3%} |", f"| 프리스핀 | {float(r['free']):.3%} |",
           f"| **전체 RTP** | **{float(r['rtp']):.3%}** |", "",
           "## 체감 지표 (시뮬레이션)", "", "| 지표 | 값 |", "|---|---:|",
           f"| 시뮬레이션 RTP | {s['rtp']:.3%} |", f"| 적중률 | {s['hit_rate']:.2%} |",
           f"| 본전 초과 당첨률 | {s['profit_rate']:.2%} |",
           f"| 본전 이상 당첨률(정확히 본전 포함) | {s['even_rate']:.2%} |",
           f"| 표준편차(베팅 배수) | {s['sd']:.2f} |", f"| 최대 당첨(베팅 배수) | {s['best']:,.1f} |",
           f"| 최장 연속 미당첨 | {s['longest_dry']}스핀 |",
           f"| 100배 자금으로 300스핀 전 파산 | {s['bust_rate']:.1%} |", ""]
    (RESULTS / "report.md").write_text("\n".join(md), encoding="utf-8")


def main(args):
    if "--status" in args:
        path = RESULTS / "report.json"
        rep = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        fresh = rep.get("fingerprint") == fingerprint()
        print("보고서 최신 여부:", "최신" if fresh else "오래됨 또는 없음", "/ 통과:", rep.get("passed"))
        return 0 if fresh and rep.get("passed") else 1
    stamp, d = fingerprint(), load()
    checks, r = quick(d)
    if r and "--quick" not in args:
        s = simulate(d)
        checks += agreement_checks(d, r, s) + experience_checks(d, s)
        write_report(checks, r, s, stamp)
    for name, ok, value in checks:
        print(f"[{'통과' if ok else '실패'}] {name}: {value}")
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    use_utf8()
    sys.exit(main(sys.argv[1:]))
