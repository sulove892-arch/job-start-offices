@echo off
chcp 65001 > nul
echo ========================================================
echo   올인원 잡앤스타트 프로 · 2관 [개인 맞춤형 진로(취업·창업) 지도 오피스]
echo ========================================================
if "%GEMINI_API_KEY%"=="" (
    set /p GEMINI_API_KEY="Gemini 무료 API 키를 입력하세요: "
)
python run_office.py
pause
