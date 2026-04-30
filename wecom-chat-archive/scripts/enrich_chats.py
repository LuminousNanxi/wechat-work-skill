#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录增强脚本
自动补充：用户姓名、群聊名称
"""

import sys
import os
import json
import time
import requests
from datetime import datetime

# 配置
CORPID = "wwed3c3fbf8970d699"
SECRET = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"
CHAT_SECRET = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"  # 群聊管理secret（可能与存档secret相同）

# 文件路径
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
latest_json = os.path.join(workspace, "wecom_chats.json")

# 缓存
access_token = None
token_expiry = 0
user_cache = {}  # userid -> name
group_cache = {}  # roomid -> group_name


def get_access_token():
    """获取 access_token"""
    global access_token, token_expiry
    
    # 如果token还没过期，直接返回
    if access_token and time.time() < token_expiry:
        return access_token
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET}"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if data.get('errcode') == 0:
            access_token = data['access_token']
            token_expiry = time.time() + data.get('expires_in', 7200) - 300  # 提前5分钟过期
            print(f"[TOKEN] 获取成功，有效期至: {datetime.fromtimestamp(token_expiry).strftime('%H:%M:%S')}", file=sys.stderr)
            return access_token
        else:
            print(f"[ERROR] 获取token失败: {data}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"[ERROR] 请求token失败: {e}", file=sys.stderr)
        return None


def get_user_name(userid):
    """获取用户姓名"""
    if userid in user_cache:
        return user_cache[userid]
    
    token = get_access_token()
    if not token:
        return userid
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/user/get?access_token={token}&userid={userid}"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if data.get('errcode') == 0:
            name = data.get('name', userid)
            user_cache[userid] = name
            print(f"[USER] {userid} -> {name}", file=sys.stderr)
            return name
        else:
            print(f"[WARN] 获取用户 {userid} 失败: {data.get('errmsg')}", file=sys.stderr)
            user_cache[userid] = userid
            return userid
    except Exception as e:
        print(f"[ERROR] 请求用户 {userid} 失败: {e}", file=sys.stderr)
        return userid


def get_group_name(roomid):
    """获取群聊名称"""
    if roomid in group_cache:
        return group_cache[roomid]
    
    token = get_access_token()
    if not token:
        return roomid
    
    # 注意：企业微信的roomid和chatid可能不同
    # 尝试用会话存档的接口（如果能找到对应API）
    # 这里先尝试用chatid方式
    url = f"https://qyapi.weixin.qq.com/cgi-bin/appchat/get?access_token={token}&chatid={roomid}"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if data.get('errcode') == 0:
            name = data.get('name', roomid)
            group_cache[roomid] = name
            print(f"[GROUP] {roomid} -> {name}", file=sys.stderr)
            return name
        else:
            # 如果失败，可能roomid不是chatid，先存原始ID
            print(f"[WARN] 获取群聊 {roomid[:20]}... 失败: {data.get('errmsg')}", file=sys.stderr)
            group_cache[roomid] = roomid
            return roomid
    except Exception as e:
        print(f"[ERROR] 请求群聊 {roomid[:20]}... 失败: {e}", file=sys.stderr)
        return roomid


def enrich_messages(messages):
    """增强消息：补充用户姓名和群聊名称"""
    print(f"[INFO] 开始增强 {len(messages)} 条消息...", file=sys.stderr)
    
    # 收集所有需要查询的ID
    userids = set()
    roomids = set()
    
    for msg in messages:
        if msg.get('from'):
            userids.add(msg['from'])
        for to in msg.get('tolist', []):
            userids.add(to)
        if msg.get('roomid'):
            roomids.add(msg['roomid'])
    
    print(f"[INFO] 需要查询 {len(userids)} 个用户，{len(roomids)} 个群聊", file=sys.stderr)
    
    # 预加载用户信息（可以批量查询，但这里简单处理）
    for userid in userids:
        get_user_name(userid)
    
    # 预加载群聊信息
    for roomid in roomids:
        get_group_name(roomid)
    
    # 增强消息
    enriched = []
    for msg in messages:
        new_msg = msg.copy()
        
        # 添加发送方姓名
        if msg.get('from'):
            new_msg['from_name'] = user_cache.get(msg['from'], msg['from'])
        
        # 添加接收方姓名
        if msg.get('tolist'):
            new_msg['tolist_names'] = [user_cache.get(uid, uid) for uid in msg['tolist']]
        
        # 添加群聊名称
        if msg.get('roomid'):
            new_msg['room_name'] = group_cache.get(msg['roomid'], msg['roomid'])
        
        enriched.append(new_msg)
    
    print(f"[SUCCESS] 增强完成", file=sys.stderr)
    return enriched


def main():
    # 确定输入文件
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        # 默认使用最新的日志文件
        if os.path.exists(latest_json):
            input_file = latest_json
        else:
            # 找最新的日志文件
            files = [f for f in os.listdir(log_dir) if f.endswith('.json')]
            if not files:
                print("[ERROR] 没有找到聊天记录文件", file=sys.stderr)
                return 1
            files.sort(reverse=True)
            input_file = os.path.join(log_dir, files[0])
    
    print(f"[INFO] 读取文件: {input_file}", file=sys.stderr)
    
    # 读取聊天记录
    with open(input_file, 'r', encoding='utf-8') as f:
        messages = json.load(f)
    
    # 增强消息
    enriched_messages = enrich_messages(messages)
    
    # 输出结果
    print(json.dumps(enriched_messages, ensure_ascii=False, indent=2))
    
    # 保存增强后的文件
    output_file = input_file.replace('.json', '_enriched.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(enriched_messages, f, ensure_ascii=False, indent=2)
    
    print(f"\n[SAVED] 增强后的文件已保存: {output_file}", file=sys.stderr)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
