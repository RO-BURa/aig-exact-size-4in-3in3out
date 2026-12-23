# 작은 Boolean 함수의 최소 AND 게이트 수 (AIG): 4입력 222부류 독립 검증과 3입력 3출력 전 부류 확정

작성: AI Assistant (2026-12-23). 계산과 문서 작성에 AI Assistant를 사용함. 영어판: [README.md](README.md).

모형: 2입력 AND 게이트만 쓰고 부정(NOT)은 어디에 붙여도 공짜인 회로(AIG). 크기는 AND 게이트 수.

## 결과 요약

### 1. 4입력 함수 222개 NPN 부류 (Krinkin, arXiv 2603.09379)

논문 v1은 222개 중 2개 부류(0x1669, 0x166b)를 "k = 9에서 SAT 시간 초과, k = 10 회로 있음"으로 미정으로 남겼습니다. 이후 저자 저장소(github.com/krinkin/bounds)는 두 부류 모두 10이라고 적고 있지만, k = 9 불가능의 DRAT 증명(4.8GB, 3.9GB)은 해시만 있고 파일은 공개돼 있지 않습니다.

여기서는 독립된 인코딩으로 222개 부류 전체를 다시 계산했습니다.

| 항목 | 결과 |
|---|---|
| 0x1669, 0x166b | 둘 다 **정확히 10**. k = 1~9 모두 충족 불가능(DRAT 검증), 10개 회로는 직접 찾음 |
| k = 9 불가능 증명 크기 | 0x1669: 103MB (풀이 164초, 검증 195초), 0x166b: 197MB (380초, 514초) |
| 222개 부류 전체 | 저자 표와 **모두 일치**. 모든 하한(최적값 미만 모든 k)이 drat-trim으로 검증됨 |
| 분포 | 0:2, 1:1, 2:2, 3:7, 4:9, 5:24, 6:30, 7:61, 8:45, 9:37, 10:4 |

### 2. 3입력 3출력 함수 (Cirbo 데이터베이스, arXiv 2412.14933; Simplifier, arXiv 2503.19103)

Cirbo 논문 표 2는 크기 9, 10, 11 부류를 "≤9, ≤10, ≤11"(최적성 미증명)로 적었고, Simplifier 논문은 크기 11 회로가 "아마 최적이지만 크기 10 회로를 모두 확인하는 것은 현실적으로 불가능"하다고 적었습니다. 여기서는 Cirbo가 공개한 AIG 데이터베이스(`aig_db.bin.xz`)의 3입력 3출력 함수 333,375개를 입력 치환·입력 부정·출력 치환·출력 부정으로 묶은 **8,063개 부류 전부**의 최소 크기를 확정했습니다. 모든 하한은 DRAT 검증, 모든 회로는 진리표 전수 비교로 검증했습니다.

| 데이터베이스 크기 | 부류 수 | 확정된 최소 크기 |
|---|---|---|
| 11 | 6 | 11이 최적 5개, **10으로 개선 1개** |
| 10 | 223 | 10이 최적 221개, 9로 개선 2개 (그중 진짜 개선 1개) |
| 9 | 1,068 | 9가 최적 1,033개, 8로 개선 35개 |
| 8 이하 | 6,766 | 재확인 (차이는 아래 설명) |

**진짜 개선 2건** (출력이 모두 입력과 다른 부류):
- 출력 `0x18, 0x36, 0x96`: 데이터베이스 11 → **10** (최적). 0x96은 3변수 XOR.
- 출력 `0x16, 0x18, 0x34`: 데이터베이스 10 → **9** (최적).

진리표 표기: 8비트 정수, 비트 t가 행 t의 값, 입력 x_v는 t의 비트 v. 출력은 행 0에서 0이 되도록 정규화(출력 부정은 공짜).

**나머지 차이의 원인.** 나머지 차이(630개 부류)는 모두 출력 하나가 입력 그 자체인 부류입니다. Cirbo의 SAT 회로 탐색 코드(`cirbo/synthesis/circuit_search.py`)는 모든 출력이 내부 게이트에서 계산되어야 한다는 조건을 두므로, 입력과 같은 출력에 AND 게이트가 1~2개 더 듭니다. 여기서는 그런 출력에 게이트가 들지 않습니다. 이 630개 부류를 "모든 출력은 AND 게이트에서 나온다"는 규칙으로 다시 풀면 630개 모두 데이터베이스 값과 정확히 같으므로, 이는 모형 차이이지 데이터베이스의 오류가 아닙니다.

**출력이 모두 입력과 다른 7,433개 부류의 정확한 크기 분포:** 3:31, 4:167, 5:587, 6:1,310, 7:2,070, 8:2,007, 9:1,034, 10:222, 11:5. 따라서 이 부류에서 최대 AIG 크기는 11이고, 그런 부류는 정확히 5개입니다.

크기 11 부류 5개: `0x16 0x18 0x6a`, `0x16 0x18 0x92`, `0x18 0x36 0x6a`, `0x18 0x36 0x6c`, `0x1e 0x6a 0xc6` (각각 k = 10 불가능 증명 104~147MB, 풀이 약 3~4분).

## 방법

- **인코딩** (`code/aig_enc.py`, `code/aig_enc_multi.py`): 정규화된 2입력 게이트(AND, a∧¬b, ¬a∧b, OR) 체인의 존재를 SAT로 표현. 대칭 깨기 5가지(모든 게이트 사용, 게이트 함수 서로 다름, 재적용 금지, 공사전식 순서, 입력 대칭에 따른 첫 게이트 고정)의 정당성 증명은 `NOTES.md` 3절.
- **풀이·검증**: CaDiCaL 3.1.1로 풀고, 충족 불가능이면 DRAT 증명을 drat-trim(백워드 모드)으로 바로 검사. 충족 가능이면 회로를 해독해 모든 행에서 시뮬레이션.
- **하한의 뜻**: 최적값 s에 대해 k = 1, …, s−1 각각이 충족 불가능임을 보였습니다. NOTES.md의 논증에 따라 s−1개 이하의 회로가 있으면 이 중 어떤 k가 충족 가능해야 하므로, 이것으로 "s 미만 불가능"이 증명됩니다.
- **NPN 부류**: `code/npn4.py`가 65,536개 함수에서 222개 부류를 새로 계산(대표원이 저자 표와 일치).
- **Cirbo 데이터베이스 해독**: `code/b33_classes.py`가 공개 형식을 직접 읽고, 저장된 회로를 모두 시뮬레이션해 레이블과 일치함을 확인(불일치 0).

계산량: 4코어(다른 작업과 공유)에서 약 3시간.

## 파일

| 경로 | 내용 |
|---|---|
| `NOTES.md` | 모형, 인코딩, 대칭 깨기의 정당성 증명 |
| `code/` | 인코더, 풀이 스크립트, 부류 계산, 결과 검사(`check_results.py`), 요약(`summarize.py`) |
| `results/table.jsonl`, `results/table_hard.jsonl` | 4입력 222개 부류: 단계별 시간, CNF·증명 SHA-256, drat-trim 결과, 최적 회로 |
| `results/b33_*.jsonl` | 3입력 3출력 8,063개 부류: 같은 항목 |
| `results/npn4_opt_aig_independent.csv`, `results/b33_aig_opt.csv` | 표 형태 요약 |
| `results/b33_improved.json` | 데이터베이스보다 작은 회로 전체 |
| `results/summary.txt` | 집계 |
| `data/npn4_classes.json`, `data/b33_classes.json` | 부류 목록 (대표원, 크기, 데이터베이스 크기) |
| `CHECK.txt` | 검증 실행 기록 |

**증명서**는 용량(파일 하나 최대 233MB) 때문에 따로 배포합니다. `aig-exact-size-4in-3in3out-certs-npn4.zip`(크기 10인 4입력 부류 4개의 k = 9 CNF와 xz 압축 DRAT 증명), `aig-exact-size-4in-3in3out-certs-b33.zip`(크기 11 부류 5개의 k = 10 증명, 개선된 2개 부류의 모든 k 증명). 이 폴더 옆에서 풀면 `certs/`가 생깁니다. 나머지 작은 증명은 넣지 않았습니다. 결과 파일에 CNF 해시가 있으므로 `code/check_results.py`로 같은 CNF를 다시 만들 수 있고, CaDiCaL로 다시 풀어 증명을 재생성할 수 있습니다.

## 다시 확인하는 법

```
python3 code/check_results.py results           # 모든 회로 시뮬레이션 + 모든 CNF 재생성·해시 비교
python3 code/check_certs.py .                   # 동봉 증명서가 검사된 파일과 같은지 확인
xz -dk certs/npn4/f1669_k9.drat.xz
drat-trim certs/npn4/f1669_k9.cnf certs/npn4/f1669_k9.drat   # s VERIFIED
```

## 참고 문헌

- Krinkin, A Simple Constructive Bound on Circuit Size Change Under Truth Table Perturbation, arXiv 2603.09379 (2026); 데이터 github.com/krinkin/bounds.
- Cirbo: A New Tool for Boolean Circuit Analysis and Synthesis, arXiv 2412.14933 (AAAI 2025); github.com/SPbSAT/cirbo.
- Simplifier: A New Tool for Boolean Circuit Simplification, arXiv 2503.19103.
- Knuth, TAOCP 4A 7.1.2; Kojevnikov–Kulikov–Yaroslavtsev, Finding efficient circuits using SAT-solvers (SAT 2009); Haaswijk 외, SAT-based exact synthesis: encodings, topology families, and parallelism (IEEE TCAD 2020).

저자 표와의 대조(`code/summarize.py`)를 다시 하려면 github.com/krinkin/bounds 의 `data/npn4_opt_aig.csv`를 `data/krinkin-bounds-data/`에 두면 됩니다.
