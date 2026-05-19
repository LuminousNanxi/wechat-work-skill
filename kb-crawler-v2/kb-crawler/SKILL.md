---
name: kb-crawler
description: "爬取网站内容并保存到本地知识库。使用：爬取网页 https://example.com/docs 到知识库"
metadata:
  version: 1.1.0
  author: OpenClaw
---

# KB Crawler - 知识库爬取工具

自动爬取网站内容并保存到本地知识库。支持静态页面和 JavaScript 动态渲染页面。

## 使用方式

用户说以下任意一种：
- "爬取网页 https://xxx.com 到知识库"
- "把 https://xxx.com 存到知识库"
- "保存网页到知识库"
- "查看浏览器中有具体页面" → 爬取当前打开的页面

## 工作流程

### 方式一：URL 直接爬取（用户提供了链接）

```
1. **解析 URL** - 提取用户提供的网址
2. **尝试 web_fetch** - 获取页面内容
   - 如果成功且内容完整 → 直接保存
   - 如果内容为空/不完整 → 进入方式二（浏览器模式）
3. **处理内容** - 整理为 Markdown 格式
4. **保存文件** - 存储到 `knowledge/raw/websites/<域名>-<路径>.md`
5. **更新索引** - 添加条目到 `knowledge/index-v2.md`
```

### 方式二：浏览器页面爬取（动态渲染页面）

当 web_fetch 无法获取完整内容（JavaScript 动态加载），或用户说"查看浏览器"时：

```
1. **获取浏览器标签** - `browser tabs` 列出所有打开的页面
2. **聚焦目标页面** - `browser focus` 切换到目标标签
3. **提取内容** - `browser act evaluate` 执行 JavaScript 获取 innerText
4. **处理内容** - 整理为 Markdown 格式
5. **保存文件** - 存储到 `knowledge/raw/websites/<域名>-<路径>.md`
6. **更新索引** - 添加条目到 `knowledge/index-v2.md`
```

## 文件命名规则

| URL | 文件名 |
|-----|--------|
| `https://example.com/docs/api` | `example-com-docs-api.md` |
| `https://vip.kingdee.com/knowledge/specialDetail/xxx` | `kingdee-vip-knowledge-specialdetail-xxx.md` |

**存储路径**: `knowledge/raw/websites/<文件名>.md`

## 索引更新

更新 `knowledge/index-v2.md`，在相应分类下添加：

```markdown
→ **raw**: `websites/<文件名>.md`（内容概要）
```

## 内容处理

### 保留
- 文章标题
- 正文内容
- 代码块
- 表格
- 层级结构（转换为 Markdown 标题）

### 移除
- 导航栏
- 广告
- 评论
- 页脚
- 弹窗提示

## 提取技巧

### 对于动态渲染页面（JavaScript）
```javascript
// 使用 browser evaluate 获取完整文本
() => { return document.body.innerText; }
```

### 对于静态文档
直接使用 `web_fetch`，更高效

## 错误处理

| 错误 | 处理 |
|------|------|
| URL 无效 | 提示用户检查链接 |
| web_fetch 内容为空 | 切换到浏览器模式 |
| 浏览器无该页面 | 提示用户先打开页面 |
| 文件已存在 | 询问是否覆盖或添加版本号 |
| 内容过大 | 截断保存前 100KB |

## 完整示例

### 示例 1：静态文档（直接爬取）
```
用户: 爬取 https://docs.python.org/3/tutorial/index.html 到知识库

操作:
1. web_fetch https://docs.python.org/3/tutorial/index.html
2. 保存到 knowledge/raw/websites/python-org-3-tutorial-index.md
3. 更新 index-v2.md
4. git commit

回复: 
"✅ 已保存 Python 教程文档
文件: knowledge/raw/websites/python-org-3-tutorial-index.md
大小: 45KB"
```

### 示例 2：动态页面（浏览器爬取）
```
用户: 看一下浏览器，浏览器中有具体页面

操作:
1. browser tabs → 发现目标页面
2. browser focus <targetId>
3. browser act evaluate "() => { return document.body.innerText; }"
4. 保存内容到 knowledge/raw/websites/xxx.md
5. 更新 index-v2.md

回复:
"✅ 已保存 2 个页面：
- 专题首页（4.9KB）
- 产品介绍（2.3KB）
已更新知识库索引"
```

## 批量爬取

当需要爬取多个相关页面时：

1. 逐个获取每个页面的内容
2. 分别保存为独立文件
3. 统一更新索引
4. 汇报统计结果

```
✅ 批量爬取完成
📊 统计：
- 网页：3个（成功3，失败0）
- 总大小：15KB
📁 新文件：
- raw/websites/page1.md (5KB)
- raw/websites/page2.md (6KB)
- raw/websites/page3.md (4KB)
📝 索引更新：已更新 knowledge/index-v2.md
```

## 注意事项

1. **版权** - 只爬取允许复制的内容
2. **频率** - 避免短时间内大量请求同一网站
3. **大小** - 超过 100KB 的页面只保存前 100KB
4. **动态内容** - JavaScript 渲染的页面必须使用浏览器模式
5. **索引更新** - 记得同步更新 index-v2.md 以便后续检索

## 配套技能

- **kb-importer** - 批量导入网页、视频、PPT
- **skill-creator** - 创建和管理技能
