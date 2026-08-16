@echo off
rem 构建 Windows 可执行文件（产物：dist\CompareText\CompareText.exe）
setlocal
cd /d "%~dp0"

if not exist ".deps\PyInstaller" (
    echo [1/3] 安装依赖与 PyInstaller ...
    python -m pip install --disable-pip-version-check --target .deps -r requirements.txt
)

echo [2/3] 清理旧产物 ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/3] 构建 exe ...
set PYTHONPATH=%CD%\.deps
python -m PyInstaller --noconfirm --clean --windowed --name CompareText --icon assets\icon.ico run.py

echo.
echo 完成：dist\CompareText\CompareText.exe
endlocal
