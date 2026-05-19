#!/usr/bin/env node
/**
 * 云之家自动回复 - 知识库搜索
 * 用法: node search-kb.mjs <关键词1> [关键词2] ...
 * 在 ERP 知识库（40000+篇文档）中搜索相关内容
 * 输出: 匹配的知识库内容摘要（JSON）
 */

import { execSync } from 'node:child_process';

const keywords = process.argv.slice(2);
if (keywords.length === 0) {
  console.log(JSON.stringify({ results: [], error: '未提供搜索关键词' }));
  process.exit(0);
}

const KB_DIR = '/Users/zhoujunying/.qoderwork/workspace/mn73u3sd123r6rps/erp_knowledge_base_multi';
const MAX_RESULTS = 3;
const MAX_EXCERPT_LEN = 500;

const results = [];

function parseDocsLine(line) {
  // 解析 _DOCS['id']='<content>' 格式
  const match = line.match(/_DOCS\['([^']+)'\]='(.+)/);
  if (!match) return null;
  
  const docId = match[1];
  let html = match[2];
  // 去掉末尾的 '
  if (html.endsWith("'")) html = html.slice(0, -1);
  // 反转义
  html = html.replace(/\\n/g, '\n').replace(/\\'/g, "'").replace(/\\"/g, '"');
  
  // 提取标题
  const titleMatch = html.match(/<h2[^>]*class="doc-title"[^>]*>([^<]+)<\/h2>/);
  const title = titleMatch ? titleMatch[1].trim() : docId;
  
  // 提取厂商/模块
  const metaMatch = html.match(/<div[^>]*class="doc-meta"[^>]*>([^<]+)<\/div>/);
  const meta = metaMatch ? metaMatch[1].trim() : '';
  
  // 提取纯文本
  const plainText = html
    .replace(/<img[^>]*>/gi, '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  
  return { docId, title, meta, plainText };
}

// 搜索关键词
const keyword = keywords.join('.*');

try {
  const grepCmd = `grep -rh "${keywords[0]}" "${KB_DIR}/" 2>/dev/null | head -10`;
  const grepOutput = execSync(grepCmd, { 
    encoding: 'utf8', 
    timeout: 15000, 
    shell: '/bin/bash',
    maxBuffer: 1024 * 1024 * 5 // 5MB buffer
  }).trim();
  
  if (!grepOutput) {
    console.log(JSON.stringify({ results: [], keywords }));
    process.exit(0);
  }

  const lines = grepOutput.split('\n');
  
  for (const line of lines) {
    if (results.length >= MAX_RESULTS) break;
    
    const doc = parseDocsLine(line);
    if (!doc) continue;
    
    // 如果有多个关键词，检查是否都匹配
    if (keywords.length > 1) {
      const allMatch = keywords.every(kw => doc.plainText.includes(kw));
      if (!allMatch) continue;
    }
    
    // 提取关键词附近的摘要
    let excerpt = '';
    const idx = doc.plainText.indexOf(keywords[0]);
    if (idx >= 0) {
      const start = Math.max(0, idx - 50);
      const end = Math.min(doc.plainText.length, idx + MAX_EXCERPT_LEN);
      excerpt = doc.plainText.substring(start, end).trim();
    } else {
      excerpt = doc.plainText.substring(0, MAX_EXCERPT_LEN).trim();
    }
    
    results.push({
      title: doc.title,
      meta: doc.meta,
      excerpt,
    });
  }
} catch (e) {
  // 搜索失败不报错
}

console.log(JSON.stringify({ results, keywords }, null, 2));
