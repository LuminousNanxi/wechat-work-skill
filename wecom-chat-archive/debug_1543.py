#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")
from wecom_chat_archive import WeComChatArchive
from datetime import datetime, timezone, timedelta

archive = WeComChatArchive()
messages = archive.fetch_messages(seq=0, limit=1000)

print(f"Total messages fetched: {len(messages)}")

# 查找企业微信群聊测试的消息
target_room = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"
tz = timezone(timedelta(hours=8))

print(f"\nMessages from room {target_room}:")
count = 0
for msg in messages:
    if msg.get('roomid') == target_room:
        count += 1
        t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
        print(f"  {t.strftime('%H:%M:%S')} - seq={msg.get('seq', 'N/A')} - {msg.get('from', 'N/A')}")

print(f"\nTotal: {count} messages")
