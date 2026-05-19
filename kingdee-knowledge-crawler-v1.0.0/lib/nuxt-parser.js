/**
 * NUXT SSR 数据解析工具
 */

/**
 * 解析 NUXT 数据
 * @param {string} html - 页面 HTML
 * @returns {Object} 解析后的 NUXT 数据对象
 */
function parseNuxtData(html) {
    const match = html.match(/window\.__NUXT__\s*=\s*(.*?);?\s*<\/script>/s);
    if (!match) {
        throw new Error('无法找到 NUXT 数据 (window.__NUXT__)');
    }

    try {
        // 使用 JSON.parse 解析 NUXT 数据
        const data = JSON.parse(match[1]);
        return data;
    } catch (e) {
        throw new Error(`解析 NUXT 数据失败: ${e.message}`);
    }
}

/**
 * 从 NUXT 数据中提取知识库信息
 * @param {Object} nuxtData - 解析后的 NUXT 数据
 * @returns {Object|null} 知识库信息
 */
function extractKnowledgeInfo(nuxtData) {
    const knowledge = nuxtData?.data?.[0]?.knowledge;
    if (!knowledge) return null;

    return {
        id: knowledge.id,
        title: knowledge.title,
        content: knowledge.content,
        knowledgeSpecial: knowledge.knowledgeSpecial || []
    };
}

/**
 * 从 NUXT 数据中提取模块信息
 * @param {Object} nuxtData - 解析后的 NUXT 数据
 * @returns {Object|null} 模块信息
 */
function extractModuleInfo(nuxtData) {
    const special = nuxtData?.data?.[0]?.knowledgeSpecial;
    if (!special) return null;

    return {
        id: special.id,
        name: special.name,
        categoryList: special.categoryList || []
    };
}

/**
 * 递归提取分类树中的所有文章
 * @param {Array} categoryList - 分类列表
 * @param {Array} parentPath - 父级路径
 * @returns {Array} 文章列表
 */
function extractArticlesFromCategories(categoryList, parentPath = []) {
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
                    topCategory: currentPath[0] || '未分类',
                    // 保留原始数据以便后续使用
                    _raw: k
                });
            }
        }

        // 递归处理子分类
        if (cat.children && cat.children.length > 0) {
            articles.push(...extractArticlesFromCategories(cat.children, currentPath));
        }
    }

    return articles;
}

/**
 * 按顶级分类分组文章
 * @param {Array} articles - 文章列表
 * @returns {Object} 分类到文章数组的映射
 */
function groupByCategory(articles) {
    const groups = {};

    for (const article of articles) {
        const cat = article.topCategory;
        if (!groups[cat]) groups[cat] = [];
        groups[cat].push(article);
    }

    return groups;
}

/**
 * 分离大小分类
 * @param {Object} categoryGroups - 分类分组
 * @param {number} threshold - 小分类阈值
 * @returns {Object} { large, small } 大分类和小分类
 */
function separateCategories(categoryGroups, threshold = 5) {
    const large = [];
    const small = [];

    for (const [name, articles] of Object.entries(categoryGroups)) {
        if (articles.length <= threshold) {
            small.push(...articles);
        } else {
            large.push({ name, articles });
        }
    }

    return { large, small };
}

module.exports = {
    parseNuxtData,
    extractKnowledgeInfo,
    extractModuleInfo,
    extractArticlesFromCategories,
    groupByCategory,
    separateCategories
};
