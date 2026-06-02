@echo off
echo [1/3] Installing dependencies...
pip install -r requirements.txt
pip install pyinstaller

echo [2/3] Building AirToWin executable...
pyinstaller --name AirToWin ^
    --onedir ^
    --windowed ^
    --add-data "assets;assets" ^
    src/airtowin/main.py

echo [3/3] Done.
echo Output: dist\AirToWin\
echo.
echo Next step: open installer.iss in Inno Setup and click Compile.
echo That produces dist\AirToWin-Setup.exe
pause
