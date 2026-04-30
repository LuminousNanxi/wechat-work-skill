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
url = 'https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid=' + CORPID + '&corpsecret=' + SECRET_CHAT
resp = requests.get(url, timeout=10)
data = resp.json()
print('   Token结果:', data)

if data.get('errcode') == 0:
    access_token = data['access_token']
    print('   Token获取成功')
    
    print('\n2. 检查会话存档 - 获取聊天记录(直接API调用)...')
    # 企业微信会话存档的 API 是通过 SDK 调用的，不是 REST API
    # 但我们可以检查一下这个 secret 对应的应用是什么
    print('   提示: 会话存档需要使用 SDK (WeWorkFinanceSdk.dll)')
    print('   正在使用的 secret 前缀:', SECRET_CHAT[:10], '...')
    
    print('\n3. 建议检查事项:')
    print('   a) 企业微信管理后台 -> 管理工具 -> 会话内容存档')
    print('   b) 确认"开启会话存档"已启用')
    print('   c) 确认存档范围是"全部员工"或包含目标员工')
    print('   d) 确认存档消息类型是"全部"(文本/图片/文件等)')
    print('   e) 确认使用的 secret 是"会话存档"应用的 secret')
    print('   f) 检查 IP 白名单是否包含当前服务器 IP')
else:
    print('   Token获取失败')
    print('   可能原因: secret 错误或已过期')
