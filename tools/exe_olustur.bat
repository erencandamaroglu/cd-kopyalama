@echo off
chcp 65001 >nul
title CD Kopyalayici - exe olustur
rem Tek dosyalik, konsolsuz tasinabilir exe uretir: dist\CDKopyalayici.exe
rem Gecici derleme dosyalari %TEMP%\cdk-derleme altina yazilir (ag diskinde yavas oldugu icin).
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Python ortami bulunamadi. Once kurulum.bat dosyasini calistirin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements-derleme.txt
if errorlevel 1 goto hata
set "KOK=%CD%"
set "IS=%TEMP%\cdk-derleme"
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name CDKopyalayici ^
  --icon "%KOK%\varliklar\ikon.ico" ^
  --add-data "%KOK%\varliklar\ikon.ico;varliklar" ^
  --distpath "%KOK%\dist" --workpath "%IS%\build" --specpath "%IS%" ^
  "%KOK%\main.py"
if errorlevel 1 goto hata
rmdir /s /q "%IS%" 2>nul
echo.
echo Hazir: %KOK%\dist\CDKopyalayici.exe
if not "%1"=="/sessiz" pause
exit /b 0
:hata
echo exe olusturulamadi. Yukaridaki hata mesajini kontrol edin.
if not "%1"=="/sessiz" pause
exit /b 1
