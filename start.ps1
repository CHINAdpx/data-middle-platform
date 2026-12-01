# 数据分类平台 · 一键启动脚本
# 功能：检查依赖 -> 检查/启动容器 -> 启动后端 -> 启动前端 -> 打开浏览器

$ErrorActionPreference = "Stop"
$ProjectRoot = "E:\work_room_ai\spaces\2026_11_30_18-48-25\data-middle-platform"
$BackendDir  = "$ProjectRoot\backend"
$FrontendDir = "$ProjectRoot\frontend"
$Python      = "C:\Users\29579\.workbuddy\binaries\python\envs\default\Scripts\python.exe"

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  数据分类平台 · 一键启动" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

# ---- 0. 前置检查 ----
if (-not (Test-Path $Python)) {
    Write-Host "[错误] 找不到 Python 环境: $Python" -ForegroundColor Red
    Write-Host "请确认 envs/default 环境存在" -ForegroundColor Red
    Read-Host "按回车退出"
    exit 1
}

# ---- 1. 依赖检查 ----
Write-Host "[1/5] 检查后端依赖..." -ForegroundColor Yellow
$missing = @()
$deps = @("fastapi","uvicorn","sqlalchemy","pymysql","pydantic","pydantic_settings","dotenv","multipart","bcrypt","jose","qdrant_client","httpx")
foreach ($d in $deps) {
    & $Python -c "import $d" 2>$null
    if ($LASTEXITCODE -ne 0) { $missing += $d }
}
if ($missing.Count -gt 0) {
    Write-Host "[警告] 缺少依赖: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "正在安装..." -ForegroundColor Yellow
    & $Python -m pip install $missing -i https://pypi.org/simple
} else {
    Write-Host "  依赖齐全" -ForegroundColor Green
}

# ---- 2. 容器检查 ----
Write-Host "[2/5] 检查数据库容器..." -ForegroundColor Yellow
$mysqlUp = docker ps --format "{{.Names}}" 2>$null | Select-String "dmp-mysql"
$qdrantUp = docker ps --format "{{.Names}}" 2>$null | Select-String "dmp-qdrant"

if (-not $mysqlUp) {
    Write-Host "  启动 MySQL/Qdrant 容器..." -ForegroundColor Yellow
    Set-Location $ProjectRoot
    docker compose up -d 2>&1 | Out-Null
    Start-Sleep -Seconds 3
    Write-Host "  容器已启动" -ForegroundColor Green
} else {
    Write-Host "  容器已运行 (MySQL + Qdrant)" -ForegroundColor Green
}

# ---- 3. 启动后端 ----
Write-Host "[3/5] 启动后端 (端口 8000)..." -ForegroundColor Yellow
$backendRunning = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($backendRunning) {
    Write-Host "  后端已在运行，跳过" -ForegroundColor Green
} else {
    $backendProc = Start-Process -FilePath $Python -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory $BackendDir -WindowStyle Minimized -PassThru
    Write-Host "  后端已启动 (PID $($backendProc.Id))" -ForegroundColor Green
}

# ---- 4. 启动前端 ----
Write-Host "[4/5] 启动前端 (端口 5173)..." -ForegroundColor Yellow
$frontendRunning = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if ($frontendRunning) {
    Write-Host "  前端已在运行，跳过" -ForegroundColor Green
} else {
    $frontendProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c","npm run dev" -WorkingDirectory $FrontendDir -WindowStyle Minimized -PassThru
    Write-Host "  前端已启动" -ForegroundColor Green
}

# ---- 5. 等待并打开浏览器 ----
Write-Host "[5/5] 等待服务就绪..." -ForegroundColor Yellow
$ready = $false
foreach ($i in 1..15) {
    Start-Sleep -Seconds 1
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:5173" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) { $ready = $true; break }
    } catch {}
}
if ($ready) {
    Write-Host "  服务就绪，打开浏览器..." -ForegroundColor Green
    Start-Process "http://localhost:5173"
} else {
    Write-Host "  前端可能仍在编译，请稍后手动访问 http://localhost:5173" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  启动完成！访问地址: http://localhost:5173" -ForegroundColor Green
Write-Host "  默认账号: admin / admin123456" -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "按任意键关闭此窗口（服务会继续在后台运行）..." -ForegroundColor DarkGray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
