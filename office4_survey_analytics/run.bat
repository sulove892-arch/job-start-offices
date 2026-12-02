@echo off
chcp 65001 > nul
echo ========================================================
echo   올인원 잡앤스타트 프로 · 4관 [특강·교육 설문조사 통합 분석 & 개선안 오피스]
echo ========================================================
if "%GEMINI_API_KEY%"=="" (
    set /p GEMINI_API_KEY="Gemini 무료 API 키를 입력하세요: "
)
python run_office.py
pause
