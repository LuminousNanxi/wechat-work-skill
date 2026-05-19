# KB Crawler V2 - 批量网页爬取Skill

**版本**: 2.0.0  
**用途**: 批量爬取金蝶云社区等网站内容到本地知识库  
**依赖**: Python 3.8+, Playwright, BeautifulSoup4

---

## 功能特性

- ✅ 批量爬取多篇文章
- ✅ 自动处理动态加载(SPA)
- ✅ 支持登录态保持
- ✅ 自动转换为Markdown
- ✅ 断点续爬（记录已爬取）
- ✅ 增量更新
- ✅ 并发控制

---

## 使用方法

### 1. 安装依赖（首次使用）

```powershell
# 进入skill目录
cd skills/kb-crawler-v2

# 安装依赖
python -m pip install playwright beautifulsoup4 requests

# 安装浏览器
playwright install chromium
```

### 2. 爬取人人差旅专题

```powershell
# 方式1：使用PowerShell封装脚本
.\crawl-kingdee-topic.ps1 -TopicId "246950237343034368" -TopicName "renrenchailv"

# 方式2：使用Python直接爬取
python crawl_kingdee_topic.py --topic-id 246950237343034368 --topic-name renrenchailv

# 方式3：交互式（会打开浏览器让你登录）
python crawl_kingdee_topic.py --topic-id 246950237343034368 --interactive
```

### 3. 爬取任意金蝶专题

```powershell
.\crawl-kingdee-topic.ps1 -TopicId "专题ID" -TopicName "输出目录名"
```

---

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `TopicId` | 金蝶专题ID | 必填 |
| `TopicName` | 输出目录名 | 必填 |
| `Delay` | 每篇延迟(ms) | 2000 |
| `Headless` | 无头模式 | false |
| `MaxArticles` | 最大爬取数量 | 0(全部) |

---

## 输出结构

```
knowledge/raw/websites/{topic-name}/
├── articles/           # HTML原始文件
├── markdown/           # 转换后的Markdown
├── index.md            # 专题索引
├── progress.json       # 爬取进度
└── failed.txt          # 失败的URL
```

---

## 常用专题ID

| 专题 | ID | 说明 |
|------|-----|------|
| 人人差旅 | 246950237343034368 | 差旅报销系统 |
| 人人费用 | 245583739391143936 | 费用报销 |
| 对公费用 | 274928127477018368 | 对公支付 |

---

## 原理说明

1. **获取文章列表**: 通过专题API或页面解析获取所有文章链接
2. **登录态保持**: 使用Playwright保持浏览器会话
3. **内容提取**: 等待动态加载完成后提取正文
4. **格式转换**: 使用BeautifulSoup解析并转换为Markdown
5. **断点续传**: 记录进度，中断后可继续

---

## 注意事项

1. 首次使用需要登录金蝶云社区
2. 请遵守网站的robots.txt和访问频率限制
3. 建议设置适当的延迟，避免对服务器造成压力
4. 爬取的内容仅供个人学习使用

---

## 故障排除

**Q: 提示"playwright not found"**
A: 运行 `python -m pip install playwright`

**Q: 提示"chromium not found"**
A: 运行 `playwright install chromium`

**Q: 文章列表为空**
A: 检查是否已登录金蝶云社区

**Q: 内容提取不完整**
A: 增加 `--delay` 参数，等待更长时间加载

---

**创建时间**: 2026-03-31
