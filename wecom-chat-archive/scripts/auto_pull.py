#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录自动拉取（简化版）
每次运行：拉取新消息 -> 保存带时间戳日志 -> 输出JSON
用法：python auto_pull.py [间隔秒数，默认60]
"""

import sys
import os
import json
import time
from datetime import datetime

# 配置路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
latest_json = os.path.join(workspace, "wecom_chats.json")

# 配置文件路径
config_file = os.path.join(project_dir, "config.json")
private_key_file = os.path.join(project_dir, "private_key.pem")
dll_file = os.path.join(script_dir, "WeWorkFinanceSdk.dll")

# 添加脚本目录到路径
sys.path.insert(0, script_dir)

from wecom_chat_archive import WeComChatArchive

def main():
    # 加载配置
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    with open(private_key_file, 'r', encoding='utf-8') as f:
        private_key = f.read()
    
    # 初始化
    archive = WeComChatArchive(dll_path=dll_file)
    archive.init(config['corpid'], config['secret'])
    
    # 获取当前最新seq（从latest_json）
    current_seq = 0
    if os.path.exists(latest_json):
        with open(latest_json, 'r', encoding='utf-8') as f:
            old_msgs = json.load(f)
            if old_msgs:
                current_seq = max(msg.get('_seq', 0) for msg in old_msgs)
    
    print(f"[INFO] 当前seq: {current_seq}，开始拉取新消息...", file=sys.stderr)
    
    # 拉取新消息
    messages = archive.get_and_decrypt_messages(
        seq=current_seq,
        limit=1000,
        private_key_pem=private_key,
    )
    
    if not messages:
        print("[INFO] 无新消息", file=sys.stderr)
        # 仍然输出空数组（保持JSON格式）
        print("[]")
        return 0
    
    print(f"[SUCCESS] 拉取到 {len(messages)} 条新消息", file=sys.stderr)
    
    # 更新seq
    current_seq = max(msg.get('_seq', current_seq) for msg in messages)
    
    # 保存到带时间戳的日志
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    log_file = os.path.join(log_dir, f"wecom_chats_{timestamp}.json")
    
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"[SAVE] 已保存: {log_file}", file=sys.stderr)
    
    # 更新最新记录（合并历史）
    all_messages = []
    if os.path.exists(latest_json):
        with open(latest_json, 'r', encoding='utf-8') as f:
            all_messages = json.load(f)
    
    # 去重合并
    existing_ids = {msg.get('_msgid') for msg in all_messages}
    new_msgs = [m for m in messages if m.get('_msgid') not in existing_ids]
    all_messages.extend(new_msgs)
    all_messages.sort(key=lambda x: x.get('_seq', 0))
    
    with open(latest_json, 'w', encoding='utf-8') as f:
        json.dump(all_messages, f, ensure_ascii=False, indent=2)
    
    # 输出JSON到终端
    print(json.dumps(messages, ensure_ascii=False, indent=2))
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
