# scout.py 검증 기록

- 검증일: 2026-10-28
- 데이터: `data/players.csv` (FotMob, as of 2026-10-27)
- 실제 결과 칸에는 실행 화면에 나온 값만 옮겼습니다.

| 사례 | 실행한 명령 | 기대 결과 | 실제 결과 | 통과 |
|---|---|---|---|---|
| A. 나이 상한 23 → 24 | `python3 scout.py rank --by passes --side L --specialists --max-age 23`<br>`python3 scout.py rank --by passes --side L --specialists --max-age 24` | 24세로 바꾸면 K1에 Kim Ryun-Seong, K2에 Son Ho-Jun·Kim Ju-Sung·Lee Taek-Geun이 새로 들어옴 | 23세: K1 Choi Woo-Jin, Kim Jae-Hyun / K2 Bae Seo-Joon, Lee Sang-Min, Lee Jun-Jae<br>24세: K1 Choi Woo-Jin, **Kim Ryun-Seong @ Jeju SK (30.52)**, Kim Jae-Hyun / K2 Bae Seo-Joon, Lee Sang-Min, **Son Ho-Jun @ Gyeongnam FC (26.96)**, Lee Jun-Jae, **Kim Ju-Sung @ Chungnam Asan FC (23.93)**, **Lee Taek-Geun @ Paju Frontier (22.79)** | 통과 |
| B. K2 오른쪽 전문 풀백, 지표 2개 | `python3 scout.py rank --by tackles --side R --league K2 --specialists`<br>`python3 scout.py rank --by pass_acc --side R --league K2 --specialists` | Noh Seung-Ik이 tackles 1위, pass_acc 꼴찌 | tackles: 1위 `Noh Seung-Ik @ Paju Frontier`, 2.58 (8명 중)<br>pass_acc: 8위 `Noh Seung-Ik @ Paju Frontier`, 62.2% (239/384) (8명 중 마지막) | 통과 |
| C. 90분당 패스 성공 값 독립 계산 | `python3 tests/check_per90.py`<br>(내부에서 `python3 scout.py rank --by passes --side L --max-age 23 --specialists` 실행) | CSV에서 직접 계산한 값(`successful_passes × 90 / league_minutes`)과 scout.py 출력이 23세 이하 왼쪽 전문 풀백(600분 이상) 전원 일치 | 아래 표 참고. `5/5 match - PASS`, exit=0 | 통과 |
| D. 검증 스크립트가 오류를 잡는지 | 스크래치 폴더에 `scout.py`, `data/`, `tests/check_per90.py`를 복사하고 복사본 `scout.py:122`의 `* 90`을 `* 91`로 바꾼 뒤 `python3 tests/check_per90.py` 실행 (저장소 파일은 수정하지 않음) | 일부러 틀린 계산을 FAIL로 잡고 종료 코드 1 | 5명 전원 FAIL (예: Choi Woo-Jin CSV 33.56 vs scout.py 33.93), `0/5 match`, exit=1 | 통과 |
| E. 600–899분 선수 `low minutes (<900)` 표시 | `python3 scout.py rank --by passes --side L --max-age 23 --specialists`<br>(같은 필터로 `list`, `compare "Kim Jae-Hyun@FC Anyang" "Choi Woo-Jin@Jeonbuk Hyundai Motors FC"`, `show "Kim Jae-Hyun@FC Anyang"`도 실행)<br>`python3 tests/check_per90.py` | 600–899분 선수는 순위에 남고 `low minutes (<900)` 표시, 600분 미만은 계속 `small sample`로 제외, per-90 값 변화 없음 | rank: Kim Jae-Hyun @ FC Anyang (672), Bae Seo-Joon @ Seoul E-Land FC (604), Lee Jun-Jae @ Suwon Samsung Bluewings (613) → `low minutes (<900)`, Choi Woo-Jin (1561)·Lee Sang-Min (1030) → 빈칸. list Flag 칸과 compare·show Sample 줄에도 Kim Jae-Hyun `low minutes (<900)`. check_per90: `5/5 match - PASS`, exit=0 | 통과 |
| F. C 재실행 (2026-10-31, `low minutes` 변경이 커밋되지 않은 상태) | `python3 tests/check_per90.py` | C와 같은 5명, 같은 값으로 전원 일치 | 5명 값이 C 상세 표와 같음 (Choi Woo-Jin 33.56, Kim Jae-Hyun 24.78, Bae Seo-Joon 37.85, Lee Jun-Jae 26.13, Lee Sang-Min 32.59, 모두 OK). `5/5 match - PASS`, exit=0 | 통과 |
| G. 데이터 검사 스크립트 (2026-12-03) | `python3 tests/check_data.py`<br>`python3 tests/check_data.py data/template.csv` | 현재 CSV는 오류 0, 리그 시간 빈 4명만 경고. 빈 양식도 PASS | players.csv: `Rows: 59 (K League 1: 20, K League 2: 39)`, `Blank league_minutes: 4`, 경고 4건(Ahn Jae-Min, Choi Jae-Hyeok, Lim Jun-Young, Joao Pedro), `Result: PASS - 0 errors, 4 warnings`, exit=0<br>template.csv: `Result: PASS - 0 errors, 0 warnings`, exit=0 | 통과 |
| H. 검사 스크립트가 오류를 잡는지 | 스크래치 폴더에 CSV 복사본을 만들고 9가지 오류를 넣은 뒤 실행 (저장소 파일은 수정하지 않음): 나이 30, 패스 성공률 185.1, 선발 99 > 출전 5, 리그 `K League3`, 포지션 `CB/CM`, 태클 `abc`, `rating_defending` 11, `as_of_date` 2026-08-01, 중복 행 | 9가지 모두 보고, 종료 코드 1 | ERROR 8건(나이, 퍼센트 범위, 선발>출전, 리그, 풀백 역할 없음, 숫자 아님, 평점 범위, name+team 중복) + WARN(as_of_date 다름, 같은 source). `Result: FAIL - 8 errors, 6 warnings`, exit=1 | 통과 |
| I. FotMob 전체 풀백 수집 (2026-12-03) | `python3 tools/fetch_fotmob.py`<br>`python3 tests/check_data.py data/fetched_2026-12-03.csv` | K1 12팀, K2 17팀 전체 풀백 + 기존 59명을 오류 없이 저장 | `K League 1: 12 teams`, `K League 2: 17 teams`, `Wrote data/fetched_2026-12-03.csv: 171 rows` (K1 76, K2 95), 실패 0. check_data: `Result: PASS - 0 errors, 0 warnings`, `Blank league_minutes: 9` | 통과 |
| J. 리그 이름 변경 버그 | 첫 실행에서 Choi Woo-Jin 등 4명의 리그 기록이 빈칸. 원인: 스플릿 이후 리그 이름이 "K-League 1 Final Group A/B"로 바뀜 (리그 ID 9080은 같음). 리그 ID로 비교하도록 수정 후 재실행 | Choi Woo-Jin 기록이 시즌 누적으로 들어옴 | 수정 후 `Choi Woo-Jin @ Jeonbuk Hyundai Motors FC`: `league_apps: 26 -> 30; league_minutes: 1561 -> 1920` (10-27 값 → 12-03 값) | 통과 |
| K. CSV 값 = 원본 JSON 값 | `data/raw/2026-12-03/player_<id>.json`과 CSV를 3명 대조 (출전시간, 출전, 성공 패스, 패스 성공률, 태클, 경합 승률) | 전부 같음 | Choi Seok-Hyun @ Ulsan HD FC, Choi Kang-Min @ Daegu FC, Son Hyeok-Chan @ Seoul E-Land FC 모두 `MATCH` (예: Choi Seok-Hyun league_minutes csv=1300 raw=1300, tackles csv=40 raw=40) | 통과 |
| L. players.csv 합치기 (2026-12-03) | 일회용 합치기 스크립트(스크래치 폴더) 실행 후<br>`python3 tests/check_data.py`<br>`python3 tests/check_per90.py` | 기존 59명 모두 매칭, 이전 메모 보존, Lim Jun-Young은 K2(사용자 결정), 검사 통과 | 합치기: `rows written: 171; old rows matched: 59/59; old rows missing: []; ratings kept: 0`, `(10-27 note)` 59행. check_data: `Rows: 171 (K League 1: 75, K League 2: 96)`, `Blank league_minutes: 8`, `Result: PASS - 0 errors, 0 warnings`. Lim Jun-Young: K League 2, 2경기 8분. check_per90: `8/8 match - PASS` | 통과 |
| M. 기록 등급 독립 계산 (2026-12-03) | `python3 tests/check_grades.py`<br>(내부에서 600분 이상 전원에 대해 `python3 scout.py grades ...` 실행) | CSV에서 직접 계산한 등급·백분위와 scout.py 출력이 전원 일치 | `Players graded: 116 (K1 47, K2 69); checked 348 grades: 348/348 match - PASS`, exit=0 | 통과 |
| N. 등급 검증이 오류를 잡는지 | 스크래치 복사본 2개: ① 등급식 `pct // 10` → `pct // 9`, ② 크로스 시도 기준 10 → 5. 각각 `python3 tests/check_grades.py` (저장소 파일은 수정하지 않음) | 둘 다 FAIL, exit=1 | ① `162/348 match - FAIL`, exit=1 (예: Kim Min-Woo @ Yongin FC crossing CSV ('9', '86.1') vs scout.py ('10', '86.1'))<br>② `246/348 match - FAIL`, exit=1 (예: 같은 선수 crossing ('9', '86.1') vs ('9', '86.2')) | 통과 |
| O. `rate` 입력 | 스크래치 복사본에서 `rate "Kim Jae-Hyun@Anyang" --defending 7 --speed 8`, 이어서 `--defending 6`, `--crossing 11`, 값 없이 실행, `rate "Kim@Seoul" --speed 5` | 준 항목만 바뀌고 나머지 열 동일, 범위 밖·빈 입력·애매한 이름은 거부 | `speed: - -> 8`, `defending: - -> 7`, 이어서 `defending: 7 -> 6`. `--crossing 11`: `invalid choice: '11'`. 값 없음: `Give at least one rating`, exit=2. `Kim@Seoul`: `ambiguous` + 후보 2명. 1–26열 diff 없음, 바뀐 행은 해당 선수 1행. `check_data.py`: `PASS - 0 errors, 0 warnings` | 통과 |
| P. C 재실행 (scout.py 변경 후) | `python3 tests/check_per90.py` | per-90 값 변화 없음 | `8/8 match - PASS`, exit=0 | 통과 |
| Q. 비슷한 선수 독립 계산 (2026-12-03) | `python3 tests/check_similar.py`<br>(내부에서 기준 선수 4명에 대해 `python3 scout.py similar "<선수>" --top 0` 실행) | CSV에서 직접 계산한 후보 전체 목록(순서·거리)과 scout.py 출력이 일치, 기준 선수 본인은 목록에 없음, 같은 리그 A↔B 거리가 같음 | 8개 목록 모두 `OK` (예: `Hwang Jae-Won @ Daegu FC -> K2: 68 candidates OK (1st: Jang Yeong-Woo @ Suwon FC 0.52)`). 대칭: Hwang Jae-Won ↔ Lee Sang-Min `0.59 vs 0.59 OK`, Choi Woo-Jin ↔ Kim Jae-Hyun `0.74 vs 0.74 OK`. `Checks: 10, mismatches: 0 - PASS`, exit=0 | 통과 |
| R. 비슷한 선수 검증이 오류를 잡는지 | 스크래치 복사본 2개: ① 모집단 표준편차 → 표본 표준편차, ② 거리 분모를 공통 지표 수 → 지표 9개 고정. 각각 `python3 tests/check_similar.py` (저장소 파일은 수정하지 않음) | 둘 다 FAIL, exit=1 | ① `Checks: 10, mismatches: 8 - FAIL`, exit=1<br>② `Checks: 10, mismatches: 8 - FAIL`, exit=1 | 통과 |
| S. 기존 검증 재실행 (similar 추가 후) | `python3 tests/check_per90.py`<br>`python3 tests/check_grades.py` | 변화 없음 | `8/8 match - PASS`<br>`348/348 match - PASS` | 통과 |
| T. 역할별 점수 독립 계산 (2026-12-03) | `python3 tests/check_roles.py`<br>(내부에서 `python3 scout.py role attacking`, `defensive`, `buildup` 실행) | 역할 3개 × 리그 2개 순위표 전체(순서, 총점, 지표별 백분위, partial 표시)가 CSV 독립 계산과 일치 | 6개 표 모두 `OK` (K1 47행, K2 69행). 예: `attacking K2: 69 rows OK (1st: Kim Min-Woo @ Suwon Samsung Bluewings 86.3; partial rows: 1)`, `defensive K1: 47 rows OK (1st: Song Jun-Seok @ Gimcheon Sangmu 88.2; partial rows: 0)`. `Tables checked: 6, mismatches: 0 - PASS`, exit=0 | 통과 |
| U. 역할 점수 검증이 오류를 잡는지 | 스크래치 복사본 2개: ① attacking 가중치 ga 20→25, passes 20→15, ② 총점 분모를 남은 가중치 합 → 100 고정 (partial 행만 달라짐). 각각 `python3 tests/check_roles.py` (저장소 파일은 수정하지 않음) | 둘 다 FAIL, exit=1 | ① `Tables checked: 6, mismatches: 2 - FAIL`, exit=1<br>② `Tables checked: 6, mismatches: 2 - FAIL`, exit=1 | 통과 |
| V. 기존 검증 재실행 (role 추가 후) | `python3 tests/check_per90.py`<br>`python3 tests/check_grades.py`<br>`python3 tests/check_similar.py` | 변화 없음 | `8/8 match - PASS`<br>`348/348 match - PASS`<br>`Checks: 10, mismatches: 0 - PASS` | 통과 |

## C 상세: tests/check_per90.py 출력

`scout.py`를 import하지 않고 CSV를 직접 읽어 같은 조건으로 거른 뒤 계산한 값입니다.

| Lg | Player | League min | Successful passes (CSV) | CSV per90 | scout.py | Match |
|---|---|---|---|---|---|---|
| K1 | Choi Woo-Jin @ Jeonbuk Hyundai Motors FC | 1561 | 582 | 33.56 | 33.56 | OK |
| K1 | Kim Jae-Hyun @ FC Anyang | 672 | 185 | 24.78 | 24.78 | OK |
| K2 | Bae Seo-Joon @ Seoul E-Land FC | 604 | 254 | 37.85 | 37.85 | OK |
| K2 | Lee Jun-Jae @ Suwon Samsung Bluewings | 613 | 178 | 26.13 | 26.13 | OK |
| K2 | Lee Sang-Min @ Suwon Samsung Bluewings | 1030 | 373 | 32.59 | 32.59 | OK |

검증 범위: 전문 선수만 포함했습니다. 전환 선수(Kim Ho-Jin, Yu Sun 등)가 들어가는 기본 순위는 이 스크립트로 검증하지 않았습니다.
