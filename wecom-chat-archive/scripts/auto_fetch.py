#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录自动获取 + 导出
每次运行自动：
1. 拉取最新聊天记录
2. 保存到 JSON 文件
3. 生成 HTML 查看器
4. 更新合并历史记录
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
    # 配置
    output_dir = r"C:\Users\Administrator\.openclaw\workspace"
    json_path = os.path.join(output_dir, "wecom_chats.json")
    html_path = os.path.join(output_dir, "wecom_chats.html")
    history_path = os.path.join(output_dir, "wecom_chats_history.json")
    
    print("[INFO] 初始化企业微信会话存档...")
    
    # 加载配置
    config = load_config()
    private_key = load_private_key(config.get('private_key_path', 'private_key.pem'))
    
    # 初始化 SDK
    archive = WeComChatArchive(dll_path=os.path.join(script_dir, "WeWorkFinanceSdk.dll"))
    archive.init(config['corpid'], config['secret'])
    
    # 获取参数
    seq = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    print(f"[INFO] 拉取消息 (seq={seq}, limit={limit})...")
    
    # 拉取消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )
    
    print(f"[SUCCESS] 获取到 {len(messages)} 条消息")
    
    # 1. 保存当前拉取结果
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"[EXPORT] 已保存: {json_path}")
    
    # 2. 合并历史记录（去重）
    history = []
    if os.path.exists(history_path):
        with open(history_path, 'r', encoding='utf-8') as f:
            history = json.load(f)
    
    # 按 msgid 去重
    existing_ids = {msg.get('_msgid') for msg in history}
    new_messages = [msg for msg in messages if msg.get('_msgid') not in existing_ids]
    
    if new_messages:
        history.extend(new_messages)
        history.sort(key=lambda x: x.get('_seq', 0))
        
        with open(history_path, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        print(f"[HISTORY] 新增 {len(new_messages)} 条，共 {len(history)} 条历史记录")
    else:
        print(f"[HISTORY] 无新消息，历史记录共 {len(history)} 条")
    
    # 3. 生成 HTML 查看器
    html_content = generate_html(history)
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"[HTML] 查看器已生成: {html_path}")
    print(f"[VIEW] http://localhost:8088/wecom_chats.html")
    
    # 4. 统计信息
    senders = set(msg.get('from', '') for msg in history)
    groups = set(msg.get('roomid', '') for msg in history if msg.get('roomid'))
    
    print(f"\n=== 统计信息 ===")
    print(f"总消息数: {len(history)}")
    print(f"参与人员: {len(senders)} 人")
    print(f"群聊数量: {len(groups)} 个")
    
    return 0

def generate_html(messages):
    """生成 HTML 查看器"""
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>企业微信聊天记录</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif; max-width: 900px; margin: 40px auto; padding: 20px; background: #f5f5f5; }}
        h1 {{ color: #333; border-bottom: 3px solid #07c160; padding-bottom: 10px; }}
        .summary {{ background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .message {{ background: white; margin: 15px 0; padding: 15px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .msg-header {{ display: flex; justify-content: space-between; margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid #eee; }}
        .sender {{ font-weight: bold; color: #07c160; }}
        .time {{ color: #999; font-size: 0.9em; }}
        .msg-type {{ display: inline-block; background: #e8f5e9; color: #07c160; padding: 2px 8px; border-radius: 4px; font-size: 0.85em; margin-left: 10px; }}
        .msg-content {{ margin-top: 10px; line-height: 1.6; }}
        .text-content {{ background: #f8f8f8; padding: 10px; border-radius: 4px; border-left: 3px solid #07c160; }}
        .to-list {{ color: #666; font-size: 0.9em; margin-top: 5px; }}
        .group-badge {{ display: inline-block; background: #fff3e0; color: #f57c00; padding: 2px 8px; border-radius: 4px; font-size: 0.85em; margin-left: 10px; }}
    </style>
</head>
<body>
    <h1>企业微信聊天记录</h1>
    <div class="summary">
        <strong>共 {len(messages)} 条消息</strong>
        <br>更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    </div>
"""
    
    for msg in messages:
        msgtime = msg.get('msgtime', 0)
        from datetime import datetime as dt
        try:
            time_str = dt.fromtimestamp(msgtime / 1000).strftime('%Y-%m-%d %H:%M:%S')
        except:
            time_str = str(msgtime)
        
        sender = msg.get('from', '未知')
        tolist = msg.get('tolist', [])
        msgtype = msg.get('msgtype', '未知')
        roomid = msg.get('roomid', '')
        
        group_badge = f'<span class="group-badge">群聊: {roomid[:20]}...</span>' if roomid else ''
        
        html += f"""
    <div class="message">
        <div class="msg-header">
            <div>
                <span class="sender">{sender}</span>
                <span class="msg-type">{msgtype}</span>
                {group_badge}
            </div>
            <div class="time">{time_str}</div>
        </div>
        <div class="to-list">发送给: {', '.join(tolist) if tolist else '群聊'}</div>
"""
        
        if msgtype == 'text' and 'text' in msg:
            content = msg['text'].get('content', '')
            html += f"""
        <div class="msg-content">
            <div class="text-content">{content}</div>
        </div>
"""
        
        html += """
    </div>
"""
    
    html += """
</body>
</html>
"""
    return html

if __name__ == '__main__':
    sys.exit(main())
