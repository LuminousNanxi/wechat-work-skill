#!/usr/bin/env python3
import sys, json, os
sys.path.insert(0, 'scripts')
from wecom_chat_archive import WeComChatArchive

# 加载配置
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)
with open('scripts/private_key.pem', 'r', encoding='utf-8') as f:
    private_key = f.read()

# 初始化SDK
archive = WeComChatArchive(dll_path='scripts/WeWorkFinanceSdk.dll')
archive.init(config['corpid'], config['secret'])

# 从seq=21开始拉取10条（查看最新消息）
messages = archive.get_and_decrypt_messages(seq=21, limit=10, private_key_pem=private_key)

print(f'SDK返回消息数: {len(messages)}')
if messages:
    print(f'seq范围: {min(m.get("_seq",0) for m in messages)} - {max(m.get("_seq",0) for m in messages)}')
    print()
    print('所有消息详情:')
    for m in messages:
        msgtype = m.get('msgtype', '?')
        roomid = m.get('roomid', '私聊')
        from_user = m.get('from', '?')
        content = ''
        if msgtype == 'text' and m.get('text'):
            content = m['text'].get('content', '')[:30]
        print(f'seq={m.get("_seq")}, room={roomid[-10:] if len(roomid)>10 else roomid}, from={from_user}, type={msgtype}, content={content}')
