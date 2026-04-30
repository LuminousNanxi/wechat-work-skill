#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
from datetime import datetime, timezone, timedelta

archive = WeComChatArchive()
# 直接调用SDK获取原始数据
messages = archive.fetch_messages(seq=0, limit=1000)

print(f"SDK returned {len(messages)} messages")

# 查找包含特定时间范围的消息
tz = timezone(timedelta(hours=8))
target_room = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"

print(f"\nMessages from target room (seq 20-30):")
for msg in messages:
    seq = msg.get('seq', 0)
    if seq >= 20 and msg.get('roomid') == target_room:
        t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
        content = ''
        if msg.get('msgtype') == 'text':
            content = msg.get('text', {}).get('content', '')
        print(f"  seq={seq} | {t.strftime('%H:%M:%S')} | {msg.get('from')} | {content}")
