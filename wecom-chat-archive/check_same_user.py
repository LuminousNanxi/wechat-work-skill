#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查两个群中同一个微信号的 userid 是否相同"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
import json

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

# 两个群的 roomid
room1 = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"  # 企业微信群聊测试
room2 = "wrSlVKEQAA994yrjMwOMgLhrPwxU9iLA"  # 群组2群

print("=" * 60)
print("群1: 企业微信群聊测试")
print("=" * 60)
for msg in messages:
    if msg.get('roomid') == room1 and msg.get('from_name') == 'キ':
        print(f"找到 'キ' 的消息:")
        print(f"  from: {msg.get('from')}")
        print(f"  from_name: {msg.get('from_name')}")
        break

print("\n" + "=" * 60)
print("群2: 群组2群")
print("=" * 60)
target_user = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"
for msg in messages:
    if msg.get('from') == target_user:
        print(f"找到目标用户的消息:")
        print(f"  from: {msg.get('from')}")
        print(f"  from_name: {msg.get('from_name')}")
        break

# 检查群2群所有消息的 from 字段
print("\n群2群所有发送者:")
userids = set()
for msg in messages:
    if msg.get('roomid') == room2:
        userids.add(msg.get('from'))

for uid in userids:
    print(f"  {uid}")
