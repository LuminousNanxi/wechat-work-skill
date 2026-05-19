#!/usr/bin/env node
/**
 * 云之家消息守护进程 - 终极省 token 版
 * 
 * 架构：
 * - 简单消息（闲聊/寒暄/确认）→ 本地模板直接回复（零 token）
 * - 专业消息（产品/业务/技术）→ 写 pending 文件，等 AI 处理
 * 
 * 用法：
 *   node watcher.mjs          # 前台运行（调试）
 *   node watcher.mjs --once   # 仅执行一次
 */

import { readFileSync, writeFileSync, existsSync, unlinkSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';
import { execSync } from 'node:child_process';

const HOME = homedir();
const PENDING_FILE = join(HOME, '.yzj-chat/pending-messages.json');
const SCRIPTS_DIR = join(HOME, '.qoderwork/skills/yzj-auto-reply/scripts');
const NODE_PATH = join(HOME, '.local/node/bin/node');
const POLL_INTERVAL = 20 * 60 * 1000; // 20 分钟

// 确保目录存在
const yzjDir = join(HOME, '.yzj-chat');
if (!existsSync(yzjDir)) mkdirSync(yzjDir, { recursive: true });

// 订阅/服务号关键词（不处理、不回复、不标记已读）
const SUBSCRIPTION_KEYWORDS = /(服务号|公众号|订阅|系统通知|打卡提醒|审批提醒|日报提醒|周报提醒|应用通知)/;

function isSubscription(groupName) {
  return SUBSCRIPTION_KEYWORDS.test(groupName || '');
}

// ====== 简单消息分类规则 ======

/** 纯表情/贴图消息 */
function isEmojiOnly(content) {
  const cleaned = content.replace(/\[[\u4e00-\u9fa5\w]+\]/g, '').trim();
  return cleaned.length === 0;
}

/** 问候类 */
const GREETINGS = /^(你好|您好|嗨|hi|hello|hey|早|早上好|下午好|晚上好|在吗|在不在|忙吗|忙不忙)\s*[?？!！。.]*$/i;

/** 简单确认类 */
const CONFIRMATIONS = /^(好的|好|ok|收到|嗯|嗯嗯|哦|了解|明白|知道了|谢谢|感谢|辛苦了|辛苦|没事|没关系|不客气|行|可以)\s*[~。.!！]*$/i;

/** 简单反问/寒暄类 */
const SMALL_TALK = /^(你呢|你也是|哈哈|哈哈哈|lol|233|666|厉害|牛|不错|是的|对|对的|是啊|也是)\s*[~。.!！]*$/i;

/** 无需回复的消息 */
const NO_REPLY_NEEDED = /^(嗯|哦|ok|好|行)\s*$/i;

/**
 * 判断消息是否属于"简单消息"，并返回模板回复
 * @returns {string|null} 模板回复内容，null 表示需要 AI 处理
 */
function getSimpleReply(content, context) {
  if (!content) return null;
  const text = content.trim();

  // 纯表情 → 不回复（标记已读即可）
  if (isEmojiOnly(text)) return '__MARK_READ_ONLY__';

  // 简单确认类 → 不回复
  if (NO_REPLY_NEEDED.test(text)) return '__MARK_READ_ONLY__';
  if (CONFIRMATIONS.test(text)) return '__MARK_READ_ONLY__';

  // 问候类 → 模板回复
  if (GREETINGS.test(text)) {
    const hour = new Date().getHours();
    if (hour < 12) return '早上好，有什么事吗？';
    if (hour < 18) return '你好，有什么事吗？';
    return '你好，有什么需要帮忙的吗？';
  }

  // 寒暄类 → 简单回应
  if (SMALL_TALK.test(text)) {
    const replies = ['哈哈是的', '对，确实', '嗯嗯'];
    return replies[Math.floor(Math.random() * replies.length)];
  }

  // "在吗" 系列
  if (/^在吗[?？]*$/.test(text)) return '在的，什么事？';
  if (/^忙吗[?？]*$/.test(text)) return '还好，你说。';

  // 含具体问题关键词 → 交给 AI
  return null;
}

/**
 * 发送消息（本地直接调用）
 */
function sendReply(groupId, content, mentionUserId) {
  try {
    let cmd = `"${NODE_PATH}" "${join(SCRIPTS_DIR, 'send-reply.mjs')}" "${groupId}" "${content.replace(/"/g, '\\"')}"`;
    if (mentionUserId) cmd += ` "${mentionUserId}"`;
    const output = execSync(cmd, {
      encoding: 'utf8', timeout: 15000, shell: '/bin/bash', maxBuffer: 1024 * 1024,
      env: { ...process.env, PATH: `${join(HOME, '.local/node/bin')}:/usr/bin:/bin`, NODE_TLS_REJECT_UNAUTHORIZED: '0' }
    });
    return output.includes('"success":true');
  } catch (e) {
    console.error(`[${ts()}] 发送失败: ${e.message?.substring(0, 100)}`);
    return false;
  }
}

/**
 * 标记已读
 */
function markRead(groupId) {
  try {
    execSync(
      `"${NODE_PATH}" "${join(SCRIPTS_DIR, 'mark-read.mjs')}" "${groupId}"`,
      { encoding: 'utf8', timeout: 10000, shell: '/bin/bash', maxBuffer: 1024 * 1024,
        env: { ...process.env, PATH: `${join(HOME, '.local/node/bin')}:/usr/bin:/bin`, NODE_TLS_REJECT_UNAUTHORIZED: '0' } }
    );
  } catch {}
}

/**
 * 执行一次完整检查
 */
async function checkOnce() {
  try {
    // 1. 检查未读消息
    const checkOutput = execSync(
      `"${NODE_PATH}" "${join(SCRIPTS_DIR, 'check-unread.mjs')}" 2>/dev/null`,
      { encoding: 'utf8', timeout: 30000, shell: '/bin/bash', maxBuffer: 1024 * 1024 }
    ).trim();

    let data;
    try {
      data = JSON.parse(checkOutput);
    } catch {
      console.log(`[${ts()}] check-unread 输出解析失败，跳过`);
      return;
    }

    const needReply = data.needReply || [];
    if (needReply.length === 0) {
      if (existsSync(PENDING_FILE)) unlinkSync(PENDING_FILE);
      console.log(`[${ts()}] 无未读消息`);
      return;
    }

    console.log(`[${ts()}] 发现 ${needReply.length} 条待回复消息，开始分类处理...`);

    // 2. 分类处理每个会话
    const pendingForAI = []; // 需要 AI 处理的

    for (const conv of needReply) {
      // 订阅/服务号消息：不处理、不回复、不标记已读
      if (isSubscription(conv.groupName)) {
        console.log(`[${ts()}] [${conv.groupName}] 订阅/服务号消息，跳过处理`);
        continue;
      }

      const lastReceived = conv.messages?.find(m => m.direction === '收到的');
      const content = lastReceived?.content || conv.atMessage?.content || '';
      const senderId = lastReceived?.senderId || conv.atMessage?.senderId || '';
      const isGroup = conv.type === '群聊';

      // 尝试用模板回复
      const simpleReply = getSimpleReply(content, conv.messages);

      if (simpleReply === '__MARK_READ_ONLY__') {
        // 只需标记已读，不回复
        markRead(conv.groupId);
        console.log(`[${ts()}] [${conv.groupName}] 简单消息，仅标记已读`);
        continue;
      }

      if (simpleReply) {
        // 本地模板回复（零 token）
        const mentionId = isGroup ? senderId : undefined;
        const sent = sendReply(conv.groupId, simpleReply, mentionId);
        if (sent) {
          markRead(conv.groupId);
          console.log(`[${ts()}] [${conv.groupName}] 模板回复: "${simpleReply}"`);
        }
        continue;
      }

      // 需要 AI 处理 → 先发占位回复，再搜索知识库写 pending
      // 先发一条"收到"避免已读不回
      const holdReply = '收到，我看下稍后回复你';
      const holdMentionId = isGroup ? senderId : undefined;
      sendReply(conv.groupId, holdReply, holdMentionId);

      const keywords = extractKeywords(content);
      let kbResults = [];
      if (keywords.length > 0) {
        try {
          const kbOutput = execSync(
            `"${NODE_PATH}" "${join(SCRIPTS_DIR, 'search-kb.mjs')}" ${keywords.map(k => `"${k}"`).join(' ')} 2>/dev/null`,
            { encoding: 'utf8', timeout: 20000, shell: '/bin/bash', maxBuffer: 1024 * 1024 * 5 }
          ).trim();
          const kbData = JSON.parse(kbOutput);
          kbResults = kbData.results || [];
        } catch {}
      }

      pendingForAI.push({
        ...conv,
        keywords,
        kbResults: kbResults.slice(0, 3),
      });
      console.log(`[${ts()}] [${conv.groupName}] 专业问题，已回复"收到"，交给 AI 处理`);
    }

    // 3. 写 pending 文件（仅 AI 需要处理的）
    if (pendingForAI.length > 0) {
      writeFileSync(PENDING_FILE, JSON.stringify({
        timestamp: new Date().toISOString(),
        items: pendingForAI,
      }, null, 2), 'utf8');
      console.log(`[${ts()}] ${pendingForAI.length} 条专业消息待 AI 处理`);
    } else {
      // 全部本地处理完了，清理 pending 文件
      if (existsSync(PENDING_FILE)) unlinkSync(PENDING_FILE);
    }

  } catch (e) {
    if (e.message?.includes('Cookie 过期') || e.message?.includes('Cookie 已失效')) {
      console.error(`[${ts()}] Cookie 已过期，需要重新登录`);
    } else {
      console.error(`[${ts()}] 检查出错: ${e.message}`);
    }
  }
}

/**
 * 从消息内容中提取关键词
 */
function extractKeywords(content) {
  if (!content) return [];
  let clean = content
    .replace(/@[\u4e00-\u9fa5\w]+/g, '')
    .replace(/\[[\u4e00-\u9fa5\w]+\]/g, '')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[^\u4e00-\u9fa5a-zA-Z0-9\s]/g, ' ')
    .trim();
  if (!clean) return [];
  const words = clean.split(/\s+/).filter(w => {
    if (/^[\u4e00-\u9fa5]{2,}$/.test(w)) return true;
    if (/^[a-zA-Z]{3,}$/.test(w)) return true;
    return false;
  });
  return [...new Set(words)].slice(0, 3);
}

function ts() {
  return new Date().toLocaleTimeString('zh-CN', { hour12: false });
}

// 主逻辑
const args = process.argv.slice(2);
if (args.includes('--once')) {
  await checkOnce();
} else {
  console.log(`[${ts()}] 云之家守护进程启动（智能分类模式），轮询间隔 ${POLL_INTERVAL / 1000}s`);
  await checkOnce();
  setInterval(checkOnce, POLL_INTERVAL);
}
