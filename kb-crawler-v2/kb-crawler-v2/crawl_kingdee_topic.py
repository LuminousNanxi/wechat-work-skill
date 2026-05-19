#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
金蝶云社区专题批量爬取脚本
支持动态加载、登录态保持、断点续传
"""

import asyncio
import json
import os
import sys
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse
from datetime import datetime

from playwright.async_api import async_playwright, Page, Browser
from bs4 import BeautifulSoup


class KingdeeTopicCrawler:
    """金蝶专题爬取器"""
    
    BASE_URL = "https://vip.kingdee.com"
    
    def __init__(self, topic_id: str, topic_name: str, output_dir: str = None, 
                 delay: int = 2000, headless: bool = False, max_articles: int = 0):
        self.topic_id = topic_id
        self.topic_name = topic_name
        self.delay = delay / 1000  # 转换为秒
        self.headless = headless
        self.max_articles = max_articles
        
        # 设置输出目录
        if output_dir is None:
            output_dir = Path(__file__).parent.parent.parent / "knowledge" / "raw" / "websites" / topic_name
        else:
            output_dir = Path(output_dir)
        
        self.output_dir = Path(output_dir)
        self.articles_dir = self.output_dir / "articles"
        self.markdown_dir = self.output_dir / "markdown"
        self.progress_file = self.output_dir / "progress.json"
        self.failed_file = self.output_dir / "failed.txt"
        
        # 确保目录存在
        self.articles_dir.mkdir(parents=True, exist_ok=True)
        self.markdown_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载进度
        self.progress = self._load_progress()
        self.failed_urls = self._load_failed()
        
        self.browser: Browser = None
        self.page: Page = None
    
    def _load_progress(self) -> dict:
        """加载爬取进度"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"completed": [], "total": 0, "last_update": None}
    
    def _save_progress(self):
        """保存爬取进度"""
        self.progress["last_update"] = datetime.now().isoformat()
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)
    
    def _load_failed(self) -> list:
        """加载失败的URL列表"""
        if self.failed_file.exists():
            with open(self.failed_file, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f if line.strip()]
        return []
    
    def _save_failed(self):
        """保存失败的URL"""
        with open(self.failed_file, 'w', encoding='utf-8') as f:
            for url in self.failed_urls:
                f.write(f"{url}\n")
    
    async def init_browser(self):
        """初始化浏览器"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        self.page = await context.new_page()
        
        # 访问首页建立会话
        print("🌐 正在初始化浏览器会话...")
        await self.page.goto(self.BASE_URL, wait_until='networkidle')
        await asyncio.sleep(1)
        print("✅ 浏览器初始化完成")
    
    async def get_article_links(self) -> list:
        """获取专题下所有文章链接"""
        topic_url = f"{self.BASE_URL}/knowledge/specialDetail/{self.topic_id}"
        print(f"\n📖 正在获取专题文章列表: {topic_url}")
        
        await self.page.goto(topic_url, wait_until='networkidle')
        await asyncio.sleep(2)
        
        # 等待内容加载
        try:
            await self.page.wait_for_load_state('networkidle', timeout=10000)
        except:
            pass
        
        # 滚动页面加载更多内容
        print("⬇️  滚动页面加载内容...")
        for _ in range(5):
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)
        
        # 提取文章链接
        article_links = await self.page.evaluate('''() => {
            const links = [];
            // 尝试多种选择器
            const selectors = [
                '.knowledge-item a',
                '.knowledge-list-item a',
                '.article-item a',
                '[class*="knowledge"] a[href*="/knowledge/"]',
                'a[href*="/knowledge/"]:not([href*="specialDetail"])'
            ];
            
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach(a => {
                    const href = a.href;
                    const title = a.textContent.trim();
                    if (href && href.includes('/knowledge/') && 
                        !href.includes('specialDetail') && 
                        !href.includes('atlas') &&
                        title && title.length > 2) {
                        // 提取文章ID
                        const match = href.match(/knowledge\/(\d+)/);
                        if (match) {
                            links.push({
                                id: match[1],
                                title: title,
                                url: href
                            });
                        }
                    }
                });
            });
            
            // 去重
            const unique = [];
            const seen = new Set();
            links.forEach(item => {
                if (!seen.has(item.id)) {
                    seen.add(item.id);
                    unique.push(item);
                }
            });
            
            return unique;
        }''')
        
        print(f"📊 找到 {len(article_links)} 篇文章")
        
        if len(article_links) == 0:
            print("⚠️  未找到文章，可能需要登录或页面结构已变更")
        
        return article_links
    
    async def fetch_article(self, article: dict) -> bool:
        """爬取单篇文章"""
        article_id = article['id']
        title = article['title']
        url = article['url']
        
        # 检查是否已爬取
        if article_id in self.progress["completed"]:
            print(f"⏭️  跳过(已爬取): {title[:40]}...")
            return True
        
        print(f"\n📄 正在爬取: {title[:50]}...")
        print(f"   URL: {url}")
        
        try:
            # 访问文章页
            await self.page.goto(url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(self.delay)
            
            # 等待内容加载
            content_selectors = [
                '.knowledge-detail-content',
                '.article-content',
                '.content-detail',
                '.knowledge-content',
                '[class*="content"]'
            ]
            
            content_found = False
            for selector in content_selectors:
                try:
                    await self.page.wait_for_selector(selector, timeout=5000)
                    content_found = True
                    break
                except:
                    continue
            
            if not content_found:
                print(f"⚠️  警告: 未找到内容区域，尝试直接提取")
            
            # 获取页面HTML
            html_content = await self.page.content()
            
            # 解析内容
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 提取标题
            title_elem = (soup.find('h1') or 
                         soup.find(class_=lambda x: x and 'title' in x.lower()) or
                         soup.find('title'))
            article_title = title_elem.get_text(strip=True) if title_elem else title
            
            # 提取正文
            content_elem = None
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    break
            
            if not content_elem:
                content_elem = soup.find('main') or soup.find('article') or soup.find('body')
            
            # 清理正文
            if content_elem:
                # 移除脚本和样式
                for script in content_elem.find_all(['script', 'style', 'nav', 'header', 'footer']):
                    script.decompose()
                
                text_content = content_elem.get_text(separator='\n', strip=True)
            else:
                text_content = "无法提取内容"
            
            # 生成文件名
            safe_title = "".join(c if c.isalnum() or c in '-_' else '_' for c in article_title[:50])
            html_filename = f"{safe_title}_{article_id}.html"
            md_filename = f"{safe_title}_{article_id}.md"
            
            # 保存HTML
            html_path = self.articles_dir / html_filename
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            # 生成并保存Markdown
            md_content = self._generate_markdown(article_title, url, text_content, soup)
            md_path = self.markdown_dir / md_filename
            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(md_content)
            
            # 更新进度
            self.progress["completed"].append(article_id)
            self._save_progress()
            
            print(f"✅ 已保存: {md_filename}")
            return True
            
        except Exception as e:
            print(f"❌ 爬取失败: {str(e)}")
            if url not in self.failed_urls:
                self.failed_urls.append(url)
                self._save_failed()
            return False
    
    def _generate_markdown(self, title: str, url: str, content: str, soup: BeautifulSoup) -> str:
        """生成Markdown格式内容"""
        md = f"# {title}\n\n"
        md += f"**来源**: [{url}]({url})\n\n"
        md += f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        md += "---\n\n"
        
        # 尝试提取结构化内容
        content_elem = (soup.find(class_=lambda x: x and 'content' in x.lower()) or
                       soup.find('article') or soup.find('main'))
        
        if content_elem:
            # 提取图片
            for img in content_elem.find_all('img'):
                src = img.get('src', '')
                if src:
                    md += f"\n![image]({src})\n"
            
            # 提取标题和段落
            for elem in content_elem.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'li', 'pre']):
                text = elem.get_text(strip=True)
                if not text:
                    continue
                
                if elem.name == 'h1':
                    md += f"\n# {text}\n\n"
                elif elem.name == 'h2':
                    md += f"\n## {text}\n\n"
                elif elem.name == 'h3':
                    md += f"\n### {text}\n\n"
                elif elem.name == 'h4':
                    md += f"\n#### {text}\n\n"
                elif elem.name == 'li':
                    md += f"- {text}\n"
                elif elem.name == 'pre':
                    code = elem.get_text(strip=True)
                    md += f"\n```\n{code}\n```\n\n"
                else:
                    md += f"{text}\n\n"
        else:
            #  fallback：直接使用提取的文本
            md += content
        
        return md
    
    async def crawl(self, interactive: bool = False):
        """执行爬取"""
        try:
            await self.init_browser()
            
            # 如果需要交互式登录
            if interactive:
                print("\n🔐 请在浏览器中登录金蝶云社区...")
                print("登录完成后按 Enter 继续...")
                input()
            
            # 获取文章列表
            articles = await self.get_article_links()
            
            if not articles:
                print("❌ 未获取到文章列表，退出")
                return
            
            # 限制数量
            if self.max_articles > 0:
                articles = articles[:self.max_articles]
            
            self.progress["total"] = len(articles)
            self._save_progress()
            
            print(f"\n🚀 开始爬取，共 {len(articles)} 篇文章")
            print(f"   已爬取: {len(self.progress['completed'])}")
            print(f"   待爬取: {len(articles) - len(self.progress['completed'])}\n")
            
            # 爬取每篇文章
            success = 0
            failed = 0
            skipped = 0
            
            for i, article in enumerate(articles, 1):
                print(f"\n[{i}/{len(articles)}] ", end='')
                
                if article['id'] in self.progress['completed']:
                    skipped += 1
                    continue
                
                if await self.fetch_article(article):
                    success += 1
                else:
                    failed += 1
                
                # 显示进度
                if i % 10 == 0:
                    print(f"\n📊 进度: {i}/{len(articles)} | 成功:{success} 失败:{failed} 跳过:{skipped}")
            
            # 输出统计
            print("\n" + "="*50)
            print("📊 爬取完成统计")
            print("="*50)
            print(f"总计: {len(articles)}")
            print(f"✅ 成功: {success}")
            print(f"❌ 失败: {failed}")
            print(f"⏭️  跳过: {skipped}")
            print(f"\n📁 输出目录: {self.output_dir}")
            print(f"   - HTML: {self.articles_dir}")
            print(f"   - Markdown: {self.markdown_dir}")
            
            if self.failed_urls:
                print(f"\n⚠️  失败列表已保存: {self.failed_file}")
            
        finally:
            if self.browser:
                await self.browser.close()


def main():
    parser = argparse.ArgumentParser(description='金蝶云社区专题批量爬取工具')
    parser.add_argument('--topic-id', required=True, help='专题ID')
    parser.add_argument('--topic-name', required=True, help='专题名称(用于输出目录)')
    parser.add_argument('--output-dir', help='输出目录(默认: knowledge/raw/websites/{topic-name})')
    parser.add_argument('--delay', type=int, default=2000, help='每篇延迟(ms)，默认2000')
    parser.add_argument('--headless', action='store_true', help='无头模式')
    parser.add_argument('--max-articles', type=int, default=0, help='最大爬取数量(0=全部)')
    parser.add_argument('--interactive', action='store_true', help='交互模式(用于登录)')
    
    args = parser.parse_args()
    
    crawler = KingdeeTopicCrawler(
        topic_id=args.topic_id,
        topic_name=args.topic_name,
        output_dir=args.output_dir,
        delay=args.delay,
        headless=args.headless,
        max_articles=args.max_articles
    )
    
    asyncio.run(crawler.crawl(interactive=args.interactive))


if __name__ == '__main__':
    main()
