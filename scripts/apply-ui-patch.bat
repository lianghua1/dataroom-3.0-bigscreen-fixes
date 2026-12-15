@echo off
chcp 65001 >nul
setlocal
set "CONTAINER=dataroom"

docker inspect %CONTAINER% >nul 2>&1
if errorlevel 1 (
  echo 容器 %CONTAINER% 不存在，请先启动 DataRoom。
  pause
  exit /b 1
)

for %%f in ("%~dp0..\patches\ui\*.js") do (
  docker cp "%%~ff" "%CONTAINER%:/app/dataRoom/ui/static/js/%%~nxf" >nul
  echo 已应用 %%~nxf
)

echo.
echo 前端补丁应用完成，请在浏览器按 Ctrl+F5 强制刷新。
pause