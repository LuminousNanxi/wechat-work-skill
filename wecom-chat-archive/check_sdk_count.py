#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 SDK 实际拉取的消息数量"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
import json

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

print("正在获取所有消息（seq=0）...", file=sys.stderr)
messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

print(f"SDK 返回: {len(messages)} 条消息", file=sys.stderr)

# 统计两个群的消息数
room1 = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"
room2 = "wrSlVKEQAA994yrjMwOMgLhrPwxU9iLA"

count1 = len([m for m in messages if m.get('roomid') == room1])
count2 = len([m for m in messages if m.get('roomid') == room2])

print(f"企业微信群聊测试: {count1} 条")
print(f"群组2群: {count2} 条")
