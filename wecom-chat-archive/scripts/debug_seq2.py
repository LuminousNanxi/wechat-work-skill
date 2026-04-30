#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive

# 初始化
archive = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archive.init('wwed3c3fbf8970d699', 'BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU')

with open('private_key.pem', 'r') as f:
    private_key = f.read()

print('测试：检查消息中的 seq 字段...')
messages = archive.get_and_decrypt_messages(
    seq=26,
    limit=10,
    private_key_pem=private_key
)

if messages:
    print(f'拉取到 {len(messages)} 条消息')
    print('\n前3条消息的字段和值：')
    for i, msg in enumerate(messages[:3]):
        print(f'\n消息 {i+1}:')
        print(f'  所有字段: {list(msg.keys())}')
        print(f'  seq 字段值: {msg.get("seq")}')
        print(f'  msgtime 字段值: {msg.get("msgtime")}')
else:
    print('未拉取到消息')
