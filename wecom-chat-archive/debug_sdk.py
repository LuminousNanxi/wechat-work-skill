#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import json

sys.path.insert(0, r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts")

# 直接导入 SDK 相关函数
import ctypes
import os

dll_path = r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\WeWorkFinanceSdk.dll"
sdk = ctypes.CDLL(dll_path)

# 初始化
sdk.NewSdk.restype = ctypes.c_void_p
sdk.Init.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
sdk.GetChatData.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
sdk.GetChatData.restype = ctypes.c_int

from datetime import datetime, timezone, timedelta
tz = timezone(timedelta(hours=8))

# 读取配置
with open(r"C:\Users\Administrator\.openclaw\workspace\skills\wecom-chat-archive\scripts\config.json", 'r') as f:
    config = json.load(f)

sdk_instance = sdk.NewSdk()
sdk.Init(sdk_instance, config['corpid'].encode('utf-8'), config['secret'].encode('utf-8'))

# 获取消息
chat_data = ctypes.create_string_buffer(1024*1024)
ret = sdk.GetChatData(sdk_instance, 0, 1000, 2, 2, 2, chat_data)
data_str = chat_data.value.decode('utf-8')

import json
data = json.loads(data_str)

print(f"Total messages in SDK: {len(data.get('chatdata', []))}")

# 查找 15:43 左右的消息
target_room = "wrSlVKEQAArKB7pl1YiXZELwVnjmxByg"
for msg in data.get('chatdata', []):
    if msg.get('roomid') == target_room:
        t = datetime.fromtimestamp(msg['msgtime']/1000, tz=tz)
        if '15:4' in t.strftime('%H:%M'):
            print(f"Found: {t.strftime('%H:%M:%S')} - seq={msg.get('seq')} - {msg.get('from')}")
