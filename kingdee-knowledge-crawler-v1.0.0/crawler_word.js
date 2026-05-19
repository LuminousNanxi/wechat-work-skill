#!/usr/bin/env node
/**
 * 金蝶知识库爬虫 - Word 模式
 * 直接解析 NUXT SSR 数据，生成结构化 Word 文档
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const http = require('http');
const { URL } = require('url');

// 动态导入 docx（处理未安装的情况）
let docx;
try {
    docx = require('docx');
} catch (e) {
    console.log('正在安装 docx 依赖...');
    const { execSync } = require('child_process');
    execSync('npm install docx@9', { stdio: 'inherit', cwd: __dirname });
    docx = require('docx');
}

const { Document, Packer, Paragraph, TextRun, HeadingLevel, ImageRun,
    Table, TableRow, TableCell, WidthType, BorderStyle, TableLayoutType } = docx;

// ==================== 配置区域 ====================
const CONFIG = {
    OUTPUT_DIR: './kingdee_word_output',
    TARGET_URL: 'https://vip.kingdee.com/knowledge/specialDetail/XXXXXXXX?lang=zh-CN&productLineId=2',
    MODULE_NAME: '', // 从 URL 自动提取
    REQUEST_DELAY: 800, // 请求间隔 ms
    MAX_REDIRECTS: 5,
    REQUEST_TIMEOUT: 15000,
    SMALL_CATEGORY_THRESHOLD: 5, // 小分类阈值，小于此数合并
};
// =================================================

// ==================== 工具函数 ====================

/**
 * 睡眠函数
 */
function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * 确保目录存在
 */
function ensureDir(dirPath) {
    if (!fs.existsSync(dirPath)) {
        fs.mkdirSync(dirPath, { recursive: true });
    }
}

/**
 * 生成安全文件名
 */
function safeFilename(name, maxLen = 50) {
    return name.replace(/[^\p{L}\p{N}_]/gu, '_').substring(0, maxLen);
}

/**
 * 解析图片 URL
 */
function resolveImgUrl(src) {
    if (!src) return null;
    if (src.startsWith('http')) return src;
    if (src.startsWith('//')) return 'https:' + src;
    if (src.startsWith('/')) return 'https://vip.kingdee.com' + src;
    return 'https://vip.kingdee.com/' + src;
}

/**
 * 从 URL 提取文件名
 */
function extractFilenameFromUrl(url) {
    try {
        // 尝试从 fileName 参数提取
        const match = url.match(/fileName=([^&]+)/i);
        if (match) return decodeURIComponent(match[1]);

        // 尝试从 /download/{id} 提取
        const downloadMatch = url.match(/\/download\/([^/?]+)/);
        if (downloadMatch) return downloadMatch[1];

        // 从路径提取
        const urlObj = new URL(url);
        const pathname = urlObj.pathname;
        const basename = path.basename(pathname);
        if (basename && basename !== '/') return basename;

        // 使用 hash
        const crypto = require('crypto');
        return crypto.createHash('md5').update(url).digest('hex').substring(0, 8);
    } catch (e) {
        const crypto = require('crypto');
        return crypto.createHash('md5').update(url).digest('hex').substring(0, 8);
    }
}

/**
 * 检测图片格式（通过 magic bytes）
 */
function detectImageType(buffer) {
    if (!buffer || buffer.length < 2) return 'png';

    // JPEG: FF D8
    if (buffer[0] === 0xFF && buffer[1] === 0xD8) return 'jpg';
    // GIF: 47 49 46 38
    if (buffer[0] === 0x47 && buffer[1] === 0x49 && buffer[2] === 0x46) return 'gif';
    // BMP: 42 4D
    if (buffer[0] === 0x42 && buffer[1] === 0x4D) return 'bmp';
    // PNG: 89 50 4E 47
    if (buffer[0] === 0x89 && buffer[1] === 0x50) return 'png';
    // WEBP: 52 49 46 46 ... 57 45 42 50
    if (buffer[0] === 0x52 && buffer[1] === 0x49) return 'webp';

    return 'png'; // 默认
}

/**
 * HTTP 请求（支持重定向）
 */
function httpRequest(url, redirectCount = 0) {
    return new Promise((resolve, reject) => {
        if (redirectCount > CONFIG.MAX_REDIRECTS) {
            reject(new Error('Too many redirects'));
            return;
        }

        const urlObj = new URL(url);
        const client = urlObj.protocol === 'https:' ? https : http;

        const options = {
            hostname: urlObj.hostname,
            path: urlObj.pathname + urlObj.search,
            method: 'GET',
            timeout: CONFIG.REQUEST_TIMEOUT,
            headers: {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }
        };

        const req = client.request(options, (res) => {
            // 处理重定向
            if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
                const redirectUrl = new URL(res.headers.location, url).toString();
                httpRequest(redirectUrl, redirectCount + 1).then(resolve).catch(reject);
                return;
            }

            if (res.statusCode !== 200) {
                reject(new Error(`HTTP ${res.statusCode}`));
                return;
            }

            const chunks = [];
            res.on('data', chunk => chunks.push(chunk));
            res.on('end', () => resolve(Buffer.concat(chunks)));
        });

        req.on('error', reject);
        req.on('timeout', () => {
            req.destroy();
            reject(new Error('Request timeout'));
        });

        req.end();
    });
}

/**
 * 下载图片
 */
async function downloadImage(imgUrl, imgDir) {
    const resolvedUrl = resolveImgUrl(imgUrl);
    if (!resolvedUrl) return null;

    const filename = extractFilenameFromUrl(resolvedUrl);
    const filepath = path.join(imgDir, filename);

    // 检查是否已存在
    if (fs.existsSync(filepath)) {
        const stats = fs.statSync(filepath);
        if (stats.size > 100) return filename;
    }

    try {
        const buffer = await httpRequest(resolvedUrl);
        fs.writeFileSync(filepath, buffer);
        return filename;
    } catch (e) {
        console.log(`    下载失败: ${e.message}`);
        return null;
    }
}

/**
 * 去除 HTML 标签
 */
function stripHtml(html) {
    if (!html) return '';
    return html
        .replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '')
        .replace(/<style[^>]*>[\s\S]*?<\/style>/gi, '')
        .replace(/<br\s*\/?>/gi, '\n')
        .replace(/<p[^>]*>/gi, '\n')
        .replace(/<[^>]+>/g, '')
        .replace(/&nbsp;/g, ' ')
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&amp;/g, '&')
        .replace(/&quot;/g, '"')
        .replace(/\n{3,}/g, '\n\n')
        .trim();
}

/**
 * 解析 NUXT 数据
 */
function parseNuxtData(html) {
    const match = html.match(/window\.__NUXT__\s*=\s*(.*?);?\s*<\/script>/s);
    if (!match) throw new Error('无法找到 NUXT 数据');

    try {
        // 使用 JSON.parse 解析 NUXT 数据
        const data = JSON.parse(match[1]);
        return data;
    } catch (e) {
        throw new Error(`解析 NUXT 数据失败: ${e.message}`);
    }
}

// ==================== 核心功能 ====================

/**
 * 获取模块信息（含文章列表）
 */
async function fetchModuleInfo(moduleId) {
    const url = `https://vip.kingdee.com/knowledge/specialDetail/${moduleId}?lang=zh-CN&productLineId=2`;
    console.log(`获取模块信息: ${url}`);

    const html = await httpRequest(url);
    const data = parseNuxtData(html.toString('utf-8'));

    const special = data.data?.[0]?.knowledgeSpecial;
    if (!special) throw new Error('无法获取模块信息');

    return {
        id: special.id,
        name: special.name,
        categoryList: special.categoryList || []
    };
}

/**
 * 递归提取所有文章
 */
function extractArticles(categoryList, parentPath = []) {
    const articles = [];

    for (const cat of categoryList) {
        const currentPath = [...parentPath, cat.name];

        // 如果有文章列表
        if (cat.knowledgeList && cat.knowledgeList.length > 0) {
            for (const k of cat.knowledgeList) {
                articles.push({
                    id: k.id,
                    title: k.title,
                    categoryPath: currentPath,
                    topCategory: currentPath[0] || '未分类'
                });
            }
        }

        // 递归处理子分类
        if (cat.children && cat.children.length > 0) {
            articles.push(...extractArticles(cat.children, currentPath));
        }
    }

    return articles;
}

/**
 * 获取单篇文章内容
 */
async function fetchArticle(articleId, moduleId) {
    const url = `https://vip.kingdee.com/knowledge/specialArticle/${articleId}?lang=zh-CN&productLineId=2&specialId=${moduleId}`;

    const html = await httpRequest(url);
    const data = parseNuxtData(html.toString('utf-8'));

    const knowledge = data.data?.[0]?.knowledge;
    if (!knowledge) throw new Error('无法获取文章内容');

    return {
        id: knowledge.id,
        title: knowledge.title,
        content: knowledge.content, // HTML 内容
        knowledgeSpecial: knowledge.knowledgeSpecial || []
    };
}

/**
 * 将 HTML 内容分割为段落
 */
function splitContent(content) {
    const segments = [];
    const regex = /(<img[^>]*src="([^"]*)"[^>]*\/?>)|(<table[\s\S]*?<\/table>)/gi;

    let lastIndex = 0;
    let match;

    while ((match = regex.exec(content)) !== null) {
        // 添加文本段
        if (match.index > lastIndex) {
            const text = content.substring(lastIndex, match.index);
            if (text.trim()) {
                segments.push({ type: 'text', content: text });
            }
        }

        // 添加图片或表格
        if (match[1]) {
            segments.push({ type: 'image', src: match[2] });
        } else if (match[3]) {
            segments.push({ type: 'table', html: match[3] });
        }

        lastIndex = regex.lastIndex;
    }

    // 添加剩余文本
    if (lastIndex < content.length) {
        const text = content.substring(lastIndex);
        if (text.trim()) {
            segments.push({ type: 'text', content: text });
        }
    }

    return segments;
}

/**
 * 解析 HTML 表格为 Word Table
 */
function parseTable(html) {
    // 提取所有行
    const rowMatches = html.match(/<tr[\s\S]*?<\/tr>/gi) || [];
    const rows = [];

    for (const rowHtml of rowMatches) {
        const cells = [];
        const cellMatches = rowHtml.match(/<t[dh][\s\S]*?<\/t[dh]>/gi) || [];

        for (const cellHtml of cellMatches) {
            const content = stripHtml(cellHtml);
            const rowspan = (cellHtml.match(/rowspan=["']?(\d+)/i) || [0, 1])[1];
            const colspan = (cellHtml.match(/colspan=["']?(\d+)/i) || [0, 1])[1];

            cells.push({
                content,
                rowspan: parseInt(rowspan),
                colspan: parseInt(colspan)
            });
        }

        if (cells.length > 0) rows.push(cells);
    }

    return rows;
}

/**
 * 创建 Word Table
 */
function createWordTable(tableData) {
    if (!tableData || tableData.length === 0) return null;

    const maxCols = Math.max(...tableData.map(row => row.length));
    const cellWidthTwips = Math.floor(9000 / maxCols);
    const columnWidths = Array(maxCols).fill(cellWidthTwips);

    const wordRows = tableData.map(rowCells => {
        const cells = rowCells.map(cell => {
            return new TableCell({
                children: [new Paragraph({
                    children: [new TextRun({ text: cell.content || '', size: 21 })]
                })],
                width: { size: cellWidthTwips, type: WidthType.DXA },
                columnSpan: cell.colspan > 1 ? cell.colspan : undefined,
                rowSpan: cell.rowspan > 1 ? cell.rowspan : undefined,
            });
        });

        // 填充空单元格
        while (cells.length < maxCols) {
            cells.push(new TableCell({
                children: [new Paragraph('')],
                width: { size: cellWidthTwips, type: WidthType.DXA }
            }));
        }

        return new TableRow({ children: cells });
    });

    return new Table({
        rows: wordRows,
        columnWidths: columnWidths,
        width: { size: 9000, type: WidthType.DXA },
        layout: TableLayoutType.AUTOFIT,
    });
}

/**
 * 生成 Word 文档
 */
async function generateWordDoc(articles, categoryName, imgDir, outputDir) {
    console.log(`  生成文档: ${categoryName} (${articles.length} 篇文章)`);

    const children = [];

    // 标题
    children.push(new Paragraph({
        text: categoryName,
        heading: HeadingLevel.HEADING_1,
        spacing: { after: 400 }
    }));

    for (let i = 0; i < articles.length; i++) {
        const article = articles[i];

        // 文章标题
        children.push(new Paragraph({
            text: article.title,
            heading: HeadingLevel.HEADING_2,
            spacing: { before: 300, after: 200 }
        }));

        // 元信息
        children.push(new Paragraph({
            children: [
                new TextRun({ text: `分类: ${article.categoryPath.join(' > ')}`, size: 18, italics: true })
            ],
            spacing: { after: 200 }
        }));

        // 内容段落
        const segments = splitContent(article.content);

        for (const seg of segments) {
            if (seg.type === 'text') {
                const text = stripHtml(seg.content);
                if (text) {
                    // 按段落分割
                    const paragraphs = text.split('\n').filter(p => p.trim());
                    for (const para of paragraphs) {
                        children.push(new Paragraph({
                            children: [new TextRun({ text: para, size: 21 })],
                            spacing: { after: 120 }
                        }));
                    }
                }
            } else if (seg.type === 'image') {
                const imgFilename = article._downloadedImages?.[seg.src];
                if (imgFilename) {
                    const imgPath = path.join(imgDir, imgFilename);
                    if (fs.existsSync(imgPath)) {
                        try {
                            const buffer = fs.readFileSync(imgPath);
                            const imgType = detectImageType(buffer);

                            children.push(new Paragraph({
                                children: [new ImageRun({
                                    data: buffer,
                                    transformation: { width: 550, height: 330 },
                                    type: imgType
                                })],
                                spacing: { before: 200, after: 200 }
                            }));
                        } catch (e) {
                            console.log(`    嵌入图片失败: ${e.message}`);
                        }
                    }
                }
            } else if (seg.type === 'table') {
                const tableData = parseTable(seg.html);
                const table = createWordTable(tableData);
                if (table) {
                    children.push(new Paragraph({ spacing: { before: 200 } }));
                    children.push(table);
                    children.push(new Paragraph({ spacing: { after: 200 } }));
                }
            }
        }

        // 文章分隔线
        if (i < articles.length - 1) {
            children.push(new Paragraph({
                text: '',
                border: {
                    bottom: { color: 'CCCCCC', space: 1, style: BorderStyle.SINGLE, size: 6 }
                },
                spacing: { before: 300, after: 300 }
            }));
        }
    }

    // 创建文档
    const doc = new Document({
        sections: [{
            properties: {},
            children: children
        }]
    });

    // 保存
    const filename = safeFilename(categoryName) + '.docx';
    const filepath = path.join(outputDir, filename);
    const buffer = await Packer.toBuffer(doc);
    fs.writeFileSync(filepath, buffer);

    console.log(`  ✓ 已保存: ${filename}`);
    return filename;
}

// ==================== 主程序 ====================

async function main() {
    console.log('=' .repeat(70));
    console.log('金蝶知识库爬虫 - Word 模式');
    console.log('=' .repeat(70));

    // 解析配置
    const moduleIdMatch = CONFIG.TARGET_URL.match(/specialDetail\/(\d+)/);
    if (!moduleIdMatch) {
        console.error('错误: 无法从 URL 解析模块 ID');
        process.exit(1);
    }
    const moduleId = moduleIdMatch[1];

    // 创建输出目录
    const outputDir = path.resolve(CONFIG.OUTPUT_DIR);
    const imgDir = path.join(outputDir, 'images');
    ensureDir(outputDir);
    ensureDir(imgDir);

    console.log(`输出目录: ${outputDir}\n`);

    try {
        // 1. 获取模块信息
        console.log('Step 1: 获取模块信息...');
        const moduleInfo = await fetchModuleInfo(moduleId);
        console.log(`  模块名称: ${moduleInfo.name}`);
        console.log(`  分类数量: ${moduleInfo.categoryList.length}\n`);

        // 2. 提取所有文章
        console.log('Step 2: 提取文章列表...');
        const allArticles = extractArticles(moduleInfo.categoryList);
        console.log(`  共 ${allArticles.length} 篇文章\n`);

        if (allArticles.length === 0) {
            console.log('没有找到文章，退出');
            return;
        }

        // 保存文章列表
        fs.writeFileSync(
            path.join(outputDir, '_articles.json'),
            JSON.stringify(allArticles, null, 2)
        );

        // 3. 获取每篇文章内容
        console.log('Step 3: 获取文章内容...');
        const articleDetails = [];

        for (let i = 0; i < allArticles.length; i++) {
            const article = allArticles[i];
            console.log(`  [${i + 1}/${allArticles.length}] ${article.title.substring(0, 50)}`);

            try {
                const detail = await fetchArticle(article.id, moduleId);
                articleDetails.push({ ...article, content: detail.content });
                await sleep(CONFIG.REQUEST_DELAY);
            } catch (e) {
                console.log(`    ✗ 获取失败: ${e.message}`);
            }
        }

        console.log(`\n成功获取 ${articleDetails.length}/${allArticles.length} 篇文章\n`);

        // 4. 下载图片
        console.log('Step 4: 下载图片...');
        for (const article of articleDetails) {
            const segments = splitContent(article.content);
            const imgSegments = segments.filter(s => s.type === 'image');

            article._downloadedImages = {};

            for (const seg of imgSegments) {
                const filename = await downloadImage(seg.src, imgDir);
                if (filename) {
                    article._downloadedImages[seg.src] = filename;
                }
            }
        }

        const downloadedCount = fs.readdirSync(imgDir).length;
        console.log(`  共下载 ${downloadedCount} 张图片\n`);

        // 5. 按分类分组并生成 Word
        console.log('Step 5: 生成 Word 文档...');

        const categoryGroups = {};
        for (const article of articleDetails) {
            const cat = article.topCategory;
            if (!categoryGroups[cat]) categoryGroups[cat] = [];
            categoryGroups[cat].push(article);
        }

        // 分离小分类
        const smallCategories = [];
        const largeCategories = [];

        for (const [cat, articles] of Object.entries(categoryGroups)) {
            if (articles.length <= CONFIG.SMALL_CATEGORY_THRESHOLD) {
                smallCategories.push(...articles);
            } else {
                largeCategories.push({ name: cat, articles });
            }
        }

        // 生成大分类文档
        for (const { name, articles } of largeCategories) {
            await generateWordDoc(articles, name, imgDir, outputDir);
        }

        // 合并小分类
        if (smallCategories.length > 0) {
            await generateWordDoc(smallCategories, '其他内容', imgDir, outputDir);
        }

        // 6. 完成
        console.log('\n' + '='.repeat(70));
        console.log('完成!');
        console.log(`  文章: ${articleDetails.length} 篇`);
        console.log(`  图片: ${downloadedCount} 张`);
        console.log(`  文档: ${largeCategories.length + (smallCategories.length > 0 ? 1 : 0)} 个`);
        console.log(`  输出: ${outputDir}`);
        console.log('='.repeat(70));

    } catch (e) {
        console.error(`\n错误: ${e.message}`);
        console.error(e.stack);
        process.exit(1);
    }
}

// 运行
main();
