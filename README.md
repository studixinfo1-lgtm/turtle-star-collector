# 🐢 거북이 별 수집가 (Turtle Star Collector)

Python **turtle** 모듈만으로 만든 아케이드 게임입니다. 하늘에서 떨어지는 별을 모으고, 운석을 피하세요!

![게임 화면](screenshots/2_play.png)

## 실행 방법
```bash
python star_collector.py
```
- Python 3.8 이상 (외부 라이브러리 불필요, 표준 `turtle`만 사용)

## 조작법
| 키 | 동작 |
|---|---|
| ← → ↑ ↓ | 거북이 이동 |
| SPACE | 게임 시작 / 다시 시작 |
| P | 일시정지 / 계속 |
| ESC | 종료 |

## 게임 규칙
- ★ **별**: +10점 (연속으로 먹으면 콤보 보너스)
- ♥ **하트**: 목숨 +1 (최대 5, 레벨 2부터 등장)
- **운석**: 부딪히면 목숨 -1, 목숨이 0이 되면 게임 오버
- 100점마다 레벨 업 → 낙하 속도와 운석 수 증가
- 최고 점수는 `highscore.txt`에 저장

## 주요 구현 내용
- `screen.register_shape()`로 별·하트·운석 모양을 수학 좌표로 직접 생성
- `tracer(0)` + `update()` + `ontimer()`로 깜빡임 없는 50fps 게임 루프
- `onkeypress` / `onkeyrelease`로 키를 누르고 있는 동안 부드럽게 이동
- `distance()`를 이용한 충돌 판정
- 상태 머신(start / play / pause / over)으로 화면 전환 관리
- 파일 입출력으로 최고 점수 저장

## 스크린샷
| 시작 화면 | 게임 진행 |
|---|---|
| ![](screenshots/1_start.png) | ![](screenshots/2_play.png) |
| **일시정지** | **게임 오버** |
| ![](screenshots/3_pause.png) | ![](screenshots/4_gameover.png) |
