#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从群组2群获取指定用户的群昵称"""
import requests
import json

# 配置
corpid = "wwed3c3fbf8970d699"
secret = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"  # 客户联系密钥
userid = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"
roomid = "wrSlVKEQAA994yrjMwOMgLhrPwxU9i"  # 群组2群的roomid

# 获取 access_token
def get_token():
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={secret}"
    resp = requests.get(url, timeout=5)
    data = resp.json()
    if data.get('errcode') == 0:
        return data['access_token']
    else:
        print(f"获取token失败: {data}")
        return None

token = get_token()
if not token:
    exit(1)

# 获取群信息
url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
data = resp.json()

print(f"群信息返回: {json.dumps(data, ensure_ascii=False, indent=2)}")

if data.get('errcode') == 0:
    member_list = data.get('group_chat', {}).get('member_list', [])
    print(f"\n群成员数量: {len(member_list)}")
    for member in member_list:
        if member.get('userid') == userid:
            print(f"\n找到用户！")
            print(f"  userid: {member.get('userid')}")
            print(f"  type: {member.get('type')}")
            print(f"  group_nickname: {member.get('group_nickname', '(空)')}")
            print(f"  name: {member.get('name', '(空)')}")
            break
    else:
        print(f"\n未在群成员列表中找到用户 {userid}")
        print("所有成员userid:")
        for member in member_list:
            print(f"  {member.get('userid')}")
else:
    print(f"获取群信息失败: {data.get('errmsg')}")
