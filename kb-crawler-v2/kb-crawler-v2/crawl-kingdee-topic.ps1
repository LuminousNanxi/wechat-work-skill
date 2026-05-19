# KB Crawler V2 - 金蝶专题批量爬取
# 封装脚本，简化使用

param(
    [Parameter(Mandatory=$true)]
    [string]$TopicId,
    
    [Parameter(Mandatory=$true)]
    [string]$TopicName,
    
    [string]$OutputDir,
    
    [int]$Delay = 2000,
    
    [switch]$Headless,
    
    [int]$MaxArticles = 0,
    
    [switch]$Interactive,
    
    [switch]$CheckDeps
)

$ErrorActionPreference = "Stop"

# 颜色输出
function Write-Color($Text, $Color = "White") {
    Write-Host $Text -ForegroundColor $Color
}

Write-Color @"
╔══════════════════════════════════════════════════╗
║     KB Crawler V2 - 金蝶专题批量爬取工具         ║
╚══════════════════════════════════════════════════╝
"@ "Cyan"

# 检查Python
Write-Color "`n🔍 检查环境..." "Yellow"

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
}

if (-not $pythonCmd) {
    Write-Color "❌ 未找到Python，请先安装Python 3.8+" "Red"
    exit 1
}

$pythonVersion = & $pythonCmd.Source --version 2>&1
Write-Color "✅ Python: $pythonVersion" "Green"

# 检查依赖
if ($CheckDeps) {
    Write-Color "`n📦 检查依赖..." "Yellow"
    
    # 检查pip
    try {
        & $pythonCmd.Source -m pip --version | Out-Null
        Write-Color "✅ pip 已安装" "Green"
    } catch {
        Write-Color "❌ pip 未安装，尝试安装..." "Red"
        # 尝试安装pip
        try {
            Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile "$env:TEMP\get-pip.py"
            & $pythonCmd.Source "$env:TEMP\get-pip.py"
        } catch {
            Write-Color "❌ pip安装失败，请手动安装" "Red"
            exit 1
        }
    }
    
    # 检查并安装依赖
    $deps = @("playwright", "beautifulsoup4", "requests")
    foreach ($dep in $deps) {
        try {
            & $pythonCmd.Source -m pip show $dep | Out-Null
            Write-Color "✅ $dep 已安装" "Green"
        } catch {
            Write-Color "📥 安装 $dep..." "Yellow"
            & $pythonCmd.Source -m pip install $dep
        }
    }
    
    # 检查浏览器
    Write-Color "`n🌐 检查Playwright浏览器..." "Yellow"
    try {
        $browserCheck = & $pythonCmd.Source -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); p.chromium.launch(); p.stop(); print('OK')" 2>&1
        if ($browserCheck -eq "OK") {
            Write-Color "✅ Chromium 已安装" "Green"
        } else {
            throw "Browser not found"
        }
    } catch {
        Write-Color "📥 安装 Chromium 浏览器..." "Yellow"
        & $pythonCmd.Source -m playwright install chromium
    }
    
    Write-Color "`n✅ 环境检查完成！" "Green"
    return
}

# 构建参数
$scriptPath = Join-Path $PSScriptRoot "crawl_kingdee_topic.py"
$arguments = @(
    $scriptPath,
    "--topic-id", $TopicId,
    "--topic-name", $TopicName,
    "--delay", $Delay
)

if ($OutputDir) {
    $arguments += "--output-dir"
    $arguments += $OutputDir
}

if ($Headless) {
    $arguments += "--headless"
}

if ($MaxArticles -gt 0) {
    $arguments += "--max-articles"
    $arguments += $MaxArticles
}

if ($Interactive) {
    $arguments += "--interactive"
}

# 显示配置
Write-Color "`n📋 爬取配置:" "Cyan"
Write-Color "   专题ID: $TopicId" "White"
Write-Color "   专题名: $TopicName" "White"
Write-Color "   延迟: ${Delay}ms" "White"
Write-Color "   无头模式: $Headless" "White"
if ($MaxArticles -gt 0) {
    Write-Color "   最大数量: $MaxArticles" "White"
}
Write-Color ""

# 确认
if (-not $Interactive) {
    $confirm = Read-Host "确认开始爬取? (Y/n)"
    if ($confirm -and $confirm -notmatch "^[Yy]$") {
        Write-Color "已取消" "Yellow"
        exit 0
    }
}

# 执行爬取
Write-Color "🚀 开始爬取...`n" "Green"
& $pythonCmd.Source @arguments

# 输出结果
Write-Color "`n✅ 爬取完成！" "Green"
