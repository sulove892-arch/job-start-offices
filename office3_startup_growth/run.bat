@echo off
chcp 65001 > nul
echo ========================================================
echo   올인원 잡앤스타트 프로 · 3관 [창업부스 입주기업 성장 지표 & 벤치마킹 오피스]
echo ========================================================
if "%GEMINI_API_KEY%"=="" (
    set /p GEMINI_API_KEY="Gemini 무료 API 키를 입력하세요: "
)
python run_office.py
pause
