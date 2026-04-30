#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import sys
import os

sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

# 直接调用 SDK
from wecom_chat_archive import WeComChatArchive
import ctypes
from datetime import datetime, timezone, timedelta

archive = WeComChatArchive()
messages = archive.fetch_all_messages(seq=0, limit=1000)

print(f"Total fetched: {len(messages)}")

# 查找企业微信群聊测试的消息
target_room = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"
tz = timezone(timedelta(hours=8))

print(f"\nAll messages from target room:")
count = 0
for msg in messages:
    if msg.get('roomid') == target_room:
        count += 1
        t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
        print(f"  seq={msg.get('seq')} | {t.strftime('%H:%M:%S')} | {msg.get('from')} | {msg.get('msgtype')}")

print(f"\nTotal: {count} messages from target room")
