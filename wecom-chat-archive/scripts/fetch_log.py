#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""企业微信聊天记录获取 - 带时间戳日志存储"""

import sys
import os
import json
from datetime import datetime

# 配置路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)  # skills/wecom-chat-archive
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")

# 配置文件路径
config_file = os.path.join(project_dir, "config.json")
private_key_file = os.path.join(project_dir, "private_key.pem")
dll_file = os.path.join(script_dir, "WeWorkFinanceSdk.dll")

# 添加脚本目录到路径
sys.path.insert(0, script_dir)

from wecom_chat_archive import WeComChatArchive

def main():
    # 确保日志目录存在
    os.makedirs(log_dir, exist_ok=True)
    
    # 加载配置
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    with open(private_key_file, 'r', encoding='utf-8') as f:
        private_key = f.read()
    
    # 初始化
    archive = WeComChatArchive(dll_path=dll_file)
    archive.init(config['corpid'], config['secret'])
    
    # 获取参数
    seq = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    # 拉取消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )
    
    # 生成时间戳
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    
    # 保存到带时间戳的日志文件
    log_file = os.path.join(log_dir, f"wecom_chats_{timestamp}.json")
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    
    # 输出到终端
    print(json.dumps(messages, ensure_ascii=False, indent=2))
    
    # 统计信息输出到 stderr
    print(f"\n[INFO] 已保存 {len(messages)} 条消息到: {log_file}", file=sys.stderr)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
