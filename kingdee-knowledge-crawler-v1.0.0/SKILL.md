---
name: kingdee-knowledge-crawler
description: 自动化爬取金蝶云社区（vip.kingdee.com）知识专题文档的所有内容。支持双模式输出：Word文档模式（NUXT SSR直爬，适合批量生成文档）和HTML模式（Playwright浏览器自动化，适合离线查看和截图分析）。自动识别用户意图选择模式，支持图片本地化、分类组织、表格转换等功能。
---

# 金蝶社区知识获取

## 概述

本技能用于自动化爬取金蝶云社区（vip.kingdee.com）知识专题页面的完整文档内容。

**双模式设计**：
- **Word 模式**：直接解析 NUXT SSR 数据，生成结构化 Word 文档，适合编辑、打印、汇报
- **HTML 模式**：通过浏览器自动化获取渲染后内容，生成可离线查看的 HTML 文件，适合截图分析和保留原始样式

**自动模式选择**：AI 会根据你的指令自动选择合适模式：
- 说"生成 Word 文档"、"导出为 docx" → 使用 Word 模式
- 说"输出 HTML"、"离线网页"、"截图分析" → 使用 HTML 模式

---

## 模式对比

| 维度 | Word 模式 | HTML 模式 |
|------|----------|----------|
| 技术方案 | NUXT SSR 直爬 | Playwright + Chrome CDP |
| 输出格式 | .docx 文档 | .html + .txt |
| 依赖要求 | Node.js + docx 库 | Python + Playwright + Chrome |
| 登录处理 | 需配置 Cookie | 复用浏览器登录态 |
| 图片处理 | 下载并嵌入 Word | 下载并替换路径 |
| 表格处理 | 转换为 Word 表格 | 保留 HTML 表格 |
| 适用场景 | 编辑、打印、汇报 | 离线查看、截图分析 |
| 自动化程度 | 高（无需浏览器） | 中（需要浏览器） |

---

## 前置条件

### 通用条件

1. **用户提供首页地址**
   - 金蝶知识专题的完整 URL
   - 示例：`https://vip.kingdee.com/knowledge/specialDetail/207818676324882688?productLineId=2&lang=zh-CN`

2. **用户完成登录**
   - 金蝶社区需要登录才能访问完整内容
   - Word 模式：需要提供 Cookie 或配置认证信息
   - HTML 模式：在 Chrome 中完成登录即可

### Word 模式额外条件

3. **Node.js 环境**
   - 已安装 Node.js 14+
   - 自动安装 docx 库（如未安装）

### HTML 模式额外条件

3. **Chrome CDP 模式**
   - 以远程调试模式启动 Chrome：
   ```bash
   /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome_cdp_profile
   ```

---

## Word 模式（NUXT SSR）

### 工作流程

```
Task Progress:
- [ ] Step 1: 获取知识库模块的所有文章列表
- [ ] Step 2: 下载每篇文章的 HTML 页面
- [ ] Step 3: 解析 NUXT SSR 数据提取内容
- [ ] Step 4: 下载所有引用的图片
- [ ] Step 5: 按分类生成 Word 文档
- [ ] Step 6: 验证输出文档
```

### Step 1: 获取文章列表

金蝶知识库使用 NUXT SSR，每个模块的 `specialDetail` 页面包含目录树。

**入口 URL 模式**：
```
https://vip.kingdee.com/knowledge/specialDetail/{moduleId}?lang=zh-CN&productLineId=2
```

**文章 URL 模式**：
```
https://vip.kingdee.com/knowledge/specialArticle/{articleId}?lang=zh-CN&productLineId=2&specialId={moduleId}
```

**提取方法**：

1. 请求模块的 `specialDetail` 页面 HTML
2. 通过正则提取 `window.__NUXT__` 数据块：`window.__NUXT__=(.*?);<\/script>`
3. 使用 `JSON.parse()` 解析 NUXT 数据
4. 遍历 `data[0].knowledgeSpecial.categoryList` 递归获取所有文章 ID
5. 逐个请求文章的 `specialArticle` 页面

**请求频率控制**：每次请求间隔 500-1000ms，避免被封。

### Step 2: 解析 NUXT 数据

每篇文章的完整内容都嵌入在 NUXT SSR  payload 中，无需解析渲染后的 DOM。

**内容提取代码**：

```javascript
const html = fs.readFileSync(filePath, 'utf-8');
const nuxtMatch = html.match(/window\.__NUXT__=(.*?);<\/script>/s);
const data = JSON.parse(nuxtMatch[1]);

const knowledge = data.data[0].knowledge;
const title = knowledge.title;
const content = knowledge.content;  // 完整的 HTML 内容字符串
```

**关键数据路径**：

| 路径 | 内容 |
|------|------|
| `data[0].knowledge.title` | 文章标题 |
| `data[0].knowledge.content` | 完整 HTML 内容（含转义字符） |
| `data[0].knowledge.knowledgeSpecial` | 模块关联信息（含分类） |

**NUXT 数据中的转义字符**：

内容字符串使用 JavaScript Unicode 转义（如 `<` `>` `"` `/` 等字符的转义形式）：
- 使用 `JSON.parse()` 解析会自动解码

**内容分段**：将 HTML 内容按顺序分割为三种类型：

```javascript
const regex = /(<img[^>]*src="([^"]*)"[^>]*\/?>)|(<table[\s\S]*?<\/table>)/gi;
```

这会生成有序的 `text`、`image`、`table` 段落列表，保留原文档结构。

**文本清理**：去除 HTML 标签并解码实体：

```javascript
function stripHtml(html) {
    return html
        .replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '')
        .replace(/<style[^>]*>[\s\S]*?<\/style>/gi, '')
        .replace(/<br\s*\/?>/gi, '\n')
        .replace(/<p[^>]*>/gi, '\n')
        .replace(/<[^>]+>/g, '')
        .replace(/&nbsp;/g, ' ')
        .replace(/&lt;/g, '<').replace(/&gt;/g, '>')
        .replace(/&amp;/g, '&').replace(/&quot;/g, '"')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
}
```

### Step 3: 下载图片

内容中的图片通过 `<img>` 标签引用，URL 可能是相对或绝对路径。

**URL 解析**：
```javascript
function resolveImgUrl(src) {
    if (src.startsWith('http')) return src;
    if (src.startsWith('/')) return 'https://vip.kingdee.com' + src;
    return 'https://vip.kingdee.com/' + src;
}
```

**文件名提取**：
- `/download/{fileId}` → 使用 `fileId`
- `fileName={name}` → 使用 `name`
- 其他情况：匹配图片文件名模式

**关键：处理 HTTP 302 重定向**。金蝶 CDN 经常返回重定向，需要跟随最多 5 次：

```javascript
const doRequest = (reqUrl, redirectCount) => {
    if (redirectCount > 5) return reject('Too many redirects');
    const mod = reqUrl.startsWith('https') ? https : http;
    mod.get(reqUrl, { timeout: 15000 }, (res) => {
        if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
            doRequest(res.headers.location, redirectCount + 1);
            return;
        }
        // ... 读取响应体
    });
};
```

**缓存机制**：已下载的图片会缓存，跳过已存在且大小 > 100 字节的文件。

### Step 4: 生成 Word 文档

使用 `docx` npm 库（v9.x）生成 Word 文档。

**关键导入**：
```javascript
const { Document, Packer, Paragraph, TextRun, HeadingLevel, ImageRun,
    Table, TableRow, TableCell, WidthType, BorderStyle, TableLayoutType } = require('docx');
```

#### 按分类组织

从 NUXT 数据中提取每篇文章的分类路径：

```javascript
const specials = knowledge.knowledgeSpecial || [];
for (const special of specials) {
    if (special.name === moduleName && special.categoryList) {
        // 递归遍历 categoryList 找到文章路径
        // 例如：['用户手册', '基础设置', '文章标题']
    }
}
```

按顶级分类分组文章，每个分类生成一个 Word 文档。小分类（<=5 篇文章）合并到一个综合文档。

#### 图片嵌入（关键）

**必须通过 magic bytes 检测图片格式**，并传递 `type` 参数给 `ImageRun`。否则 docx 会保存为 `.undefined` 扩展名，导致 Word "无法读取内容" 错误。

```javascript
const imageBuffer = fs.readFileSync(imgPath);
let imgType = 'png'; // 默认
if (imageBuffer[0] === 0xFF && imageBuffer[1] === 0xD8) imgType = 'jpg';
else if (imageBuffer[0] === 0x47 && imageBuffer[1] === 0x49) imgType = 'gif';
else if (imageBuffer[0] === 0x42 && imageBuffer[1] === 0x4D) imgType = 'bmp';

new ImageRun({
    data: imageBuffer,
    transformation: { width: 550, height: 330 },
    type: imgType,  // 必需 - 防止"无法读取内容"错误
})
```

#### 表格转换（关键）

HTML 表格必须转换为 Word Table 对象。使用 `|` 分隔符的纯文本不可接受。

**处理流程**：
1. 解析 `<tr>`、`<td>`、`<th>` 标签及其 `rowspan`/`colspan` 属性
2. 构建展开的二维网格，将所有跨行跨列拆分为 1x1 单元格
3. 创建 `Table` 时传入 `columnWidths` 参数匹配单元格宽度

**避免"表格属性"错误的关键**：
- `columnWidths` 数组**必须**传递给 `Table` 构造函数（控制 OOXML 中的 `tblGrid/gridCol`）
- 每个 `TableCell` **必须**有 `width: { size: cellWidthTwips, type: WidthType.DXA }`
- 单元格宽度必须与对应的 `columnWidths` 值匹配

```javascript
const cellWidthTwips = Math.floor(9000 / maxCols);
const columnWidths = Array(maxCols).fill(cellWidthTwips);

new Table({
    rows: wordRows,
    columnWidths: columnWidths,  // 必需 - 防止表格属性错误
    width: { size: 9000, type: WidthType.DXA },
    layout: TableLayoutType.AUTOFIT,
});
```

### Step 5: 验证输出

生成后验证：
- 每个文档都能打开，没有 Word 修复对话框
- 图片正确显示（不是破损的占位符）
- 表格渲染为真正的表格（不是带分隔符的文本）
- 文档按知识库实际分类组织

---

## HTML 模式（Playwright + CDP）

### 工作流程

```
Task Progress:
- [ ] Step 1: 验证环境并连接浏览器
- [ ] Step 2: 导航并展开所有菜单
- [ ] Step 3: 提取菜单树结构
- [ ] Step 4: 逐个爬取内容（含图片下载）
- [ ] Step 5: 清理 HTML（关键步骤）
- [ ] Step 6: 保存文件
```

### Step 1: 连接浏览器

```python
async with async_playwright() as p:
    browser = await p.chromium.connect_over_cdp("http://localhost:9222")
    ctx = browser.contexts[0]
    page = ctx.pages[0]
```

### Step 2: 展开所有菜单

```python
# 导航到目标页面
await page.goto(TARGET_URL, wait_until="networkidle", timeout=60000)
await asyncio.sleep(3)

# 展开所有折叠菜单（最多 15 轮）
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
    if expanded == 0:
        break
    await asyncio.sleep(1.5)
```

### Step 3: 提取菜单树

```python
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
                    if (t && t.length > 0) {
                        text = t;
                        break;
                    }
                }
                if (!text) continue;
                
                const id = cat.id || '';
                const hasTriangle = !!firstCat.querySelector(':scope > .triangle');
                const currentPath = parentPath ? parentPath + ' > ' + text : text;
                
                const node = {
                    id: id,
                    text: text,
                    path: currentPath,
                    depth: depth,
                    hasChildren: hasTriangle,
                    children: []
                };
                
                if (hasTriangle) {
                    const secondCat = cat.querySelector('.second-category');
                    if (secondCat) {
                        node.children = parseNode(secondCat, depth + 1, currentPath);
                    }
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
                'id': node['id'],
                'text': node['text'],
                'path': node['path'],
                'depth': node['depth'],
                'category': cat
            })
        else:
            flatten(node['children'], cat)

flatten(tree)
```

### Step 4: 爬取内容

```python
for i, leaf in enumerate(leaf_nodes):
    # 点击节点
    item_id = f"{leaf['id']}Item"
    clicked = await page.evaluate(f"""
        () => {{
            const el = document.getElementById('{item_id}');
            if (el) {{ 
                el.scrollIntoView({{block: 'center'}}); 
                el.click(); 
                return true; 
            }}
            const parent = document.getElementById('{leaf['id']}');
            if (parent) {{ 
                const fc = parent.querySelector('.first-category');
                if (fc) {{ 
                    fc.scrollIntoView({{block: 'center'}}); 
                    fc.click(); 
                    return true; 
                }}
            }}
            return false;
        }}
    """)
    
    await asyncio.sleep(3)
    await page.wait_for_load_state("networkidle", timeout=15000)
    await asyncio.sleep(2)
    
    # 获取完整页面 HTML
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
    
    # 下载图片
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
```

### Step 5: 清理 HTML（关键）

**必须执行此步骤，确保 HTML 可安全打开：**

```python
import re

def clean_html_content(html):
    """彻底清理 HTML 中的跳转代码"""
    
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
    
    return html

# 应用清理
full_html = clean_html_content(full_html)
```

### Step 6: 保存文件

```python
# 生成安全文件名
safe_name = re.sub(r'[^\w]', '_', leaf['text'])[:50]
safe_cat = re.sub(r'[^\w]', '_', leaf['category'])[:20]
cat_dir = output_dir / safe_cat
cat_dir.mkdir(exist_ok=True)

# 保存 TXT
fn_txt = f"{i+1:03d}_{safe_name}.txt"
with open(cat_dir / fn_txt, 'w', encoding='utf-8') as f:
    f.write(f"分类: {leaf['category']}\n")
    f.write(f"路径: {leaf['path']}\n")
    f.write(f"标题: {leaf['text']}\n")
    f.write(f"URL: {page.url}\n")
    f.write("=" * 80 + "\n\n")
    f.write(text_content['text'])

# 保存 HTML（已清理）
fn_html = f"{i+1:03d}_{safe_name}.html"
with open(cat_dir / fn_html, 'w', encoding='utf-8') as f:
    f.write(full_html)
```

---

## 输出结构

### Word 模式输出

```
output/
├── _articles.json            # 文章元数据
├── images/                   # 所有下载的图片
├── 整体介绍.docx
├── 用户手册.docx
├── 常见问题.docx
└── 实施工具包.docx
```

### HTML 模式输出

```
output/
├── _tree.json                # 完整菜单树结构
├── _leaves.json              # 叶子节点列表
├── images/                   # 所有下载的图片
├── 整体介绍/
│   ├── 001_xxx.txt
│   ├── 001_xxx.html
│   └── ...
├── 用户手册/
│   ├── 003_xxx.txt
│   ├── 003_xxx.html
│   └── ...
└── ...
```

---

## 常见问题

### 模式选择相关

**Q: 我不知道该选哪种模式？**
A: 直接告诉我你的需求，我会自动选择：
- 需要编辑、打印、制作汇报材料 → Word 模式
- 需要离线查看、截图对比、保留原始样式 → HTML 模式

**Q: 可以两种模式都用吗？**
A: 可以。两种模式完全独立，你可以先用 HTML 模式快速预览，再用 Word 模式生成正式文档。

### Word 模式问题

| 问题 | 原因 | 解决 |
|------|------|------|
| 文档为空或很小 | 内容正则太贪婪或路径错误 | 使用 `JSON.parse()` 解析 NUXT 数据，访问 `data[0].knowledge.content` |
| HTML 标签显示为文本 | 内容未清理 | 添加 `stripHtml()` 处理 |
| 图片缺失 | URL 未解析或未跟随重定向 | 解析相对 URL；跟随 302 重定向 |
| "无法读取内容"错误 | ImageRun 缺少 `type` 参数 | 通过 magic bytes 检测格式，传入 `type` |
| "表格属性"错误 | gridCol/单元格宽度不匹配 | 提供匹配的 `columnWidths` 数组和单元格 `width` |
| 分类分组错误 | 使用任意分割而非 NUXT 分类 | 从 `knowledgeSpecial.categoryList` 提取 |

### HTML 模式问题

| 问题 | 原因 | 解决 |
|------|------|------|
| HTML 打开后跳转/消失 | 未清理 JavaScript | 必须执行 `clean_html_content()` |
| 图片不显示 | 下载失败或路径错误 | 检查图片下载日志，确认本地路径替换 |
| 内容提取不完整 | 选择器不匹配 | 尝试多个备选选择器 |
| 菜单展开不完全 | 页面加载慢 | 增加等待时间和展开轮数 |

### 为什么必须清理 JavaScript？

金蝶社区 HTML 包含以下可能导致跳转的代码：
- `window.location = "/error/notSupportedBrowser"` - 浏览器检测跳转
- `location.href = "xxx"` - 页面重定向
- `<meta http-equiv="refresh">` - 自动刷新

**必须通过正则表达式彻底移除这些代码**，否则 HTML 文件双击打开会闪现后消失。

---

## 成功案例

1. **财务共享任务中心**
   - URL: `https://vip.kingdee.com/knowledge/specialDetail/207818676324882688?productLineId=2&lang=zh-CN`
   - Word 输出: 5 个分类文档，平均 50 页/文档
   - HTML 输出: 117 个页面，445 张图片，215MB
   - 分类: 整体介绍、用户手册、常见问题、最佳实践、实施工具包

2. **财务共享运营管理**
   - URL: `https://vip.kingdee.com/knowledge/specialDetail/249107875803709184?lang=zh-CN&productLineId=2`
   - Word 输出: 4 个分类文档
   - HTML 输出: 68 个页面，290 张图片，174MB
   - 分类: 整体介绍、用户手册、常见问题、实施工具包

---

## 脚本文件

- `crawler_word.js` - Word 模式完整脚本
- `crawler_playwright.py` - HTML 模式完整脚本
