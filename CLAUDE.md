# 슬롯 게임 설계 프로젝트

5릴 3행 20라인 슬롯의 릴과 배당표를 설계하고, 환수율(RTP)을 확률식과 시뮬레이션으로 검증한다.
게임 내 가상 재화를 전제로 한 기획 포트폴리오다.

## 시작할 때

1. `SPEC.md`에서 규칙과 완료 기준을 확인한다.
2. `DECISIONS.md`에서 이미 정한 것과 실패한 시도를 확인한다.
3. `python tools/verify.py --status`로 마지막 보고서가 지금 데이터로 만든 것인지 확인한다.

## 파일의 역할

| 파일 | 고치는 방법 |
|---|---|
| `data/symbol_counts.csv`, `data/paytable.csv` | 밸런스 조정은 여기서 한다 |
| `data/reels.csv` | `tools/build_reels.py`가 만든다. 직접 고치지 않는다 |
| `data/config.json` | 목표 범위와 프리스핀 규칙. 사용자 승인 후 고친다 |
| `results/` | `tools/verify.py`가 만든다. 직접 고치지 않는다 |
| `play/template.html` | 플레이 빌드의 화면. 고친 뒤 `python play/build.py`를 실행한다 |
| `play/index.html` | `play/build.py`가 만든다. 직접 고치지 않는다 |
| `play/variants/` | 비교용 예전 배당표. 고치지 않는다 |

## 규칙

- 수치는 `data/`에만 둔다. 코드에 배당이나 확률을 쓰지 않는다.
- RTP와 확률은 도구가 출력한 값만 말한다. 암산하거나 추정한 값을 결과처럼 쓰지 않는다.
- 검사가 실패하면 수치를 고친다. 목표 범위, 허용 오차, 테스트를 바꿔서 통과시키지 않는다.
- `calc.py`와 `simulate.py`는 당첨 판정을 공유하지 않는다. 공유하면 같은 실수를 서로 잡지 못한다.
- `data/`를 바꾸면 `python play/build.py`도 다시 실행한다. `--status`로 최신 여부를 확인할 수 있다.
- "완료"는 `python tools/verify.py`가 통과한 뒤에만 말한다.
- 재미는 도구가 판정하지 못한다. 플레이 판단이 필요하면 사용자에게 넘긴다.
- 답변과 문서는 한국어로 쓴다.
