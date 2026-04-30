#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比两个群的API调用结果"""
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

# 测试两个群
rooms = {
    "企业微信群聊测试": "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg",
    "群组2群": "wrSlVKEQAA994yrjMwOMgLhrPwxU9i"
}

for name, roomid in rooms.items():
    print(f"\n{'='*50}")
    print(f"群名: {name}")
    print(f"roomid: {roomid}")
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
    resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
    data = resp.json()
    
    print(f"API返回: errcode={data.get('errcode')}, errmsg={data.get('errmsg')}")
    
    if data.get('errcode') == 0:
        group_chat = data.get('group_chat', {})
        member_list = group_chat.get('member_list', [])
        print(f"群名称: {group_chat.get('name')}")
        print(f"成员数量: {len(member_list)}")
        print("前3个成员:")
        for i, member in enumerate(member_list[:3]):
            print(f"  {i+1}. userid={member.get('userid')}, type={member.get('type')}, group_nickname={member.get('group_nickname', '(空)')}")
    else:
        print(f"调用失败: {data.get('errmsg')}")
