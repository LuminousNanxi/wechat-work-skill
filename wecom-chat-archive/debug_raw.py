#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调试脚本：检查SDK返回的所有消息"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive, ctypes, json
from datetime import datetime, timezone, timedelta

archive = WeComChatArchive()

# 直接调用SDK获取原始数据
print("正在获取消息...", file=sys.stderr)
raw_data = archive.get_chat_data(seq=0, limit=1000)

if not raw_data or 'chatdata' not in raw_data:
    print("未获取到数据", file=sys.stderr)
    sys.exit(1)

messages = raw_data['chatdata']
print(f"SDK返回 {len(messages)} 条消息", file=sys.stderr)

# 保存所有消息的摘要到文件
tz = timezone(timedelta(hours=8))
output_file = r"C:\Users\Administrator\.openclaw\workspace\wecom_logs\sdk_raw_summary.txt"

with open(output_file, 'w', encoding='utf-8') as f:
    f.write(f"Total messages: {len(messages)}\n\n")
    
    # 重点查看 seq 20+ 的消息
    f.write("=== Messages with seq >= 20 ===\n")
    for msg in messages:
        seq = msg.get('seq', 0)
        if seq >= 20:
            t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
            roomid = msg.get('roomid', 'N/A')
            msgtype = msg.get('msgtype', 'N/A')
            content = ''
            if msgtype == 'text' and 'text' in msg:
                content = msg['text'].get('content', '')[:50]
            
            f.write(f"seq={seq} | {t.strftime('%H:%M:%S')} | room={roomid[:20]} | type={msgtype} | {content}\n")

print(f"摘要已保存到: {output_file}", file=sys.stderr)
