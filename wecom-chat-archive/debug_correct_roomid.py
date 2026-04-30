#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用正确的 roomid 排查群组2群"""
import requests
import json

corpid = "wwed3c3fbf8970d699"
secret = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"
correct_roomid = "wrSlVKEQAA994yrjMwOMgLhrPwxU9iLA"  # 正确的 roomid

# 获取 token
token_url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={secret}"
resp = requests.get(token_url, timeout=5)
token = resp.json().get('access_token')

if not token:
    print("获取 token 失败")
    exit(1)

# 用正确的 roomid 调用 API
url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
resp = requests.post(url, json={"chat_id": correct_roomid}, timeout=5)
data = resp.json()

print(f"API 返回: errcode={data.get('errcode')}, errmsg={data.get('errmsg')}")

if data.get('errcode') == 0:
    group_chat = data.get('group_chat', {})
    print(f"群名: {group_chat.get('name')}")
    member_list = group_chat.get('member_list', [])
    print(f"成员数量: {len(member_list)}")
    
    # 查找目标用户
    target_user = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"
    for member in member_list:
        if member.get('userid') == target_user:
            print(f"\n找到目标用户！")
            print(f"  userid: {member.get('userid')}")
            print(f"  type: {member.get('type')}")
            print(f"  group_nickname: {member.get('group_nickname', '(空)')}")
            break
    else:
        print(f"\n未找到目标用户 {target_user}")
        print("所有成员 userid:")
        for member in member_list[:5]:
            print(f"  {member.get('userid')}")
else:
    print(f"调用失败: {data.get('errmsg')}")
