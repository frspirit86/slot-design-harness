"""Claude Code의 PostToolUse 훅. data/나 tools/가 수정되면 빠른 검사를 돌리고,
실패하면 종료 코드 2와 함께 이유를 돌려줘 에이전트가 이어서 고치게 한다.
통과하면 시뮬레이션 검사가 아직 남았다고 알린다."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8")


def main():
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    target = (event.get("tool_input") or {}).get("file_path")
    if not target:
        return 0
    path = Path(target)
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if not any(path.is_relative_to(ROOT / d) for d in ("data", "tools")):
        return 0
    if path.name == "symbol_counts.csv":
        built = run("tools/build_reels.py")
        if built.returncode:
            print(built.stdout + built.stderr, file=sys.stderr)
            return 2
    res = run("tools/verify.py", "--quick")
    if res.returncode:
        print(f"{path.name} 수정 후 빠른 검사 실패. 원인을 고친 뒤 계속할 것.\n"
              + res.stdout + res.stderr, file=sys.stderr)
        return 2
    # ASCII로 내보내 콘솔 인코딩의 영향을 받지 않게 한다
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": f"{path.name} 수정 후 빠른 검사 통과(구조, 이론 RTP, 프리스핀 간격). "
                             "적중률, 변동성, 본전 초과 당첨률, 파산율은 아직 확인되지 않았다. "
                             "완료를 말하기 전에 python tools/verify.py를 실행할 것."}}))
    return 0


if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
