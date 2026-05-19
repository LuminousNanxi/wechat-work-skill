#!/usr/bin/env node
/**
 * 云之家自动回复 - 标记已读
 * 用法: node mark-read.mjs <groupId>
 */

import { join } from 'node:path';
import { homedir } from 'node:os';

const yzjPath = join(homedir(), '.qoderwork/workspace/mp0s3bvwbdugy0z6/node_modules/yzj-chat/src');
const { YzjClient } = await import(join(yzjPath, 'client.mjs'));
const { YzjChat } = await import(join(yzjPath, 'chat.mjs'));
const { loadCookies } = await import(join(yzjPath, 'cookie-store.mjs'));

const groupId = process.argv[2];
if (!groupId) {
  console.error('用法: node mark-read.mjs <groupId>');
  process.exit(1);
}

const client = new YzjClient();
const cached = loadCookies();
if (!cached) { console.error('ERROR: Cookie 不存在'); process.exit(1); }
client.setCookies(cached.cookieStr);

const chat = new YzjChat(client);
await chat.markRead(groupId);
console.log(JSON.stringify({ success: true, groupId }));
