#!/usr/bin/env python3
"""
金蝶社区知识获取 - 完整模板（含HTML清理）
输出可直接打开的无跳转HTML文件
"""
import asyncio
import re
import json
import hashlib
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
from playwright.async_api import async_playwright

# ==================== 配置区域 ====================
OUTPUT_DIR = Path('./kingdee_output')  # 输出目录
TARGET_URL = "https://vip.kingdee.com/knowledge/specialDetail/XXXXXXXX?lang=zh-CN&productLineId=2"  # 目标URL
CDP_URL = "http://localhost:9222"  # Chrome CDP地址
# =================================================


def clean_html_content(html):
    """
    彻底清理HTML中的跳转代码
    这是关键步骤，确保HTML可安全双击打开
    """
    # 1. 移除所有 <script>...</script> 标签及其内容
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    
    # 2. 移除所有 onXXX 事件处理器
    html = re.sub(r'\son\w+="[^"]*"', '', html, flags=re.IGNORECASE)
    html = re.sub(r"\son\w+='[^']*'", '', html, flags=re.IGNORECASE)
    
    # 3. 移除 javascript: 伪协议
    html = re.sub(r'href="javascript:[^"]*"', 'href="#"', html, flags=re.IGNORECASE)
    html = re.sub(r"href='javascript:[^']*'", 'href="#"', html, flags=re.IGNORECASE)
    
    # 4. 移除可能的重定向meta标签
    html = re.sub(r'<meta[^>]*http-equiv=["\']refresh["\'][^>]*>', '', html, flags=re.IGNORECASE)
    
    return html


async def download_image(page, img_url, img_dir):
    """下载图片并返回本地路径"""
    try:
        # 处理相对URL
        if img_url.startswith('//'):
            img_url = 'https:' + img_url
        elif img_url.startswith('/'):
            img_url = 'https://vip.kingdee.com' + img_url
        
        # 生成文件名
        url_hash = hashlib.md5(img_url.encode()).hexdigest()[:8]
        ext = Path(urlparse(img_url).path).suffix or '.png'
        if ext not in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp']:
            ext = '.png'
        filename = f"{url_hash}{ext}"
        filepath = img_dir / filename
        
        if filepath.exists():
            return f"images/{filename}"
        
        # 下载图片
        try:
            response = await page.request.get(img_url)
            if response.status == 200:
                content = await response.body()
                with open(filepath, 'wb') as f:
                    f.write(content)
                return f"images/{filename}"
        except:
            pass
        
        return None
    except:
        return None


async def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # 创建图片目录
    img_dir = OUTPUT_DIR / "images"
    img_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("金蝶社区知识获取")
    print("=" * 70)

    async with async_playwright() as p:
        print("\n1. 连接浏览器...")
        browser = await p.chromium.connect_over_cdp(CDP_URL)
        ctx = browser.contexts[0]
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()

        # 导航到目标页面
        print(f"\n2. 导航到页面...")
        await page.goto(TARGET_URL, wait_until="networkidle", timeout=60000)
        await asyncio.sleep(3)
        print(f"   页面: {await page.title()}")

        # 展开所有折叠菜单
        print("\n3. 展开所有折叠菜单...")
        for round_num in range(15):
            expanded = await page.evaluate("""
                () => {
                    let count = 0;
                    const triangles = document.querySelectorAll('.knowledge-collapse .triangle');
                    for (const tri of triangles) {
                        const parent = tri.closest('.all-category');
                        if (!parent) continue;
                        const secondCat = parent.querySelector('.second-category');
                        if (secondCat && secondCat.style.height === '0px') {
                            const firstCat = parent.querySelector('.first-category');
                            if (firstCat) {
                                firstCat.click();
                                count++;
                            }
                        }
                    }
                    return count;
                }
            """)
            print(f"   第{round_num+1}轮: 展开了 {expanded} 个菜单")
            if expanded == 0:
                break
            await asyncio.sleep(1.5)
        await asyncio.sleep(2)

        # 提取菜单树结构
        print("\n4. 提取菜单树结构...")
        tree = await page.evaluate("""
            () => {
                function parseNode(el, depth, parentPath) {
                    const items = [];
                    const allCats = el.querySelectorAll(':scope > div > .all-category, :scope > .all-category');
                    for (const cat of allCats) {
                        const firstCat = cat.querySelector(':scope > .first-category');
                        if (!firstCat) continue;
                        const textDivs = firstCat.querySelectorAll(':scope > div:not(.triangle)');
                        let text = '';
                        for (const td of textDivs) {
                            const t = td.innerText.trim();
                            if (t && t.length > 0) { text = t; break; }
                        }
                        if (!text) continue;
                        const id = cat.id || '';
                        const hasTriangle = !!firstCat.querySelector(':scope > .triangle');
                        const currentPath = parentPath ? parentPath + ' > ' + text : text;
                        const node = { id: id, text: text, path: currentPath, depth: depth,
                                       hasChildren: hasTriangle, children: [] };
                        if (hasTriangle) {
                            const secondCat = cat.querySelector('.second-category');
                            if (secondCat) node.children = parseNode(secondCat, depth + 1, currentPath);
                        }
                        items.push(node);
                    }
                    return items;
                }
                const collapse = document.querySelector('.knowledge-collapse');
                return collapse ? parseNode(collapse, 0, '') : [];
            }
        """)
        
        # 扁平化收集叶子节点
        leaf_nodes = []
        def flatten(nodes, parent_cat=''):
            for node in nodes:
                cat = parent_cat or node['text']
                if not node['hasChildren'] or len(node['children']) == 0:
                    leaf_nodes.append({
                        'id': node['id'], 'text': node['text'],
                        'path': node['path'], 'depth': node['depth'], 'category': cat
                    })
                else:
                    flatten(node['children'], cat)
        flatten(tree)
        
        print(f"   总节点: {len(tree)}, 叶子节点: {len(leaf_nodes)}")

        # 保存菜单结构
        with open(OUTPUT_DIR / '_tree.json', 'w', encoding='utf-8') as f:
            json.dump(tree, f, ensure_ascii=False, indent=2)
        with open(OUTPUT_DIR / '_leaves.json', 'w', encoding='utf-8') as f:
            json.dump(leaf_nodes, f, ensure_ascii=False, indent=2)

        # 逐个爬取内容
        print(f"\n5. 开始爬取 {len(leaf_nodes)} 个页面内容...")
        saved = 0
        failed = 0
        seen_urls = set()

        for i, leaf in enumerate(leaf_nodes):
            print(f"\n[{i+1}/{len(leaf_nodes)}] {leaf['path'][:60]}")
            
            try:
                # 点击节点
                item_id = f"{leaf['id']}Item"
                clicked = await page.evaluate(f"""
                    () => {{
                        const el = document.getElementById('{item_id}');
                        if (el) {{ el.scrollIntoView({{block: 'center'}}); el.click(); return true; }}
                        const parent = document.getElementById('{leaf['id']}');
                        if (parent) {{ const fc = parent.querySelector('.first-category');
                            if (fc) {{ fc.scrollIntoView({{block: 'center'}}); fc.click(); return true; }}
                        }}
                        return false;
                    }}
                """)
                
                if not clicked:
                    print(f"   ✗ 未找到元素")
                    failed += 1
                    continue

                # 等待加载
                await asyncio.sleep(3)
                try:
                    await page.wait_for_load_state("networkidle", timeout=15000)
                except:
                    pass
                await asyncio.sleep(2)

                current_url = page.url
                if current_url in seen_urls:
                    print(f"   跳过: URL重复")
                    continue
                seen_urls.add(current_url)

                # 获取完整页面HTML
                full_html = await page.content()
                
                # 提取文本内容
                text_content = await page.evaluate("""
                    () => {
                        const sels = ['.markdown-body', '.content-detail', '.article-detail',
                                      '.knowledge-detail', '.detail-content', '.right-area',
                                      '.know-right', 'article', 'main'];
                        for (const sel of sels) {
                            const el = document.querySelector(sel);
                            if (el && el.innerText.length > 100) {
                                return { selector: sel, text: el.innerText, title: document.title };
                            }
                        }
                        return { selector: 'body', text: document.body.innerText, title: document.title };
                    }
                """)
                
                text = text_content['text']
                if len(text) < 30:
                    print(f"   ✗ 内容太短({len(text)}字符)")
                    failed += 1
                    continue

                # 下载图片
                print(f"   正在下载图片...")
                img_count = 0
                img_urls = await page.evaluate("""
                    () => {
                        const imgs = document.querySelectorAll('img');
                        const urls = [];
                        for (const img of imgs) {
                            if (img.src && !img.src.startsWith('data:')) {
                                urls.push(img.src);
                            }
                        }
                        return urls;
                    }
                """)
                
                for img_url in set(img_urls):
                    local_path = await download_image(page, img_url, img_dir)
                    if local_path:
                        full_html = full_html.replace(img_url, local_path)
                        img_count += 1

                # ========== 关键步骤：清理HTML ==========
                print(f"   正在清理HTML...")
                full_html = clean_html_content(full_html)
                
                # 保存
                saved += 1
                safe_name = re.sub(r'[^\w]', '_', leaf['text'])[:50]
                safe_cat = re.sub(r'[^\w]', '_', leaf['category'])[:20]
                cat_dir = OUTPUT_DIR / safe_cat
                cat_dir.mkdir(exist_ok=True)
                fn_txt = f"{saved:03d}_{safe_name}.txt"
                fn_html = f"{saved:03d}_{safe_name}.html"

                # 保存txt
                with open(cat_dir / fn_txt, 'w', encoding='utf-8') as f:
                    f.write(f"分类: {leaf['category']}\n")
                    f.write(f"路径: {leaf['path']}\n")
                    f.write(f"标题: {leaf['text']}\n")
                    f.write(f"节点ID: {leaf['id']}\n")
                    f.write(f"页面标题: {text_content['title']}\n")
                    f.write(f"URL: {current_url}\n")
                    f.write(f"时间: {datetime.now().isoformat()}\n")
                    f.write("=" * 80 + "\n\n")
                    f.write(text)

                # 保存清理后的HTML
                with open(cat_dir / fn_html, 'w', encoding='utf-8') as f:
                    f.write(full_html)

                print(f"   ✓ {fn_txt} + {fn_html} ({len(text):,} 字符, {img_count}张图片)")

            except Exception as e:
                print(f"   ✗ 错误: {str(e)[:100]}")
                failed += 1

        # 总结
        print(f"\n{'='*70}")
        print(f"爬取完成!")
        print(f"  成功: {saved} 个文件")
        print(f"  失败: {failed} 个")
        print(f"  图片: {len(list(img_dir.glob('*')))} 张")
        print(f"{'='*70}")
        print(f"\n输出目录: {OUTPUT_DIR}")
        print("所有HTML文件已清理JavaScript，可安全双击打开！")


if __name__ == "__main__":
    asyncio.run(main())
