@echo off
chcp 65001 >nul
title Bot Qayta Ishga Tushirilmoqda...
color 0E

echo ==========================================
echo  BOT TO'XTATILMOQDA...
echo ==========================================
echo.

:: Barcha Python jarayonlarini to'xtatish (bot)
taskkill /F /IM python.exe /T 2>nul
if %errorlevel% == 0 (
    echo [OK] Bot to'xtatildi.
) else (
    echo [!] Bot allaqachon to'xtatilgan yoki topilmadi.
)

echo.
timeout /t 2 /nobreak >nul

echo ==========================================
echo  BOT QAYTA ISHGA TUSHMOQDA...
echo ==========================================
echo.
echo Yangi funksiyalar:
echo  ✓ Akt sverka - barcha firmalar sahifalab korinadi
echo  ✓ Backup tiklash - avval eski malumotlar tozalanadi
echo  ✓ Barchasini ochirish - to'liq tozalash
echo.
echo To'xtatish uchun: Ctrl+C
echo.

:start_bot
python bot.py
echo.
echo [!] Bot to'xtadi. 5 soniyadan keyin qayta ishga tushadi...
timeout /t 5 /nobreak >nul
goto start_bot
