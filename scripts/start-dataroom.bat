@echo off
chcp 65001 >nul
title DataRoom 启动器
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
  echo 未找到 docker 命令，请确认 Docker Desktop 已安装。
  pause
  exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
  echo 正在启动 Docker Desktop，请稍候...
  start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  for /l %%i in (1,1,60) do (
    timeout /t 5 /nobreak >nul
    docker info >nul 2>&1 && goto docker_ready
  )
  echo Docker 启动超时，请手动打开 Docker Desktop 后重试。
  pause
  exit /b 1
)

:docker_ready
echo 正在启动 DataRoom...
docker start dataease-mysql >nul 2>&1
docker start dataroom >nul 2>&1

rem 等待容器内文件就绪后应用前端补丁
for /l %%i in (1,1,30) do (
  docker exec dataroom sh -c "test -f /app/dataRoom/ui/index.html" >nul 2>&1 && goto apply_patch
  timeout /t 2 /nobreak >nul
)

:apply_patch
for %%f in ("%~dp0..\patches\ui\*.js") do (
  docker cp "%%~ff" "dataroom:/app/dataRoom/ui/static/js/%%~nxf" >nul 2>&1
)

echo.
echo DataRoom 已启动: http://127.0.0.1:8081/dataroom/index.html
echo BTC 量化看板: http://127.0.0.1:8081/dataroom/index.html#/big-screen/preview?code=btc_quant^&isVisit=true
echo.
start "" "http://127.0.0.1:8081/dataroom/index.html#/big-screen/preview?code=btc_quant^&isVisit=true"
pause