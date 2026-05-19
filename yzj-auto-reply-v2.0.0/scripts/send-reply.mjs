#!/usr/bin/env node
/**
 * 云之家自动回复 - 发送消息
 * 用法: node send-reply.mjs <groupId> <content> [mentionUserId]
 */

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';

const yzjPath = join(homedir(), '.qoderwork/workspace/mp0s3bvwbdugy0z6/node_modules/yzj-chat/src');
const { YzjClient } = await import(join(yzjPath, 'client.mjs'));
const { YzjChat } = await import(join(yzjPath, 'chat.mjs'));
const { loadCookies } = await import(join(yzjPath, 'cookie-store.mjs'));

const [groupId, content, mentionUserId] = process.argv.slice(2);

if (!groupId || !content) {
  console.error('用法: node send-reply.mjs <groupId> <content> [mentionUserId]');
  process.exit(1);
}

const client = new YzjClient();
const cached = loadCookies();
if (!cached) {
  console.error('ERROR: Cookie 不存在');
  process.exit(1);
}
client.setCookies(cached.cookieStr);

const chat = new YzjChat(client);

const opts = {};
if (mentionUserId) {
  opts.mentionUserIds = [mentionUserId];
}

const result = await chat.sendMessage(groupId, content, opts);
console.log(JSON.stringify({ success: true, result }));
