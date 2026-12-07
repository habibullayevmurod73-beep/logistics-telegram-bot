@echo off
chcp 65001 >nul
title Didox Bot
color 0A

echo ==========================================
echo    DIDOX BOT - AVTOMATIK O'RNATISH
echo ==========================================
echo.

:: Python tekshirish
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [XATOLIK] Python o'rnatilmagan!
    echo python-3.12.3-amd64.exe faylni o'rnating
    echo MUHIM: "Add Python to PATH" ni belgilang!
    pause
    exit /b
)

echo [OK] Python topildi
python --version
echo.

:: Kutubxonalar allaqachon o'rnatilganmi tekshirish
python -c "import aiogram" >nul 2>&1
if %errorlevel% neq 0 (
    echo [*] Birinchi marta - kutubxonalar o'rnatilmoqda...
    echo.

    :: Pip yangilash
    python -m pip install --upgrade pip --quiet 2>nul

    :: Offline o'rnatish (wheels papkasidan, dependency tekshiruvisiz)
    if exist "wheels" (
        echo [*] Tayyor paketlardan o'rnatilmoqda...
        pip install --no-index --find-links=wheels --no-deps wheels\aiohttp-3.9.5-cp312-cp312-win_amd64.whl --quiet 2>nul
        for %%f in (wheels\*.whl) do (
            pip install --no-index --find-links=wheels --no-deps "%%f" --quiet 2>nul
        )
        echo [OK] Barcha kutubxonalar o'rnatildi!
    ) else (
        echo [!] wheels papkasi topilmadi, internetdan o'rnatilmoqda...
        pip install -r requirements.txt --quiet
        if %errorlevel% neq 0 (
            echo [XATOLIK] Kutubxonalar o'rnatishda xatolik!
            pause
            exit /b
        )
        echo [OK] Barcha kutubxonalar o'rnatildi!
    )
) else (
    echo [OK] Kutubxonalar allaqachon o'rnatilgan
)
echo.

:: Botni ishga tushirish
echo ==========================================
echo    BOT ISHGA TUSHMOQDA...
echo ==========================================
echo.
echo To'xtatish uchun: Ctrl+C
echo.

:start_bot
python bot.py
echo.
echo [!] Bot to'xtadi. 5 soniyadan keyin qayta ishga tushadi...
timeout /t 5 /nobreak >nul
goto start_bot
