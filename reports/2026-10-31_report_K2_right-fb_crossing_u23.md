# 스카우팅 리포트: K2 23세 이하 오른쪽 풀백 (크로스 중심)

작성일: 2026-10-31 · 데이터: FotMob (as of 2026-10-27)

## 1. 검색 조건

| 조건 | scout.py 옵션 |
|---|---|
| K리그2만 | `--league K2` |
| 오른쪽 | `--side R` |
| 23세 이하 | `--max-age 23` |
| 미드필더 출신 포함 | 기본값 (converted 포함, `--specialists` 사용 안 함) |
| 최소 출전 | 600분 (기본값) |
| 핵심 지표 | 성공 크로스 /90 (`crosses`), 크로스 정확도 (`cross_acc`), 보조로 공격포인트 /90 (`ga`) |

조건에 맞는 K2 선수는 10명이고, 600분 이상은 7명입니다. 이 리포트는 K2만 다루므로 K1과 섞인 랭킹은 없습니다.

## 2. 숏리스트 (K2)

| 선수 | Lg | 포지션 | 유형 | 나이 | 리그 출전(분) | 성공 크로스 /90 | 크로스 정확도 | G+A /90 |
|---|---|---|---|---|---|---|---|---|
| Lee Geon-Hee @ Suwon Samsung Bluewings | K2 | RB/RWB | specialist | 21 | 2161 | 1.46 (1위) | 35.7% (35/98) (2위) | 0.21 |
| Park Chang-Woo @ Cheonan City | K2 | RM/RB/RWB/LB | converted (RM) | 23 | 2395 | 0.94 (2위) | 41.0% (25/61) (1위) | 0.19 |
| Kim Dae-Hwan @ Hwaseong FC | K2 | RM/RWB/LB | converted (RM) | 22 | 2447 | 0.85 (3위) | 28.4% (23/81) (4위) | 0.22 |

### 1) Lee Geon-Hee @ Suwon Samsung Bluewings (K2) — 전문 풀백
- **강점:** 성공 크로스가 1.46 /90으로 1위이고, 크로스 시도(98회)도 가장 많습니다. 정확도는 35.7%(35/98)로 2위입니다. 5도움에 평균 평점 6.99, 25선발로 주전입니다. 오른발이고, 패스 정확도는 83.9%(724/863)입니다.
- **우려:** 전체 경합 승률 44.4%, 공중볼 44.1%로 경합이 약한 편입니다. 수비 지표도 태클 1.25, 인터셉트 0.58 /90으로 낮습니다. 시장가치 정보가 없습니다.

### 2) Park Chang-Woo @ Cheonan City (K2) — 미드필더(RM) 출신
- **강점:** 크로스 정확도가 41.0%(25/61)로 1위이고, 성공 크로스 0.94 /90으로 2위입니다. 전체 경합 57.1%, 공중볼 53.1%, 인터셉트 1.09 /90으로 수비 지표도 좋습니다. 27경기 모두 선발이고 평균 평점은 7.04입니다. 시장가치는 €140K입니다.
- **우려:** 주 포지션이 RM이라 풀백 기용 여부를 판단해야 합니다. 패스 정확도가 77.3%(694/898)이고 선호 발 정보가 없습니다. 23세라 이번 조건의 상한 나이입니다.
- **워치리스트 (2026-10-31):** "모든 경기 선발, 가로채기 많음. 미드필더 출신이라 풀백 수비 위치는 영상으로 더 확인하기. 평점 7"

### 3) Kim Dae-Hwan @ Hwaseong FC (K2) — 미드필더(RM) 출신
- **강점:** 성공 크로스 0.85 /90으로 3위이고, 공격포인트 0.22 /90(2골 4도움)입니다. 2447분, 27선발로 출전 시간이 가장 깁니다. 평균 평점은 7.04입니다.
- **우려:** 크로스 정확도가 28.4%(23/81)로 낮습니다. 수비 지표는 태클 1.18, 인터셉트 0.51 /90이고, 성공 패스는 21.66 /90입니다. 주 포지션이 RM이고, 등록 포지션에 RB 없이 RWB만 있습니다. 선호 발 정보가 없습니다.
- **경합 % 주의:** 이 선수는 **지상 경합(43.7%)** 값만 있고 전체 경합 값은 없습니다. 다른 선수의 전체 경합 %와 비교하면 안 됩니다.

### 그 외 600분 이상 선수
| 선수 | Lg | 유형 | 리그 출전(분) | 성공 크로스 /90 | 크로스 정확도 | 비고 |
|---|---|---|---|---|---|---|
| Noh Seung-Ik @ Paju Frontier | K2 | specialist | 1676 | 0.59 | 25.0% (11/44) | 전체 경합 61.3%, 오른발 |
| Lee Jun-Jae @ Suwon Samsung Bluewings | K2 | specialist (주 포지션 LWB) | 613 | 0.59 | 25.0% (4/16) | low minutes (<900), 시도 수 적음 |
| Kang Dong-Hyun @ Ansan Greeners | K2 | converted (RM) | 1788 | 0.40 | 25.8% (8/31) | G+A 0.25 /90 (1위) |
| Park Jun-Seo @ Hwaseong FC | K2 | converted (CB) | 2229 | 0.12 | 30.0% (3/10) | 시도 10회뿐이라 % 신뢰 낮음, 지상 경합만 있음(54.5%) |

## 3. 소표본 제외 (600분 미만)

랭킹에서 제외했습니다(`--include-small` 미사용).

| 선수 | Lg | 리그 출전(분) | 노트 |
|---|---|---|---|
| Jung Kang-Min @ Jeonnam Dragons | K2 | 530 | aerial 3/4 small sample; peak value EUR 450K (2024-01) |
| Kwon Byeong-Jun @ Seongnam FC | K2 | 415 | joined Jan 2026 |
| Sin Il-Yeon @ Chungnam Asan FC | K2 | 225 | South Korea U23 squad (Oct 2026); joined Aug 2026 after loan at Dangjin Citizen |

## 4. 확인 필요 항목 (notes 기반, 확정 사실 아님)

- notes에 "to verify" 문구가 있는 선수는 없습니다.
- **풀백 기용 판단 필요** ("decide whether to keep as full-back"): Park Chang-Woo, Kim Dae-Hwan, Kang Dong-Hyun, Park Jun-Seo
- **Park Chang-Woo:** 풀백 수비 위치를 영상으로 확인해야 합니다(워치리스트). joined Jan 2026이고, peak value는 EUR 350K (2025-01)입니다.
- **Kang Dong-Hyun:** 노트에는 "turns 22 on 2026-10-29"라고 되어 있는데 scout.py는 나이를 21로 표시합니다. 생년월일을 확인해야 합니다.
- **Lee Jun-Jae:** 주 포지션이 LWB이고 "mostly a substitute"입니다. 오른쪽 자원으로 볼 수 있는지 확인이 필요합니다.
- **Noh Seung-Ik:** 노트에 "strong in duels but low pass accuracy"라고 되어 있습니다.
- 시장가치 정보 없음: Lee Geon-Hee, Noh Seung-Ik, Kang Dong-Hyun, Lee Jun-Jae
- 선호 발 정보 없음: Park Chang-Woo, Kim Dae-Hwan, Kang Dong-Hyun, Lee Jun-Jae

## 5. 실행한 명령

```
python3 scout.py metrics
python3 scout.py list --league K2 --side R --max-age 23 --save
python3 scout.py rank --by crosses --league K2 --side R --max-age 23 --save
python3 scout.py rank --by cross_acc --league K2 --side R --max-age 23 --save
python3 scout.py rank --by ga --league K2 --side R --max-age 23 --save
python3 scout.py show "Lee Geon-Hee@Suwon Samsung"
python3 scout.py show "Park Chang-Woo@Cheonan"
python3 scout.py show "Kim Dae-Hwan@Hwaseong"
python3 scout.py show "Noh Seung-Ik@Paju"
python3 scout.py show "Kang Dong-Hyun@Ansan"
python3 scout.py show "Park Jun-Seo@Hwaseong"
python3 scout.py show "Lee Jun-Jae@Suwon Samsung"
python3 scout.py show "Jung Kang-Min@Jeonnam"
python3 scout.py show "Kwon Byeong-Jun@Seongnam"
python3 scout.py show "Sin Il-Yeon@Chungnam"
```
