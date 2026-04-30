#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 filter_and_enrich 后检查消息数量"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
import json

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

print(f"SDK 返回: {len(messages)} 条消息")

# 模拟 filter_and_enrich 的过滤逻辑
external_messages = []
for msg in messages:
    roomid = msg.get('roomid')
    if not roomid:
        continue
    
    # 简单判断：通过 roomid 前缀或已知群
    if roomid in ["wrSlVKEQAArKB7pl1YiXZELwVnjmxByg", "wrSlVKEQAA994yrjMwOMgLhrPwxU9iLA"]:
        external_messages.append(msg)

print(f"过滤后外部群消息: {len(external_messages)} 条")

# 按群分组
groups = {}
for msg in external_messages:
    roomid = msg.get('roomid')
    if roomid not in groups:
        groups[roomid] = 0
    groups[roomid] += 1

print("\n各群消息数:")
for roomid, count in groups.items():
    print(f"  {roomid[:20]}...: {count} 条")
