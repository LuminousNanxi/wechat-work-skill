#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
拉取消息并只保存今天的（不管seq）
"""
import sys
import os
import json
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive

# 初始化
archive = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archive.init(
    corpid='wwed3c3fbf8970d699',
    secret='BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU'
)

with open('private_key.pem', 'r') as f:
    private_key = f.read()

# 拉取消息（从seq=0开始，拉取所有）
print('拉取消息（seq=0, limit=1000）...', file=sys.stderr)
messages = archive.get_and_decrypt_messages(
    seq=0,
    limit=1000,
    private_key_pem=private_key
)

if not messages:
    print('未拉取到消息', file=sys.stderr)
    sys.exit(0)

print(f'拉取到 {len(messages)} 条消息', file=sys.stderr)

# 只保留今天的消息
today = datetime.now().strftime('%Y-%m-%d')
today_msgs = []
for msg in messages:
    msgtime = msg.get('msgtime')
    if msgtime:
        try:
            msgtime_val = float(msgtime)
            if len(str(int(msgtime_val))) > 10:
                msgtime_val = msgtime_val / 1000.0
            dt = datetime.fromtimestamp(msgtime_val, tz=timezone(timedelta(hours=8)))
            if dt.strftime('%Y-%m-%d') == today:
                today_msgs.append(msg)
        except:
            pass

print(f'今天的消息: {len(today_msgs)} 条', file=sys.stderr)

if not today_msgs:
    print('今天没有新消息', file=sys.stderr)
    sys.exit(0)

# 按群分组并保存（覆盖模式）
log_dir = r'C:\Users\Administrator\.openclaw\workspace\wecom_logs'
os.makedirs(log_dir, exist_ok=True)

groups = {}
for msg in today_msgs:
    roomid = msg.get('roomid')
    if not roomid:
        continue
    if roomid not in groups:
        groups[roomid] = []
    groups[roomid].append(msg)

# 为每个群保存文件
for roomid, msgs in groups.items():
    # 简化版：先用roomid作为群名
    room_name = roomid[:20]
    
    # 构建消息
    enriched = []
    for msg in msgs:
        new_msg = {}
        new_msg['from_name'] = msg.get('from', '')
        new_msg['content'] = msg.get('text', {}).get('content', '') if msg.get('msgtype') == 'text' else ''
        
        # 时间
        msgtime = msg.get('msgtime')
        if msgtime:
            try:
                msgtime_val = float(msgtime)
                if len(str(int(msgtime_val))) > 10:
                    msgtime_val = msgtime_val / 1000.0
                dt = datetime.fromtimestamp(msgtime_val, tz=timezone(timedelta(hours=8)))
                new_msg['time'] = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                new_msg['time'] = str(msgtime)
        else:
            new_msg['time'] = ''
        
        new_msg['room_name'] = room_name
        enriched.append(new_msg)
    
    # 保存文件（覆盖模式）
    date_str = datetime.now().strftime('%Y-%m-%d')
    filename = f'{room_name}_{date_str}.json'
    filepath = os.path.join(log_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(enriched, f, ensure_ascii=False, indent=2)
    
    print(f'已保存 {len(enriched)} 条消息到: {filename}', file=sys.stderr)

print('完成！', file=sys.stderr)
