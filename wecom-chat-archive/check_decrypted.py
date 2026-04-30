#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查解密后的所有消息"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
from datetime import datetime, timezone, timedelta

# 初始化
archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

# 读取私钥
with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

print("正在获取并解密消息...", file=sys.stderr)

# 使用get_and_decrypt_messages获取解密后的消息
messages = archive.get_and_decrypt_messages(
    seq=0,
    limit=1000,
    private_key_pem=private_key
)

print(f"解密后共 {len(messages)} 条消息", file=sys.stderr)

# 保存所有消息的摘要
tz = timezone(timedelta(hours=8))
output_file = r"C:\Users\Administrator\.openclaw\workspace\wecom_logs\decrypted_msgs.txt"

with open(output_file, 'w', encoding='utf-8') as f:
    f.write(f"Total: {len(messages)}\n\n")
    
    # 按seq排序
    messages_sorted = sorted(messages, key=lambda x: x.get('seq', 0))
    
    f.write("=== All decrypted messages ===\n")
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
    f.write(f"\n=== Messages from target room ===\n")
    count = 0
    for msg in messages_sorted:
        if msg.get('roomid') == target_room:
            count += 1
            seq = msg.get('seq', 0)
            msgtime = msg.get('msgtime', 0)
            t = datetime.fromtimestamp(msgtime/1000, tz=tz)
            f.write(f"seq={seq:3d} | {t.strftime('%H:%M:%S')} | {msg.get('from')}\n")
    f.write(f"Total: {count} messages from target room\n")

print(f"结果已保存到: {output_file}", file=sys.stderr)
