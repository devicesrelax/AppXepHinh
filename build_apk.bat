@echo off
chcp 65001 >nul
echo Dang bien dich va ky so file XepHinhTuoiTho.apk ...
python android_app\build_apk.py
echo Hoan tat! File APK nam trong thu muc dist\XepHinhTuoiTho.apk
pause
