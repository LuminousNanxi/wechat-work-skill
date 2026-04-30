#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查找用户所在的群并获取昵称"""
import sys
sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

from wecom_chat_archive import WeComChatArchive
import json
from datetime import datetime, timezone, timedelta

# 初始化
archive = WeComChatArchive()
archive.init("wwed3c3fbf8970d699", "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU")

# 读取私钥
with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\private_key.pem", 'r') as f:
    private_key = f.read()

# 获取解密后的消息
print("正在获取消息...", file=sys.stderr)
messages = archive.get_and_decrypt_messages(seq=0, limit=1000, private_key_pem=private_key)

target_user = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"
target_room = None

# 查找该用户发送的消息，获取roomid
for msg in messages:
    if msg.get('from') == target_user:
        target_room = msg.get('roomid')
        print(f"找到用户消息！roomid: {target_room}", file=sys.stderr)
        break

if not target_room:
    print(f"未找到用户 {target_user} 的消息", file=sys.stderr)
    sys.exit(1)

# 使用外部群API获取群成员
token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid=wwed3c3fbf8970d699&corpsecret=7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"
import requests
resp = requests.get(token_url, timeout=5)
token = resp.json().get('access_token')

if token:
    url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
    resp = requests.post(url, json={"chat_id": target_room}, timeout=5)
    data = resp.json()
    print(f"群信息: {json.dumps(data, ensure_ascii=False, indent=2)}", file=sys.stderr)
    
    if data.get('errcode') == 0:
        member_list = data.get('group_chat', {}).get('member_list', [])
        for member in member_list:
            if member.get('userid') == target_user:
                print(f"\n找到用户！")
                print(f"  userid: {member.get('userid')}")
                print(f"  type: {member.get('type')}")
                print(f"  group_nickname: {member.get('group_nickname', '(空)')}")
                print(f"  name: {member.get('name', '(空)')}")
                break
        else:
            print(f"\n群成员列表中未找到该用户")
    else:
        print(f"获取群信息失败: {data.get('errmsg')}")
