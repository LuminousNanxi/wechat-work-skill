#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import json
import requests

# 配置
CORPID = 'wwed3c3fbf8970d699'
SECRET_CHAT = 'BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU'

print('1. 检查 Token 获取...')
url = f'https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_CHAT}'
resp = requests.get(url, timeout=10)
data = resp.json()
print(f'   Token结果: {data}')

if data.get('errcode') == 0:
    access_token = data['access_token']
    print(f'   ✅ Token获取成功')
    
    print('\n2. 检查应用权限（尝试调用会话存档接口）...')
    # 直接调用企业微信会话存档接口（不使用SDK）
    # 先尝试获取会话存档的回调URL（如果配置了的话）
    url2 = f'https://qyapi.weixin.qq.com/cgi-bin/msgaudit/groupchat_get'
    headers = {'Content-Type': 'application/json'}
    body = {
        "access_token": access_token,
        "limit": 10
    }
    
    resp2 = requests.post(url2, json=body, headers=headers, timeout=10)
    data2 = resp2.json()
    print(f'   群聊查询返回: {data2}')
    
    print('\n3. 检查会话存档配置...')
    url3 = f'https://qyapi.weixin.qq.com/cgi-bin/msgaudit/get_audit_robot_info?access_token={access_token}'
    resp3 = requests.get(url3, timeout=10)
    data3 = resp3.json()
    print(f'   审计机器人信息: {data3}')
else:
    print('   ❌ Token获取失败')
