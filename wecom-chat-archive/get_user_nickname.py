#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""获取指定用户的群昵称"""
import requests
import json

# 配置
userid = "wmSlVKEQAAYRaxZ6uk6uMwbzbRADWbFg"
corpid = "wwed3c3fbf8970d699"
secret = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"  # 客户联系密钥

# 获取 access_token（客户联系）
def get_token():
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={secret}"
    resp = requests.get(url, timeout=5)
    data = resp.json()
    if data.get('errcode') == 0:
        return data['access_token']
    else:
        print(f"获取token失败: {data}")
        return None

# 尝试获取外部联系人信息
token = get_token()
if token:
    # 方法1：直接查询外部联系人
    url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/get?access_token={token}&external_userid={userid}"
    resp = requests.get(url, timeout=5)
    data = resp.json()
    print(f"方法1 - 外部联系人API:")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    
    # 方法2：尝试从所有外部群中获取群昵称
    print(f"\n方法2 - 查询外部群成员:")
    url2 = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/list?access_token={token}"
    resp2 = requests.post(url2, json={"status_filter": 0}, timeout=5)
    data2 = resp2.json()
    print(f"群列表: {json.dumps(data2, ensure_ascii=False)}")
