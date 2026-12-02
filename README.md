# 올인원 잡앤스타트 프로 · 4대 AI Agent Office 통합 패키지

외부 채용 API 승인 대기나 호출 제한 없이, 센터 보유 엑셀(CSV) 데이터와 Gemini 무료 API만으로 즉시 운영 가능한 4가지 실무형 Agent Office입니다.

## 폴더 구성
1. `office1_resume_clinic/` : 구직자 서류 패키지 자동 첨삭 및 센터 추천 구인처 역량 매핑 오피스
2. `office2_career_roadmap/` : 진로 방향이 모호한 내담자를 위한 개인 맞춤형 취업·창업 진로 지도 오피스
3. `office3_startup_growth/` : 창업부스 입주기업 성장 지표 진단 + 동종업계 성공 비결 벤치마킹 & 시장조사 피드백 오피스
4. `office4_survey_analytics/` : 특강 및 교육 프로그램 설문조사 통합 분석 및 차기 운영 개선안 오피스

## 공통 실행 방법
1. 각 오피스 폴더의 `agents.json`을 Cubicle에 연결합니다.
2. 터미널(PowerShell)에서 API 키를 설정한 뒤 원하는 오피스 폴더로 이동해 `python run_office.py`를 실행합니다.
   - `$env:GEMINI_API_KEY="발급받은_API_키"`
   - `python run_office.py` (또는 `run.bat` 더블클릭)
3. 모든 출력 CSV는 엑셀 글깨짐 방지를 위해 `UTF-8-SIG`로 저장되며, 모든 보고서는 개인 성명 없이 익명 식별코드로 발행됩니다.
