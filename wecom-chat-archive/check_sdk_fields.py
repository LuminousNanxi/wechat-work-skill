#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查 SDK 返回的消息中是否有昵称相关字段"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive

archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

target_user = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"

print(f"查找用户 {target_user} 的消息...\n")
for msg in messages:
    if msg.get('from') == target_user:
        print(f"找到消息！seq={msg.get('seq')}")
        print(f"所有字段: {list(msg.keys())}\n")
        
        # 检查所有可能的昵称字段
        name_fields = ['name', 'nickname', 'alias', 'username', 'from_name']
        for field in name_fields:
            if field in msg:
                print(f"  {field}: {msg[field]}")
        
        # 如果有 tolist，检查里面有没有昵称
        if 'tolist' in msg:
            print(f"\n  tolist: {msg['tolist']}")
        
        break
else:
    print("未找到该用户的消息")
