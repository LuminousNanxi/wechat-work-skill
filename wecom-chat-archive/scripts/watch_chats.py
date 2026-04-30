#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录持续监听脚本
- 每隔指定时间自动拉取新消息
- 自动保存到带时间戳的日志文件
- 持续运行，直到按 Ctrl+C 停止
"""

import sys
import os
import json
import time
from datetime import datetime
import signal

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

# 全局变量
running = True
current_seq = 0  # 当前seq，用于增量拉取


def signal_handler(sig, frame):
    """处理 Ctrl+C"""
    global running
    print("\n[INFO] 收到停止信号，正在退出...", file=sys.stderr)
    running = False


def load_config():
    """加载配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_private_key():
    """加载私钥"""
    with open(private_key_file, 'r', encoding='utf-8') as f:
        return f.read()


def save_messages(messages, is_incremental=False):
    """保存消息到文件"""
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    
    # 保存到带时间戳的日志文件
    log_file = os.path.join(log_dir, f"wecom_chats_{timestamp}.json")
    os.makedirs(log_dir, exist_ok=True)
    
    with open(log_file, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    
    # 更新最新记录
    with open(latest_json, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    
    print(f"[SAVE] 已保存 {len(messages)} 条消息到: {log_file}", file=sys.stderr)
    
    return log_file


def fetch_messages(archive, private_key, seq, limit=1000):
    """拉取消息"""
    return archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )


def main():
    global running, current_seq
    
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("=" * 60, file=sys.stderr)
    print("企业微信聊天记录监听服务", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    
    # 加载配置
    print("[INFO] 加载配置...", file=sys.stderr)
    try:
        config = load_config()
        private_key = load_private_key()
    except Exception as e:
        print(f"[ERROR] 加载配置失败: {e}", file=sys.stderr)
        return 1
    
    # 初始化 SDK
    print("[INFO] 初始化 SDK...", file=sys.stderr)
    try:
        archive = WeComChatArchive(dll_path=dll_file)
        archive.init(config['corpid'], config['secret'])
    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}", file=sys.stderr)
        return 1
    
    # 初始拉取（全量）
    print("\n[INFO] 首次拉取消息...", file=sys.stderr)
    try:
        messages = fetch_messages(archive, private_key, seq=0, limit=1000)
        if messages:
            save_messages(messages)
            current_seq = max(msg.get('_seq', 0) for msg in messages)
            print(f"[INFO] 当前最新 seq: {current_seq}", file=sys.stderr)
        else:
            print("[INFO] 暂无消息", file=sys.stderr)
    except Exception as e:
        print(f"[ERROR] 拉取失败: {e}", file=sys.stderr)
    
    # 监听循环
    interval = 60  # 每60秒检查一次
    print(f"\n[INFO] 开始监听，每 {interval} 秒检查一次新消息...", file=sys.stderr)
    print("[INFO] 按 Ctrl+C 停止服务\n", file=sys.stderr)
    
    while running:
        try:
            time.sleep(interval)
            
            if not running:
                break
            
            # 增量拉取
            messages = fetch_messages(archive, private_key, seq=current_seq, limit=1000)
            
            if messages:
                new_count = len(messages)
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 发现 {new_count} 条新消息", file=sys.stderr)
                
                # 更新 seq
                current_seq = max(msg.get('_seq', current_seq) for msg in messages)
                
                # 保存
                save_messages(messages, is_incremental=True)
                
                # 输出到终端（JSON）
                print(json.dumps(messages, ensure_ascii=False, indent=2))
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 无新消息", file=sys.stderr)
        
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"[ERROR] 发生错误: {e}", file=sys.stderr)
            time.sleep(interval)  # 出错后继续等待
    
    print("\n[INFO] 服务已停止", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
