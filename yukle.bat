@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   @futurity_ai - Yeni Fotograflari Yukle
echo ============================================
echo.
git pull --rebase
git add inbox/
git diff --cached --quiet
if %errorlevel% equ 0 (
    echo Yeni fotograf bulunamadi. Fotograflari "inbox" klasorune atip tekrar dene!
    pause
    exit /b 0
)
git commit -m "Add new photos to inbox"
git push
echo.
echo TAMAMLANDI! Fotograflar bulut kuyruguna yuklendi.
echo Laptop kapaliyken bile gunde 3 kez (12:00, 17:00, 22:00) otomatik paylasilacak.
echo.
pause
