# KB Crawler 实现脚本
# 用法: .\crawl.ps1 -Url "https://example.com" -Name "optional-name"

param(
    [Parameter(Mandatory=$true)]
    [string]$Url,
    
    [string]$Name = "",
    
    [string]$KnowledgeBasePath = "C:\Users\Administrator\.openclaw\workspace\knowledge"
)

# 生成文件名
function Get-SafeFileName($url) {
    try {
        $uri = [System.Uri]$url
        $host = $uri.Host -replace '\.', '-'
        $path = $uri.PathAndQuery -replace '[\/:*?"<>|]', '-' -replace '^-', '' -replace '-+$', ''
        if ([string]::IsNullOrEmpty($path) -or $path -eq '-') {
            $path = "index"
        }
        return "$host-$path".ToLower()
    } catch {
        # 如果 URL 解析失败，使用哈希
        $hash = [System.BitConverter]::ToString(
            [System.Security.Cryptography.MD5]::Create().ComputeHash(
                [System.Text.Encoding]::UTF8.GetBytes($url)
            )
        ).Replace("-", "").Substring(0, 16)
        return "url-$hash".ToLower()
    }
}

# 提取内容摘要
function Get-Summary($content, $maxLength = 100) {
    # 移除 Markdown 标记
    $plain = $content -replace '#+ ', '' -replace '\*+', '' -replace '\[([^\]]+)\]\([^)]+\)', '$1'
    # 取前 N 个字符
    if ($plain.Length -gt $maxLength) {
        return $plain.Substring(0, $maxLength) + "..."
    }
    return $plain
}

# 提取关键词
function Get-Keywords($content) {
    # 简单关键词提取（可以改进）
    $common = @("的", "了", "是", "在", "我", "有", "和", "就", "不", "人", "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这", "那", "我们", "将", "把")
    
    # 统计词频（简单实现：按空格和标点分割）
    $words = $content -split '[\s\n\r\t，。？！；：""''（）【】《》]' | Where-Object { 
        $_.Length -gt 1 -and $_ -notmatch '^\d+$' -and $common -notcontains $_ 
    }
    
    $topWords = $words | Group-Object | Sort-Object Count -Descending | Select-Object -First 5
    return ($topWords | ForEach-Object { $_.Name }) -join ", "
}

# 主流程
Write-Host "🕷️ KB Crawler - 开始爬取..." -ForegroundColor Cyan
Write-Host "URL: $Url" -ForegroundColor Gray

# 确定文件名
if ([string]::IsNullOrEmpty($Name)) {
    $fileName = Get-SafeFileName $Url
} else {
    $fileName = $Name -replace '\s+', '-' -replace '[^a-zA-Z0-9\-]', ''
}

$outputPath = "$KnowledgeBasePath\raw\websites\$fileName.md"

Write-Host "目标文件: $outputPath" -ForegroundColor Gray

# 检查文件是否已存在
if (Test-Path $outputPath) {
    Write-Host "⚠️ 文件已存在: $outputPath" -ForegroundColor Yellow
    $timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $fileName = "$fileName-$timestamp"
    $outputPath = "$KnowledgeBasePath\raw\websites\$fileName.md"
    Write-Host "将保存为新版本: $fileName" -ForegroundColor Yellow
}

# 注意：实际爬取需要使用 web_fetch 工具
# 这个脚本由 OpenClaw 调用，实际爬取逻辑在 AGENTS.md 中定义

Write-Host "" -ForegroundColor Green
Write-Host "✅ 准备完成" -ForegroundColor Green
Write-Host "文件名: $fileName.md" -ForegroundColor White
Write-Host "请使用 OpenClaw 的 web_fetch 工具获取内容并保存" -ForegroundColor Gray
