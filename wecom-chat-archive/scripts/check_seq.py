#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive
import json

# 初始化
archive = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archive.init(
    corpid='wwed3c3fbf8970d699',
    secret='BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU'
)

# 读取私钥
with open('private_key.pem', 'r') as f:
    private_key_pem = f.read()

print('测试：检查拉取的消息是否有 seq 字段...')
messages = archive.get_and_decrypt_messages(
    seq=0,
    limit=10,
    private_key_pem=private_key_pem
)

if messages:
    print(f'拉取到 {len(messages)} 条消息')
    print('\n前3条消息的字段:')
    for i, msg in enumerate(messages[:3]):
        print(f'{i+1}. seq={msg.get("seq")}, msgtime={msg.get("msgtime")}')
        print(f'   字段列表: {list(msg.keys())}')
else:
    print('未拉取到消息')
