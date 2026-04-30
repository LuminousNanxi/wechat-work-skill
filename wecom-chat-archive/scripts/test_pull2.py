#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wecom_chat_archive import WeComChatArchive

# 读取私钥
with open('private_key.pem', 'r') as f:
    private_key_pem = f.read()

# 初始化
archiver = WeComChatArchive(dll_path='WeWorkFinanceSdk.dll')
archiver.init(
    corpid='wwed3c3fbf8970d699',
    secret='BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU'
)

print('测试: 使用 get_and_decrypt_messages 拉取消息...')
print('从 seq=0 开始，拉取最新100条...')

try:
    msgs = archiver.get_and_decrypt_messages(
        seq=0,
        limit=100,
        private_key_pem=private_key_pem
    )
    
    print(f'返回消息数: {len(msgs)}')
    
    if msgs:
        print('\n最新3条消息:')
        for i, msg in enumerate(msgs[:3]):
            send_time = msg.get('send_time', 'N/A')
            msgtype = msg.get('msgtype', 'N/A')
            print(f'  {i+1}. 时间: {send_time}, 类型: {msgtype}')
        
        # 检查是否有今天的消息
        from datetime import datetime
        today = datetime.now().strftime('%Y-%m-%d')
        today_msgs = [m for m in msgs if today in str(m.get('send_time', ''))]
        print(f'\n今天({today})的消息数: {len(today_msgs)}')
        
        if today_msgs:
            print('今天的消息:')
            for i, msg in enumerate(today_msgs[:5]):
                print(f'  {i+1}. 时间: {msg.get("send_time")}, 类型: {msg.get("msgtype")}')
    else:
        print('未返回任何消息')
        
except Exception as e:
    print(f'错误: {e}')
    import traceback
    traceback.print_exc()
