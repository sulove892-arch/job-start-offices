@echo off
chcp 65001 > nul
echo ========================================================
echo   올인원 잡앤스타트 프로 · 1관 [구직자 서류 첨삭 & 역량 매핑 오피스]
echo ========================================================
if "%GEMINI_API_KEY%"=="" (
    set /p GEMINI_API_KEY="Gemini 무료 API 키를 입력하세요: "
)
python run_office.py
pause
