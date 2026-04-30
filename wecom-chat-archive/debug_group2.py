#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立排查：群组2群的群名和数据来源"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
import json

# 初始化
archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

# 读取私钥
with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

# 获取解密后的消息
print("正在获取消息...", file=sys.stderr)
messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

# 查找群组2群的所有消息
target_room = "wrSlVKEQAA994yrjMwOMgLhrPwxU9i"
group2_msgs = [m for m in messages if m.get('roomid') == target_room]

print(f"\n找到群组2群的消息: {len(group2_msgs)} 条")
if group2_msgs:
    # 检查消息中是否有 room_name 字段
    sample = group2_msgs[0]
    print(f"\n样本消息的字段: {list(sample.keys())}")
    
    if 'room_name' in sample:
        print(f"room_name 字段存在！值: {sample['room_name']}")
        print("结论: 群名来自 SDK 解密后的消息本身！")
    else:
        print("room_name 字段不存在，需要调用 API 获取")
        
    # 检查发送者
    print(f"\n发送者 userid: {group2_msgs[0].get('from')}")
    
    # 尝试查看 SDK 原始返回中是否有 chat_id 字段
    print("\n检查 SDK 返回的原始字段...")
    raw = archive.get_chat_data(seq=0, limit=1000)
    if raw and 'chatdata' in raw:
        for msg in raw['chatdata']:
            if msg.get('roomid') == target_room:
                print(f"原始消息字段: {list(msg.keys())}")
                if 'chatid' in msg:
                    print(f"找到 chatid 字段: {msg['chatid']}")
                break
