# Scouting Assistant: K리그1·2 풀백 (24세 이하 중심)

Claude Code 안에서 쓰는 작은 개인용 스카우팅 도우미입니다. CSV 파일 하나와 파이썬 스크립트 하나(`scout.py`)가 중심이고, 같은 결과를 웹 화면(`app.py`, Streamlit)으로도 볼 수 있습니다. 외부 API는 없습니다.

## 1. 목적과 사용자

사용자는 저 자신입니다. 실제 구단이 어떤 기준으로 젊은 풀백을 평가하는지 궁금했고, 덜 알려진 K리그1(K1)·K리그2(K2)의 24세 이하 선수를 찾는 것이 목적입니다.

Project 2에서는 Project 1(24세 이하 풀백 59명)을 이어서 확장했습니다. Project 1 보고서는 [docs/project1_README.md](docs/project1_README.md)에 그대로 남겨 두었습니다.

**데이터를 K리그 1·2 전체 풀백으로 넓힌 이유**
1. **비교 기준이 생깁니다.** 24세 이하만 있으면 어떤 기록이 좋은 편인지 알기 어렵습니다. 전체 풀백이 있으면 리그 안에서 어디쯤인지(백분위) 알 수 있습니다.
2. **비슷한 선수 찾기가 의미 있어집니다.** "검증된 베테랑 풀백과 기록이 비슷한 24세 이하 선수" 같은 질문을 할 수 있습니다.
3. **원래 목적은 그대로입니다.** `--max-age 24`로 24세 이하만 볼 수 있습니다. 비교 대상만 넓어졌습니다.

**추가한 기능 4가지**

| 기능 | 하는 일 |
|---|---|
| ① Project 1 한계 개선 | 600–899분 선수에 `low minutes` 표시, 기록 기반 등급(`grades`), 내가 직접 매기는 평점 입력(`rate`) |
| ② 비슷한 선수 찾기 | `similar`: 한 선수와 기록 프로필이 가까운 선수를 리그별로 보여 줌 |
| ③ 역할별 점수 | `role`: 공격형·수비형·빌드업형 풀백마다 지표 가중치를 다르게 준 점수 |
| ④ 웹 화면 | `app.py` (Streamlit): 필터, 순위표, 두 선수 비교 차트 |

모든 숫자는 `scout.py`가 계산하고, Claude Code는 숫자를 추정하지 않습니다. Claude Code는 한국어로 답합니다. 규칙은 `CLAUDE.md`에 있습니다.

## 2. 사용 방법

**설치가 필요 없습니다.** `scout.py`는 파이썬 표준 라이브러리만 사용하며, 시스템의 `python3`로 실행합니다.

### 웹 화면 (Streamlit)

```
.venv/bin/streamlit run app.py        # 브라우저에서 http://localhost:8501
```
(`.venv`가 없으면 `python3 -m venv .venv && .venv/bin/pip install -r requirements-app.txt`)

- 왼쪽 사이드바: 리그, 최대 나이(기본 24), 왼쪽/오른쪽, 전문 풀백만, 최소 출전시간, 소표본 포함
- **순위표** 탭: 지표 하나 또는 역할 점수로 리그별 순위
- **두 선수 비교** 탭: 9개 지표의 리그 내 백분위 막대 차트 + 비교표
- **선수 상세** 탭: 프로필, 기록 등급과 내 평점, 비슷한 선수

웹 화면은 숫자를 직접 계산하지 않고 `scout.py` 결과만 보여 줍니다(표는 터미널 출력과 같습니다). 읽기 전용이라 평점(`rate`)과 메모(`note`)는 터미널에서 입력합니다.

### 슬래시 명령어 (Claude Code 안에서)

| 명령어 | 하는 일 |
|---|---|
| `/compare <Name@Team> ...` | `scout.py compare`를 실행하고 장단점을 요약합니다. 경고(리그 다름, 표본 부족, 듀얼 % 종류)를 모두 다시 보여줍니다. |
| `/report <조건>` | `list`와 `rank`를 `--save`로 실행하고, 요약을 `reports/<날짜>_report_<slug>.md`에 씁니다. |
| `/note <Name@Team> <내용>` | `scout.py note`로 `watchlist/`에 날짜가 붙은 메모를 추가합니다. |

### scout.py 직접 실행

```
python3 scout.py --help
python3 scout.py metrics
```

하위 명령: `list`, `rank`, `compare`, `show`, `grades`, `similar`, `role`, `rate`, `note`, `metrics`.
주요 필터: `--league K1|K2|all`, `--min-minutes 600`, `--include-small`, `--specialists`, `--side L|R`, `--max-age N`, `--save`.

예시:

```
# K2 오른쪽 전문 풀백, 90분당 태클 순위
python3 scout.py rank --by tackles --side R --league K2 --specialists

# 23세 이하 왼쪽 전문 풀백, 90분당 패스 성공 상위 5명, reports/에 저장
python3 scout.py rank --by passes --side L --max-age 23 --specialists --top 5 --save

# 선수 한 명의 전체 프로필 (데이터 메모와 관찰 메모 포함)
python3 scout.py show "Choi Woo-Jin@Jeonbuk Hyundai Motors FC"

# 기록 등급(1–10)과 내 평점을 나란히 보기
python3 scout.py grades "Choi Woo-Jin@Jeonbuk Hyundai Motors FC" "Kim Jae-Hyun@FC Anyang"

# 검증된 선수와 기록 프로필이 비슷한 24세 이하 풀백 (리그별 상위 10명)
python3 scout.py similar "Hwang Jae-Won@Daegu FC" --max-age 24

# 역할별 점수: 24세 이하 공격형 풀백 순위 (리그별, 지표별 백분위 함께 표시)
python3 scout.py role attacking --max-age 24 --top 10
python3 scout.py role --list    # 역할별 지표와 가중치

# 내가 직접 본 선수에게 평점 입력 (1–10, 준 항목만 바뀜)
python3 scout.py rate "Kim Jae-Hyun@FC Anyang" --defending 7 --crossing 6
```

**기록 등급과 내 평점은 다릅니다.**
- 기록 등급(`grades`, `show`): `scout.py`가 같은 리그 600분 이상 풀백 안에서 백분위를 계산해 1–10으로 바꾼 값입니다. buildup(패스/90, 패스 성공률), defending(태클·인터셉트·리커버리/90), crossing(크로스/90, 크로스 성공률. 시도 10회 이상일 때만) 세 항목만 있습니다. speed와 stamina는 데이터가 없어 등급이 없습니다. CSV에 저장하지 않습니다.
- 내 평점(`rate`): 직접 본 선수에게만 제가 매기는 1–10점이고, CSV의 `rating_*` 칸에 저장됩니다.

**역할별 점수(`role`)는 리그 안 백분위의 가중 평균(0–100)입니다.** 가중치는 `scout.py`의 `ROLES`에 있고 제가 정한 값입니다.

| 역할 | 지표 (가중치 %) |
|---|---|
| attacking | 크로스/90 25, 공격포인트/90 20, 패스/90 20, 크로스 성공률 15, 패스 성공률 10, 리커버리/90 10 |
| defensive | 태클/90 25, 인터셉트/90 25, 경합 승률 20, 공중볼 승률 15, 리커버리/90 15 |
| buildup | 패스/90 35, 패스 성공률 35, 리커버리/90 15, 인터셉트/90 15 |

총점 옆에 지표별 백분위가 모두 나옵니다. 크로스 시도가 10회 미만이면 크로스 성공률을 빼고 남은 가중치로 계산하며 `partial`로 표시합니다. 점수는 리그 안 상대 위치라서 K1 점수와 K2 점수는 서로 비교하지 않습니다.

**비슷한 선수(`similar`)는 기록 프로필 유사도입니다.** 9개 지표(패스/90, 패스 성공률, 크로스/90, 크로스 성공률, 태클·인터셉트·리커버리/90, 경합 승률, 공중볼 승률)를 각 선수의 리그 안에서 z-점수로 바꾸고, 지표별 차이의 제곱평균제곱근(RMS)을 거리로 씁니다. 작을수록 비슷합니다. 결과는 리그별로 따로 나오고, 리그 수준 차이는 보정하지 않습니다. z-점수에는 성향과 수준이 함께 들어 있어서 순수한 플레이 스타일 비교는 아닙니다.

선수는 `Name@Team` 형식으로 지정합니다. 같은 이름이 다른 클럽에 있을 수 있기 때문입니다.

기본 동작: K1과 K2는 따로 순위를 매깁니다(`--combine`으로 합치면 리그 칸이 남습니다). 리그 출전 600분 미만이거나 출전 시간이 비어 있는 선수는 `small sample`로 표시되고, `--include-small`을 쓰지 않으면 순위에서 빠집니다. 600–899분 선수는 순위에 남지만 `low minutes (<900)`으로 표시됩니다(`small sample`은 순위 제외, `low minutes`는 포함하되 주의 표시). 전환 선수(예: `CB/LB`)는 포함되며 따로 표시됩니다. `--specialists`는 첫 포지션이 LB, RB, LWB, RWB인 선수만 남깁니다. 종합 점수는 역할별 점수(`role`)만 있고, 항상 지표별 점수와 함께 나옵니다.

## 3. 데이터

- 파일: `data/players.csv`
- **171명** (K1 75명, K2 96명), FotMob 공개 페이지 기준. Project 2에서 U24 59명 → K리그 1·2 전체 풀백으로 넓혔습니다.
- **2026-12-03** 기준으로 `tools/fetch_fotmob.py`가 리그 → 팀 스쿼드 → 선수 페이지 순서로 모았습니다. 숫자는 페이지에 들어 있는 값을 그대로 복사하고, 원본은 `data/raw/2026-12-03/`에 남겨 두었습니다. 모든 행에 `as_of_date`와 FotMob 선수 페이지 링크(`source`)가 있습니다.
- **선정 기준:** 스쿼드 페이지 포지션에 LB, RB, LWB, RWB 중 하나라도 있는 선수 + Project 1의 59명. U24만 보려면 `--max-age 24`를 씁니다.
- 데이터 검사: `python3 tests/check_data.py` (형식·범위·중복·나이 확인).
- Project 1 때 적은 메모는 `(10-27 note)`를 붙여 남겼습니다. 지금은 맞지 않을 수 있습니다.
- 누적 기록은 2026 리그 시즌 합계이고, 90분당 값은 `scout.py`가 `league_minutes`로 계산합니다.
- `duels_won_pct`는 FotMob의 "Duels won %"(전체 경합) 값입니다. 재수집 후 171명 모두 이 칸을 쓰고 `ground_duels_won_pct`는 비어 있습니다. 두 값은 서로 비교하지 않습니다.
- 리그 출전시간이 빈 8명은 2026 리그 기록이 없어 `small sample`로 처리됩니다.
- Lim Jun-Young @ Gimcheon Sangmu는 K1 팀 소속이지만 2026 기록이 K2뿐이라 제 결정으로 K2로 분류했습니다(군 복무 임대).
- `rating_*` 칸은 제가 직접 본 선수에게만 `scout.py rate`로 채웁니다.
- `notes`에는 확인할 내용(임대, 계약 만료, "to verify")이 있으며, 확정된 사실로 다루지 않습니다.

## 4. 작업 과정

모든 단계에서 Claude Code가 먼저 계획을 보여 주고, 제가 승인한 뒤에 코드나 파일을 바꿨습니다(`CLAUDE.md` 규칙 9).

1. **규칙 정리:** 계획서와 기존 `CLAUDE.md`가 충돌하는 부분을 먼저 정리했습니다.
   - 역할 점수는 "종합 점수 금지" 규칙의 예외로 허용하되, 항목별 점수를 항상 함께 보여 줍니다.
   - Streamlit은 `app.py`에서만 씁니다.
   - 600분 `small sample`과 900분 `low minutes` 두 단계로 나눴습니다.
   - `rating_*`는 제가 직접 본 선수에게만 입력합니다.
2. **데이터 확장:**
   - 데이터 양식과 검사 스크립트(`tests/check_data.py`)를 먼저 만들었습니다.
   - `tools/fetch_fotmob.py`로 K1 12팀·K2 17팀 스쿼드에서 풀백 171명을 모았습니다.
   - 기존 59명도 같은 날 기준으로 다시 받았습니다. 59명 중 58명의 값이 10-27 데이터와 달랐습니다.
3. **기능 ①** `low minutes`, `grades`, `rate`
4. **기능 ②** `similar`
5. **기능 ③** `role`: 가중치는 Claude Code가 낸 초안을 제가 검토하고 승인했습니다.
6. **기능 ④** `app.py`

기능마다 계획 → 승인 → 구현 → 독립 검증 → 문서 업데이트 → 커밋 순서로 진행했습니다.

## 5. Claude Code 사용 증거

Project 1의 발췌는 [docs/evidence.md](docs/evidence.md)에 있습니다. Project 2에서 있었던 일은 다음과 같습니다.

1. **AI가 평점을 매기는 것을 거절했습니다.**
   - 제가 "경기를 다 보기 힘드니 선수 정보로 평점을 매겨 달라"고 요청했습니다.
   - Claude Code는 이를 거절했습니다. 계획서의 "AI가 계산한 값은 쓰지 않는다" 원칙과 맞지 않고, speed와 stamina는 근거 데이터가 없다는 이유였습니다.
   - 대신 `scout.py`가 계산하는 기록 기반 등급(`grades`)을 제안했고, 그 방식으로 만들었습니다.
2. **계획서와 규칙의 충돌을 먼저 찾았습니다.** 기능을 만들기 전에 다섯 군데를 표로 정리해서 보여 줬습니다. 종합 점수 금지와 역할 점수, 표준 라이브러리 규칙과 Streamlit, 600분과 900분 기준, `rating_*` 칸, U24 범위입니다.
3. **숫자를 직접 옮겨 적지 않았습니다.**
   - FotMob 링크로 데이터를 넣어 달라는 요청에, Claude Code가 페이지를 읽고 숫자를 옮겨 적으면 잘못 옮겨도 확인할 수 없다고 설명했습니다.
   - 대신 페이지에 들어 있는 JSON을 스크립트로 추출하는 방법을 먼저 시험한 뒤 사용했습니다.
   - 원본은 `data/raw/`에 남겼고, 3명을 원본과 대조했습니다(검증 K).
4. **수집 버그를 스스로 찾아 고쳤습니다.**
   - 첫 수집에서 Choi Woo-Jin 등 4명의 기록이 비어 있었습니다.
   - 원인은 정규 라운드 이후 FotMob이 리그 이름을 "K-League 1 Final Group A"로 바꾼 것이었고, 리그 ID(9080)는 같았습니다.
   - 리그 ID로 비교하도록 고쳤습니다(검증 J).
5. **검증 스크립트가 진짜로 실패할 수 있는지 확인했습니다.** 기능마다 계산을 일부러 틀리게 바꾼 복사본을 만들어 검증 스크립트가 FAIL을 내는지 확인했습니다(검증 H, N, R, U, X).
6. **확인하지 못한 것은 그렇다고 말했습니다.** 웹 화면의 차트는 헤드리스 검사만 했고, 브라우저 화면으로 직접 보지 못했다고 밝혔습니다.

## 6. 검증

자세한 내용: [docs/verification.md](docs/verification.md). 결과는 모두 실행 화면에서 옮겼습니다. Project 1 검증(A–F)도 같은 파일에 있습니다.

| 사례 | 확인한 것 | 결과 |
|---|---|---|
| G, H. 데이터 검사 | `tests/check_data.py`가 형식·범위·중복·나이 오류를 잡는지 | 일부러 넣은 오류 9가지 모두 보고, `FAIL - 8 errors, 6 warnings`, exit=1 |
| I. 전체 풀백 수집 | `tools/fetch_fotmob.py` + 데이터 검사 | 171행(K1 76, K2 95), 실패 0, `PASS - 0 errors, 0 warnings` |
| J. 리그 이름 변경 버그 | 리그 ID로 비교하도록 수정 후 재실행 | Choi Woo-Jin `league_minutes: 1561 -> 1920` (정상 수집) |
| K. CSV = 원본 | 3명의 CSV 값과 원본 JSON 대조 | 3명 모두 `MATCH` |
| L. 합치기 | 기존 59명 매칭, 메모 보존, 검사 | `old rows matched: 59/59`, `Rows: 171 (K League 1: 75, K League 2: 96)`, `PASS` |
| M, N. 기록 등급 | `tests/check_grades.py` (CSV에서 독립 계산) | `348/348 match - PASS`. 틀린 복사본 2개 모두 FAIL |
| O. 평점 입력 | 스크래치 복사본에서 `rate` 실행 | 준 항목만 바뀜, 범위 밖 값·빈 입력·애매한 이름 거부 |
| Q, R. 비슷한 선수 | `tests/check_similar.py` (후보 전체 목록, 자기 제외, 대칭) | `Checks: 10, mismatches: 0 - PASS`. 틀린 복사본 2개 모두 FAIL |
| T, U. 역할 점수 | `tests/check_roles.py` (역할 3 × 리그 2 순위표 전체) | `Tables checked: 6, mismatches: 0 - PASS`. 틀린 복사본 2개 모두 FAIL |
| W, X. 웹 화면 | `tests/check_app.py` (헤드리스) + 실제 서버 | 12개 항목 `PASS` (화면 표 = CLI 출력, 차트 백분위 = 독립 계산). 틀린 복사본 FAIL. 서버 health `ok` |
| P, S, V, Y. 회귀 확인 | 기능을 추가할 때마다 기존 검증 재실행 | 모두 `PASS` |

검증 스크립트(`tests/check_*.py`)는 `scout.py`를 import하지 않고 CSV에서 직접 다시 계산한 뒤 `scout.py` 출력과 비교합니다. 하나라도 다르면 종료 코드 1로 끝납니다. `check_app.py`만 예외로, 차트용 함수를 확인하려고 `scout.py`를 불러오되 기대값은 따로 계산합니다.

## 7. 잘된 점과 어려웠던 점

> 직접 작성할 부분입니다. 제 경험과 소감이라 Claude Code가 대신 쓰지 않았습니다.

### 잘된 점
1.
2.
3.

### 어려웠던 점
1.
2.
3.

## 8. 알려진 한계

- **한 시점, 한 출처:** 2026-12-03 기준이고 FotMob 하나만 사용했습니다. 다른 출처로 교차 확인하지 않았습니다.
- **자동 수집:** `tools/fetch_fotmob.py`는 FotMob 페이지 구조에 의존해서, 구조가 바뀌면 다시 고쳐야 합니다. FotMob 이용약관은 자동 수집을 제한할 수 있습니다. 개인 과제용으로 적은 수의 요청만 보냈습니다(요청 간격 2초).
- **리그 수준은 보정하지 않습니다.** 등급, 역할 점수, 비슷한 선수는 모두 각자 리그 안에서의 상대 위치라서 K1과 K2 숫자를 직접 비교하면 안 됩니다.
- **역할 가중치는 주관적입니다.** 제가 승인한 초안이고, 검증된 기준이 아닙니다.
- **비슷한 선수는 기록 분포가 비슷한 것입니다.** z-점수에는 성향과 수준이 함께 들어 있어서 플레이 스타일을 그대로 뜻하지 않습니다.
- **없는 지표:** 드리블, 전진 패스, 속도, 체력 데이터가 없습니다. 그래서 speed와 stamina는 기록 등급이 없습니다.
- **표본:** 600분 미만 선수는 등급·역할 점수·비슷한 선수에서 빠집니다. 600–899분 선수는 포함되지만 결과가 크게 흔들릴 수 있습니다.
- **포지션:** FotMob 스쿼드 페이지 기준이라 시점에 따라 바뀝니다. 포지션이 표시되지 않은 스쿼드 선수 106명은 제외했습니다.
- **웹 화면:** 헤드리스 검사로 숫자와 표는 확인했지만, 차트를 브라우저 화면으로 직접 확인하지는 않았습니다.
- **기록만 사용:** 전술과 영상은 반영되지 않습니다. `rating_*`(내 평점)는 아직 비어 있습니다.
- `notes`의 `(10-27 note)`와 "to verify" 항목은 아직 확인하지 않았습니다.

## 9. 채점용 핵심 파일

1. `scout.py`: 모든 계산 (필터, 순위, 90분당, 등급, 비슷한 선수, 역할 점수, 평점 입력)
2. `CLAUDE.md`: Claude Code가 따르는 규칙
3. `app.py`: 웹 화면 (계산 없이 `scout.py` 결과만 표시)
4. `tools/fetch_fotmob.py`: 데이터 수집
5. `tests/`: `check_data.py`, `check_per90.py`, `check_grades.py`, `check_similar.py`, `check_roles.py`, `check_app.py`
6. `docs/verification.md`: 검증 기록 A–Y
7. `data/players.csv`: K리그 1·2 풀백 171명 (2026-12-03), 원본은 `data/raw/2026-12-03/`
8. `docs/project1_README.md`: Project 1 보고서 (원본 보존)
