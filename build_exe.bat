@echo off
REM Build script for Windows: creates a single exe using PyInstaller
SETLOCAL

REM Activate virtualenv if present
if exist ".venv\Scripts\activate.bat" (
  call .venv\Scripts\activate.bat
)

REM Ensure dependencies
pip install -r requirements.txt

REM Install Playwright browsers (needed for TikTok extractor with playwright)
python -m playwright install chromium

REM Build with PyInstaller
pyinstaller --noconfirm --clean --onefile --name downvideo main.py

if %ERRORLEVEL% EQU 0 (
  echo Build finished. The executable is in dist\downvideo.exe
) else (
  echo Build failed. Check the output above for errors.
)
ENDLOCAL
