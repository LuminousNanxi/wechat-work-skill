#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import sys

# 检查今日文件内容
print("=== 检查测试2群今日文件 ===")
try:
    with open(r'C:\Users\Administrator\.openclaw\workspace\wecom_logs\测试2群_2026-04-30.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f'文件中有 {len(data)} 条消息')
    print('\n消息列表：')
    for i, msg in enumerate(data):
        print(f'{i+1}. 时间: {msg.get("time")} | 发送者: {msg.get("from_name")} | 内容: {str(msg.get("content"))[:30]}')
except Exception as e:
    print(f'读取失败: {e}')

# 检查状态
print('\n=== 检查状态文件 ===')
try:
    with open(r'C:\Users\Administrator\.openclaw\workspace\wecom_logs\.state.json', 'r', encoding='utf-8') as f:
        state = json.load(f)
    print(f'last_seq: {state.get("last_seq")}')
    print(f'last_pull_time: {state.get("last_pull_time")}')
except Exception as e:
    print(f'读取失败: {e}')

# 检查今日所有文件
print('\n=== 今日所有文件 ===')
import os
log_dir = r'C:\Users\Administrator\.openclaw\workspace\wecom_logs'
for f in os.listdir(log_dir):
    if f.endswith('2026-04-30.json'):
        filepath = os.path.join(log_dir, f)
        with open(filepath, 'r', encoding='utf-8') as fp:
            data = json.load(fp)
        print(f'{f}: {len(data)} 条消息')
        if data:
            print(f'  最早: {data[0].get("time")}')
            print(f'  最晚: {data[-1].get("time")}')
