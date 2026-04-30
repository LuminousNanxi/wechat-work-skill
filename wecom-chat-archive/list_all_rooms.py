#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出 SDK 返回的所有唯一 roomid"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

# 统计所有唯一的 roomid
roomids = {}
for msg in messages:
    roomid = msg.get('roomid')
    if roomid:
        if roomid not in roomids:
            roomids[roomid] = {
                'count': 0,
                'sample_user': msg.get('from', 'N/A'),
                'sample_time': msg.get('msgtime', 0)
            }
        roomids[roomid]['count'] += 1

print(f"共找到 {len(roomids)} 个不同的 roomid:")
for roomid, info in roomids.items():
    print(f"\nroomid: {roomid}")
    print(f"  消息数: {info['count']}")
    print(f"  样本发送者: {info['sample_user']}")
