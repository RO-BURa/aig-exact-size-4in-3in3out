# code/
- aig_enc.py: 단일 출력 인코더 (n입력, 정확히 k개 게이트), solve.py: 한 함수 풀이
- aig_enc_multi.py: 다중 출력 인코더
- npn4.py: 4입력 NPN 부류 222개 (data/npn4_classes.json)
- table.py: 4입력 부류 전부 풀이 + DRAT 검사 (results/table*.jsonl)
- b33_classes.py: Cirbo AIG 데이터베이스 해독, 3입력 3출력 부류 계산 (data/b33_classes.json)
- b33_run.py: 3입력 3출력 부류 풀이 + DRAT 검사 (results/b33_*.jsonl)
- check_results.py, check_certs.py, summarize.py: 검사와 집계
환경 변수 CADICAL, DRATTRIM, WORK 로 실행 파일과 작업 폴더를 지정 (기본값 /tmp/w/...).
