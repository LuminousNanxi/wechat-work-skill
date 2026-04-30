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

print('测试：直接调用 get_chat_data 查看原始返回...')
raw = archive.get_chat_data(seq=0, limit=100)
print('原始返回数据类型:', type(raw))
print('原始返回数据:', json.dumps(raw, ensure_ascii=False, indent=2)[:500])

if raw and 'chatdata' in raw:
    print(f'\nchatdata 中有 {len(raw["chatdata"])} 条加密消息')
    
    # 尝试解密第一条
    if raw['chatdata']:
        first = raw['chatdata'][0]
        print('\n第一条加密消息的字段:', list(first.keys()))
        print('seq:', first.get('seq'))
        print('encrypt_random_key:', first.get('encrypt_random_key', '')[:50], '...')
        
        # 尝试解密
        print('\n尝试解密...')
        decrypted = archive.decrypt_data(first.get('encrypt_random_key'), private_key_pem)
        if decrypted:
            print('解密成功:', decrypted[:200])
        else:
            print('解密失败')
else:
    print('\n未返回 chatdata，可能的原因：')
    print('1. seq=0 可能表示从"最新"开始，而不是"最早"')
    print('2. 没有新消息')
    print('3. API 调用有问题')
    print('\n尝试 seq=1...')
    raw2 = archive.get_chat_data(seq=1, limit=100)
    print('seq=1 返回:', json.dumps(raw2, ensure_ascii=False)[:300])
