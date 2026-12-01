@echo off
chcp 65001 >nul
echo Dang dong goi XepHinhTuoiTho.exe ...
python -m PyInstaller --noconfirm --onefile --windowed --name "XepHinhTuoiTho" --add-data "assets;assets" main.py
echo Hoan tat! File exe nam trong thu muc dist\XepHinhTuoiTho.exe
pause
