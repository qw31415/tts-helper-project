@echo off
echo 正在打包 TTS 客户端为 EXE...

pip install pyinstaller

pyinstaller --onefile ^
    --windowed ^
    --icon=NONE ^
    --name="TTS辅助背诵工具" ^
    --add-data="README.md;." ^
    tts_client.py

echo.
echo 打包完成！可执行文件位于 dist 文件夹
pause
