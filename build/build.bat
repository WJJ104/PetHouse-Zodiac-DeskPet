@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
echo ================================================
echo   打卡小宠屋 一键构建（Windows 10 及以上）
echo ================================================

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未找到 python，请安装 Python 3.10-3.13 并勾选 Add to PATH
    goto :fail
)

echo [1/5] 安装依赖...
python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/ --timeout 30 --retries 2
if errorlevel 1 goto :fail

echo [2/5] 生成图标、提示音与形象预览...
python tools\gen_assets.py
if errorlevel 1 goto :fail
python tools\gen_preview.py
if errorlevel 1 goto :fail

echo [3/5] PyInstaller 打包...
python -m PyInstaller --noconfirm --clean build\pethouse.spec
if errorlevel 1 goto :fail
echo      绿色版已就绪：dist\PetHouse\PetHouse.exe

echo [4/5] 制作便携 zip...
if exist release\PetHouse_Portable.zip del /q release\PetHouse_Portable.zip
if not exist release mkdir release
powershell -NoProfile -Command "if (Test-Path 'dist\PetHouse') { Compress-Archive -Path 'dist\PetHouse\*' -DestinationPath 'release\PetHouse_Portable.zip' -Force }"

echo [5/5] 查找 Inno Setup 6 编译器...
set "ISCC="
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "C:\Program Files (x86)\Inno Setup 6\ISCC.exe") do (
    if exist %%~P set "ISCC=%%~P"
)
if defined ISCC (
    echo      使用 %ISCC%
    "%ISCC%" build\installer.iss
    if errorlevel 1 goto :fail
    echo      安装包已生成：release\PetHouse_Setup_1.0.0.exe
) else (
    echo      未检测到 Inno Setup 6，改用内置自解压安装器生成器...
    python build\make_installer.py
    if errorlevel 1 goto :fail
    echo      安装包已生成：release\PetHouse_Setup_1.0.0.exe
)

echo ================================================
echo   构建完成！产物位于 dist\ 与 release\
echo ================================================
goto :end

:fail
echo [失败] 构建中断，请查看上方错误信息。
exit /b 1

:end
endlocal
