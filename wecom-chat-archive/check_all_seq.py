#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直接检查SDK返回的原始数据"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
from datetime import datetime, timezone, timedelta

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

print("正在获取原始数据...", file=sys.stderr)
raw_data = archive.get_chat_data(seq=0, limit=1000)

if not raw_data or 'chatdata' not in raw_data:
    print("未获取到数据", file=sys.stderr)
    sys.exit(1)

messages = raw_data['chatdata']
print(f"SDK返回 {len(messages)} 条消息", file=sys.stderr)

# 保存所有消息的摘要
tz = timezone(timedelta(hours=8))
output_file = r"C:\Users\Administrator\.openclaw\workspace\wecom_logs\sdk_seq_check.txt"

with open(output_file, 'w', encoding='utf-8') as f:
    f.write(f"Total: {len(messages)}\n\n")
    
    # 按seq排序
    messages_sorted = sorted(messages, key=lambda x: x.get('seq', 0))
    
    f.write("=== All messages (seq, time, roomid) ===\n")
    for msg in messages_sorted:
        seq = msg.get('seq', 0)
        msgtime = msg.get('msgtime', 0)
        if msgtime:
            t = datetime.fromtimestamp(msgtime/1000, tz=tz)
            time_str = t.strftime('%H:%M:%S')
        else:
            time_str = 'N/A'
        roomid = msg.get('roomid', 'N/A')
        f.write(f"seq={seq:3d} | {time_str} | {roomid[:30]}\n")
    
    # 特别标记目标群的消息
    target_room = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"
    f.write(f"\n=== Messages from target room: {target_room} ===\n")
    count = 0
    for msg in messages_sorted:
        if msg.get('roomid') == target_room:
            count += 1
            seq = msg.get('seq', 0)
            t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
            f.write(f"seq={seq:3d} | {t.strftime('%H:%M:%S')} | {msg.get('from')}\n")
    f.write(f"Total: {count} messages from target room\n")

print(f"结果已保存到: {output_file}", file=sys.stderr)
