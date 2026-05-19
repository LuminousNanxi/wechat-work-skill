#!/usr/bin/env python3
"""
HTML 清理工具 - 移除可能导致跳转的 JavaScript 代码
"""

import re


def clean_html_content(html):
    """
    彻底清理 HTML 中的跳转代码，确保 HTML 可安全双击打开

    金蝶社区 HTML 包含以下可能导致跳转的代码：
    - window.location = "/error/notSupportedBrowser" - 浏览器检测跳转
    - location.href = "xxx" - 页面重定向
    - <meta http-equiv="refresh"> - 自动刷新

    Args:
        html: 原始 HTML 字符串

    Returns:
        清理后的 HTML 字符串
    """
    if not html:
        return html

    # 1. 移除所有 <script>...</script> 标签及其内容
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)

    # 2. 移除所有 onXXX 事件处理器
    html = re.sub(r'\son\w+="[^"]*"', '', html, flags=re.IGNORECASE)
    html = re.sub(r"\son\w+='[^']*'", '', html, flags=re.IGNORECASE)

    # 3. 移除 javascript: 伪协议
    html = re.sub(r'href="javascript:[^"]*"', 'href="#"', html, flags=re.IGNORECASE)
    html = re.sub(r"href='javascript:[^']*'", 'href="#"', html, flags=re.IGNORECASE)

    # 4. 移除可能的重定向 meta 标签
    html = re.sub(r'<meta[^>]*http-equiv=["\']refresh["\'][^>]*>', '', html, flags=re.IGNORECASE)

    # 5. 移除其他可能的跳转代码
    # window.location 赋值
    html = re.sub(r'window\.location\s*=\s*["\'][^"\']*["\']', '', html, flags=re.IGNORECASE)
    # location.href 赋值
    html = re.sub(r'location\.href\s*=\s*["\'][^"\']*["\']', '', html, flags=re.IGNORECASE)
    # location.replace
    html = re.sub(r'location\.replace\s*\([^)]+\)', '', html, flags=re.IGNORECASE)

    return html


def strip_html_tags(html):
    """
    去除 HTML 标签，提取纯文本

    Args:
        html: HTML 字符串

    Returns:
        纯文本字符串
    """
    if not html:
        return ''

    text = html
    # 移除 script 和 style
    text = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', text, flags=re.IGNORECASE)

    # 转换换行标签
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<p[^>]*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</p>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<div[^>]*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</div>', '\n', text, flags=re.IGNORECASE)

    # 移除所有标签
    text = re.sub(r'<[^>]+>', '', text)

    # 解码 HTML 实体
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    text = text.replace('&mdash;', '—')
    text = text.replace('&ndash;', '–')
    text = text.replace('&hellip;', '…')

    # 规范化空白
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)

    return text.strip()


def safe_filename(name, max_len=50):
    """
    生成安全的文件名

    Args:
        name: 原始名称
        max_len: 最大长度

    Returns:
        安全的文件名
    """
    if not name:
        return 'unnamed'

    # 替换非法字符
    safe = re.sub(r'[^\w\-\.]', '_', name)
    safe = safe.strip('_')

    # 限制长度
    if len(safe) > max_len:
        safe = safe[:max_len]

    return safe or 'unnamed'


if __name__ == '__main__':
    # 测试
    test_html = '''
    <html>
    <head>
        <meta http-equiv="refresh" content="0;url=/error">
        <script>window.location = "/error/notSupportedBrowser";</script>
    </head>
    <body onload="alert('test')">
        <p>Hello &amp; World!</p>
        <a href="javascript:void(0)">Click</a>
    </body>
    </html>
    '''

    cleaned = clean_html_content(test_html)
    print("清理后的 HTML:")
    print(cleaned)
    print()

    text = strip_html_tags(test_html)
    print("提取的文本:")
    print(text)
