#!/usr/bin/env node
/**
 * 云之家自动回复 - 获取未读消息
 * 输出需要回复的消息列表（JSON 格式）
 * 
 * 使用 getConversations 获取会话列表，通过 unreadCount 判断未读
 * （unreadGroupList API 存在"空指针错误"，不可用）
 */

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';

// 加载 yzj-chat 模块
const yzjPath = join(homedir(), '.qoderwork/workspace/mp0s3bvwbdugy0z6/node_modules/yzj-chat/src');
const { YzjClient } = await import(join(yzjPath, 'client.mjs'));
const { YzjChat } = await import(join(yzjPath, 'chat.mjs'));
const { loadCookies } = await import(join(yzjPath, 'cookie-store.mjs'));

// 初始化客户端
const client = new YzjClient();
const cached = loadCookies();
if (!cached) {
  console.error('ERROR: Cookie 过期或不存在，需要重新登录');
  process.exit(1);
}
client.setCookies(cached.cookieStr);

// 验证 cookie
const myInfoResp = await client.request('/im/api/myinfo');
const myInfoText = await myInfoResp.text();
if (!myInfoText.includes('oId')) {
  console.error('ERROR: Cookie 已失效，需要重新登录');
  process.exit(1);
}

// 提取用户名和ID
const nameMatch = myInfoText.match(/name:\s*'([^']+)'/);
const myName = nameMatch ? nameMatch[1] : '周俊影';
const idMatch = myInfoText.match(/id:\s*'([^']+)'/);
const myId = idMatch ? idMatch[1] : '';
const oIdMatch = myInfoText.match(/oId:\s*'([^']+)'/);
const myOId = oIdMatch ? oIdMatch[1] : '';

const chat = new YzjChat(client);

// 获取今天日期（使用本地时区）
const now = new Date();
const today = `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-${String(now.getDate()).padStart(2,'0')}`;

// 通过会话列表获取未读消息（替代 unreadGroupList 接口）
let unreadList = [];
try {
  const convData = await chat.getConversations({ count: 50 });
  const convList = convData?.list || convData || [];
  unreadList = convList.filter(c => c.unreadCount > 0);
} catch (e) {
  console.error('获取会话列表失败:', e.message);
  console.log(JSON.stringify({ needReply: [], myName }));
  process.exit(0);
}

if (unreadList.length === 0) {
  console.log(JSON.stringify({ needReply: [], myName }));
  process.exit(0);
}

const needReply = [];
let processed = 0;

// 订阅/服务号关键词（不处理这类消息）
const SUBSCRIPTION_KEYWORDS = /(服务号|公众号|订阅|系统通知|打卡提醒|审批提醒|日报提醒|周报提醒|应用通知)/;

for (const conv of unreadList) {
  if (processed >= 5) break; // 最多处理5个会话

  const groupId = conv.groupId;
  const groupName = conv.groupName || '';
  const isPrivate = conv.groupType === 1;

  // 跳过订阅/服务号消息：不拉取、不回复、不标记已读
  if (SUBSCRIPTION_KEYWORDS.test(groupName)) {
    continue;
  }
  // groupType 非 1(私聊) 也非普通群聊的，可能是服务号/订阅
  if (!isPrivate && conv.groupType !== 0 && conv.groupType !== undefined) {
    continue;
  }

  // 获取最近消息
  let messages = [];
  try {
    const msgsData = await chat.getMessages(groupId, { count: 10 });
    messages = msgsData?.list || [];
  } catch (e) {
    continue; // 获取消息失败，跳过
  }

  if (messages.length === 0) continue;

  // 过滤今天的消息
  const todayMsgs = messages.filter(m => (m.sendTime || '').startsWith(today));
  if (todayMsgs.length === 0) continue;

  const lastMsg = todayMsgs[0]; // 最新的消息

  if (isPrivate) {
    // 私聊：最后一条是收到的才回复
    if (lastMsg.direction === 1) continue; // 1=我发的，说明已经回复了
    if (lastMsg.msgType > 10 && lastMsg.msgType !== 23) continue; // 跳过系统消息

    needReply.push({
      groupId,
      groupName,
      type: '私聊',
      messages: todayMsgs.slice(0, 5).map(m => ({
        msgId: m.msgId,
        sender: m.senderName || m.fromUserId,
        senderId: m.fromUserId,
        content: (m.content || '').substring(0, 300),
        time: m.sendTime,
        direction: m.direction === 1 ? '我发的' : '收到的',
        msgType: m.msgType,
      })),
    });
    processed++;
  } else {
    // 群聊：检查是否有人@我
    const atMe = todayMsgs.find(m => {
      if (m.direction === 1) return false; // 我发的不算
      const content = m.content || '';
      // 检查消息内容中是否@了我
      if (content.includes(`@${myName}`)) return true;
      // 检查 param 中的 mention
      try {
        const param = typeof m.param === 'string' ? JSON.parse(m.param) : m.param;
        const mentions = param?.mentionUserIds || param?.atPersons || [];
        if (mentions.includes(myId) || mentions.includes(myOId)) return true;
      } catch {}
      return false;
    });

    if (!atMe) continue;

    // 检查@我之后我是否已经回复过
    const atMeIdx = todayMsgs.indexOf(atMe);
    const afterAtMe = todayMsgs.slice(0, atMeIdx); // 比atMe更新的消息
    const alreadyReplied = afterAtMe.some(m => m.direction === 1);
    if (alreadyReplied) continue;

    needReply.push({
      groupId,
      groupName,
      type: '群聊',
      atMessage: {
        sender: atMe.senderName || atMe.fromUserId,
        senderId: atMe.fromUserId,
        content: (atMe.content || '').substring(0, 300),
      },
      messages: todayMsgs.slice(0, 5).map(m => ({
        msgId: m.msgId,
        sender: m.senderName || m.fromUserId,
        senderId: m.fromUserId,
        content: (m.content || '').substring(0, 300),
        time: m.sendTime,
        direction: m.direction === 1 ? '我发的' : '收到的',
        msgType: m.msgType,
      })),
    });
    processed++;
  }

  // 请求间隔
  await new Promise(r => setTimeout(r, 200));
}

console.log(JSON.stringify({ needReply, myName }, null, 2));
