#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive
import json

# 初始化
archive = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archive.init('wwed3c3fbf8970d699', 'BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU')

print('检查 get_chat_data 返回的原始数据结构...')
raw = archive.get_chat_data(seq=26, limit=5)

if raw and 'chatdata' in raw:
    print(f'chatdata 中有 {len(raw["chatdata"])} 条消息')
    if raw['chatdata']:
        first = raw['chatdata'][0]
        print(f'\n第一条消息的字段: {list(first.keys())}')
        print(f'seq 字段值: {first.get("seq")}')
        print(f'msgid 字段值: {first.get("msgid")}')
        print(f'encrypt_random_key 前20字符: {str(first.get("encrypt_random_key", ""))[:20]}...')
        
        # 检查字段类型
        print(f'\n字段类型检查:')
        for key, value in first.items():
            print(f'  {key}: {type(value).__name__} = {str(value)[:50]}')
else:
    print('未获取到数据:', raw)
