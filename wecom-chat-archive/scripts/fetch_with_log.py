#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录获取 + 带时间戳日志存储
每次运行自动：
1. 拉取最新聊天记录
2. 保存到带时间戳的日志文件
3. 更新最新记录文件 (wecom_chats.json)
4. 输出 JSON 到终端
"""

import sys
import os
import json
from datetime import datetime

# 添加脚本目录到路径
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from wecom_chat_archive import WeComChatArchive, load_config, load_private_key

def main():
    # 配置路径
    workspace = r"C:\Users\Administrator\.openclaw\workspace"
    log_dir = os.path.join(workspace, "wecom_logs")
    latest_json = os.path.join(workspace, "wecom_chats.json")
    
    # 确保日志目录存在
    os.makedirs(log_dir, exist_ok=True)
    
    print("[INFO] 初始化企业微信会话存档...", file=sys.stderr)
    
    # 加载配置
    config = load_config()
    private_key = load_private_key(config.get('private_key_path', 'private_key.pem'))
    
    # 初始化 SDK
    dll_path = os.path.join(script_dir, "WeWorkFinanceSdk.dll")
    archive = WeComChatArchive(dll_path=dll_path)
    archive.init(config['corpid'], config['secret'])
    
    # 获取参数
    seq = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    print(f"[INFO] 拉取消息 (seq={seq}, limit={limit})...", file=sys.stderr)
    
    # 拉取消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )
    
    print(f"[SUCCESS] 获取到 {len(messages)} 条消息", file=sys.stderr)
    
    # 生成时间戳
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    
    # 1. 保存到带时间戳的日志文件
    log_filename = f"wecom_chats_{timestamp}.json"
    log_path = os.path.join(log_dir, log_filename)
    
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"[LOG] 日志已保存: {log_path}", file=sys.stderr)
    
    # 2. 更新最新记录文件
    with open(latest_json, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"[LATEST] 最新记录已更新: {latest_json}", file=sys.stderr)
    
    # 3. 输出到终端 (JSON)
    print(json.dumps(messages, ensure_ascii=False, indent=2))
    
    # 4. 统计信息（输出到 stderr，不影响 JSON 输出）
    if messages:
        senders = set(msg.get('from', '') for msg in messages)
        groups = set(msg.get('roomid', '') for msg in messages if msg.get('roomid'))
        print(f"\n[STATS] 发送方: {len(senders)} 人, 群聊: {len(groups)} 个", file=sys.stderr)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
