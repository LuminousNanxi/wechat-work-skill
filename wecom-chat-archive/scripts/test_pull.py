#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive

# 初始化 - 正确的方式
archiver = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archiver.init(
    corpid='wwed3c3fbf8970d699',
    secret='BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU'
)

# 设置私钥路径（如果 SDK 需要）
if hasattr(archiver, 'set_private_key'):
    archiver.set_private_key('private_key.pem')

print('测试1: 从 seq=26 拉取...')
msgs = archiver.get_chat_data(seq=26, limit=100)
print(f'返回消息数: {len(msgs)}')

if msgs:
    print('最新消息:')
    for i, msg in enumerate(msgs[:3]):
        send_time = msg.get('send_time', 'N/A')
        msgtype = msg.get('msgtype', 'N/A')
        print(f'  {i+1}. 时间: {send_time}, 类型: {msgtype}')
else:
    print('未返回消息，尝试 seq=0...')
    msgs2 = archiver.get_chat_data(seq=0, limit=100)
    print(f'seq=0 返回消息数: {len(msgs2)}')
    if msgs2:
        print('seq=0 最新消息:')
        for i, msg in enumerate(msgs2[:3]):
            send_time = msg.get('send_time', 'N/A')
            print(f'  {i+1}. 时间: {send_time}')

print('\n测试2: 检查今天(2026-04-30)是否有消息...')
# 尝试更大的seq范围
for test_seq in [1, 10, 20, 26, 30]:
    msgs = archiver.get_chat_data(seq=test_seq, limit=10)
    if msgs:
        print(f'seq={test_seq}: 找到 {len(msgs)} 条消息')
        break
else:
    print('所有seq测试均未返回消息')
