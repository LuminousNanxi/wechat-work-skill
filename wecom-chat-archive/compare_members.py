#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比两个群成员列表中用户的 type 字段"""
import requests
import json

corpid = "wwed3c3fbf8970d699"
secret = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"

# 获取token
token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={secret}"
resp = requests.get(token_url, timeout=5)
token = resp.json().get('access_token')

if not token:
    print("获取token失败")
    exit(1)

# 两个群的信息
rooms = {
    "企业微信群聊测试": "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg",
    "群组2群": "wrSlVKEQAA994yrjMwOMgLhrPwxU9i"
}

# 要查的用户
users = {
    "キ": "wmSlVKEQAA5hRkSgkSKl853xKI6o958A",  # 企业微信群聊测试
    "目标用户": "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"  # 群组2群
}

for room_name, roomid in rooms.items():
    print(f"\n{'='*60}")
    print(f"群名: {room_name}")
    print(f"roomid: {roomid}")
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
    resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
    data = resp.json()
    
    if data.get('errcode') != 0:
        print(f"API调用失败: {data.get('errmsg')}")
        continue
    
    member_list = data.get('group_chat', {}).get('member_list', [])
    print(f"成员数量: {len(member_list)}")
    
    # 查找两个用户
    for display_name, userid in users.items():
        found = False
        for member in member_list:
            if member.get('userid') == userid:
                print(f"\n找到用户: {display_name}")
                print(f"  userid: {userid}")
                print(f"  type: {member.get('type')}")
                print(f"  group_nickname: {member.get('group_nickname', '(空)')}")
                found = True
                break
        if not found:
            print(f"\n未找到用户: {display_name} ({userid})")
