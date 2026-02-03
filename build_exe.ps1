# PowerShell build script for Windows: creates a single exe using PyInstaller
if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .venv\Scripts\Activate.ps1
}

# Ensure dependencies
pip install -r requirements.txt

# Install Playwright browsers (needed for TikTok extractor with playwright)
python -m playwright install chromium

# Build with PyInstaller
pyinstaller --noconfirm --clean --onefile --name downvideo main.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "Build finished. Executable is in .\dist\downvideo.exe"
} else {
    Write-Error "Build failed. Check the output above for errors."
}