/**
 * 图片下载工具 - 支持重定向和多种 URL 格式
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const http = require('http');
const { URL } = require('url');
const crypto = require('crypto');

const MAX_REDIRECTS = 5;
const REQUEST_TIMEOUT = 15000;

/**
 * 解析图片 URL（处理相对路径）
 * @param {string} src - 原始图片 URL
 * @returns {string|null} 完整的绝对 URL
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
 * @param {string} url - 图片 URL
 * @returns {string} 文件名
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
        if (basename && basename !== '/') {
            // 确保有扩展名
            const ext = path.extname(basename);
            if (ext) return basename;
            return basename + '.png';
        }

        // 使用 hash
        return crypto.createHash('md5').update(url).digest('hex').substring(0, 8) + '.png';
    } catch (e) {
        return crypto.createHash('md5').update(url).digest('hex').substring(0, 8) + '.png';
    }
}

/**
 * 检测图片格式（通过 magic bytes）
 * @param {Buffer} buffer - 图片数据
 * @returns {string} 图片格式: 'png', 'jpg', 'gif', 'bmp', 'webp'
 */
function detectImageType(buffer) {
    if (!buffer || buffer.length < 2) return 'png';

    // JPEG: FF D8
    if (buffer[0] === 0xFF && buffer[1] === 0xD8) return 'jpg';
    // GIF: 47 49 46 38
    if (buffer.length >= 4 && buffer[0] === 0x47 && buffer[1] === 0x49 && buffer[2] === 0x46) return 'gif';
    // BMP: 42 4D
    if (buffer[0] === 0x42 && buffer[1] === 0x4D) return 'bmp';
    // PNG: 89 50 4E 47
    if (buffer.length >= 4 && buffer[0] === 0x89 && buffer[1] === 0x50) return 'png';
    // WEBP: 52 49 46 46 ... 57 45 42 50
    if (buffer.length >= 4 && buffer[0] === 0x52 && buffer[1] === 0x49) return 'webp';

    return 'png'; // 默认
}

/**
 * HTTP 请求（支持重定向）
 * @param {string} url - 请求 URL
 * @param {number} redirectCount - 当前重定向次数
 * @returns {Promise<Buffer>} 响应数据
 */
function httpRequest(url, redirectCount = 0) {
    return new Promise((resolve, reject) => {
        if (redirectCount > MAX_REDIRECTS) {
            reject(new Error('Too many redirects'));
            return;
        }

        const urlObj = new URL(url);
        const client = urlObj.protocol === 'https:' ? https : http;

        const options = {
            hostname: urlObj.hostname,
            path: urlObj.pathname + urlObj.search,
            method: 'GET',
            timeout: REQUEST_TIMEOUT,
            headers: {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Referer': 'https://vip.kingdee.com/'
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
 * @param {string} imgUrl - 图片 URL
 * @param {string} imgDir - 图片保存目录
 * @param {Object} options - 选项
 * @param {boolean} options.skipExisting - 是否跳过已存在的文件
 * @returns {Promise<string|null>} 下载的文件名，失败返回 null
 */
async function downloadImage(imgUrl, imgDir, options = {}) {
    const { skipExisting = true } = options;

    const resolvedUrl = resolveImgUrl(imgUrl);
    if (!resolvedUrl) return null;

    const filename = extractFilenameFromUrl(resolvedUrl);
    const filepath = path.join(imgDir, filename);

    // 检查是否已存在
    if (skipExisting && fs.existsSync(filepath)) {
        const stats = fs.statSync(filepath);
        if (stats.size > 100) return filename;
    }

    try {
        const buffer = await httpRequest(resolvedUrl);

        // 根据实际格式修正扩展名
        const actualType = detectImageType(buffer);
        const currentExt = path.extname(filename).toLowerCase();
        const correctExt = '.' + actualType;

        let finalFilename = filename;
        if (currentExt !== correctExt && currentExt !== '.png') {
            // 如果当前扩展名不正确，修正它
            finalFilename = filename.replace(/\.[^.]+$/, correctExt);
        }

        const finalPath = path.join(imgDir, finalFilename);
        fs.writeFileSync(finalPath, buffer);

        return finalFilename;
    } catch (e) {
        console.error(`下载失败 ${imgUrl}: ${e.message}`);
        return null;
    }
}

/**
 * 批量下载图片
 * @param {string[]} imgUrls - 图片 URL 列表
 * @param {string} imgDir - 图片保存目录
 * @param {Object} options - 选项
 * @returns {Promise<Object>} URL 到文件名的映射
 */
async function downloadImages(imgUrls, imgDir, options = {}) {
    const { delay = 500, ...downloadOptions } = options;
    const results = {};

    for (const url of imgUrls) {
        const filename = await downloadImage(url, imgDir, downloadOptions);
        if (filename) {
            results[url] = filename;
        }
        if (delay > 0) {
            await new Promise(r => setTimeout(r, delay));
        }
    }

    return results;
}

module.exports = {
    resolveImgUrl,
    extractFilenameFromUrl,
    detectImageType,
    httpRequest,
    downloadImage,
    downloadImages
};
