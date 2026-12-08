@echo off
chcp 65001 >nul
echo ==============================================
echo           NCM Converter 打包脚本
echo ==============================================
echo.

cd /d "%~dp0"

echo [1/3] 检查并获取 FFmpeg...
python fetch_ffmpeg.py
if %errorlevel% neq 0 (
    echo 错误: FFmpeg 准备失败
    pause
    exit /b 1
)

echo.
echo [2/3] 安装依赖并打包...
python build.py
if %errorlevel% neq 0 (
    echo 错误: 打包失败
    pause
    exit /b 1
)

echo.
echo ==============================================
echo 打包完成!
echo ==============================================
echo 输出文件位于: dist\NCMConverter.exe
echo.
echo 使用说明:
echo 1. 双击 NCMConverter.exe 即可运行
echo 2. 无需安装 Python 或 ffmpeg
echo.
pause
