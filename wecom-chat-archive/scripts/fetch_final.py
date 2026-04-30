#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信会话存档 - 最终优化版
所有优化点一次性解决
"""
import sys
import os
import json
import requests
import base64
import time
from datetime import datetime, timezone, timedelta
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5

# 配置
CORPID = "wwed3c3fbf8970d699"
SECRET_CHAT = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"
SECRET_EXTERNAL = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"

# 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
state_file = os.path.join(log_dir, ".state.json")
private_key_path = os.path.join(project_dir, "private_key.pem")
dll_path = os.path.join(script_dir, "WeWorkFinanceSdk.dll")

sys.path.insert(0, script_dir)
from wecom_chat_archive import WeComChatArchive

# 缓存
token_chat = None
token_external = None
expiry_chat = 0
expiry_external = 0
user_cache = {}
group_cache = {}
external_groups = set()
internal_groups = set()


def load_state():
    if os.path.exists(state_file):
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"last_seq": 0, "last_pull_time": None}


def save_state(state):
    os.makedirs(log_dir, exist_ok=True)
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_token_chat():
    global token_chat, expiry_chat
    if token_chat and time.time() < expiry_chat:
        return token_chat
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_CHAT}"
    resp = requests.get(url, timeout=10).json()
    if resp.get('errcode') == 0:
        token_chat = resp['access_token']
        expiry_chat = time.time() + resp.get('expires_in', 7200) - 300
        return token_chat
    return None


def get_token_external():
    global token_external, expiry_external
    if token_external and time.time() < expiry_external:
        return token_external
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_EXTERNAL}"
    resp = requests.get(url, timeout=10).json()
    if resp.get('errcode') == 0:
        token_external = resp['access_token']
        expiry_external = time.time() + resp.get('expires_in', 7200) - 300
        return token_external
    return None


def is_external_group(roomid):
    if roomid in internal_groups:
        return False
    if roomid in external_groups:
        return True
    
    token = get_token_external()
    if token:
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
        try:
            resp = requests.post(url, json={"chat_id": roomid}, timeout=5).json()
            if resp.get('errcode') == 0:
                external_groups.add(roomid)
                return True
            elif resp.get('errcode') == 90501:
                internal_groups.add(roomid)
                return False
        except:
            pass
    return True  # 保守策略


def get_group_name(roomid):
    if roomid in group_cache:
        return group_cache[roomid]
    
    token = get_token_external()
    if token:
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
        try:
            resp = requests.post(url, json={"chat_id": roomid}, timeout=5).json()
            if resp.get('errcode') == 0:
                name = resp.get('group_chat', {}).get('name', roomid)
                group_cache[roomid] = name
                return name
        except:
            pass
    return roomid


def get_user_name(userid):
    if userid in user_cache:
        return user_cache[userid]
    
    if userid.startswith(('wm', 'wo')):
        token = get_token_external()
        if token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/get?access_token={token}&external_userid={userid}"
            try:
                resp = requests.get(url, timeout=5).json()
                if resp.get('errcode') == 0:
                    name = resp.get('external_contact', {}).get('name', userid)
                    user_cache[userid] = name
                    return name
            except:
                pass
        user_cache[userid] = "微信用户"
        return "微信用户"
    else:
        token = get_token_chat()
        if token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/user/get?access_token={token}&userid={userid}"
            try:
                resp = requests.get(url, timeout=5).json()
                if resp.get('errcode') == 0:
                    name = resp.get('name', userid)
                    user_cache[userid] = name
                    return name
            except:
                pass
    user_cache[userid] = userid
    return userid


def main():
    print("[INFO] 企业微信会话存档 - 最终优化版", file=sys.stderr)
    
    # 加载状态
    state = load_state()
    last_seq = state.get('last_seq', 0)
    
    # 读取私钥
    with open(private_key_path, 'r', encoding='utf-8') as f:
        private_key_pem = f.read()
    
    # 初始化SDK
    archive = WeComChatArchive(dll_path=dll_path)
    archive.init(CORPID, SECRET_CHAT)
    
    # 获取参数
    seq = int(sys.argv[1]) if len(sys.argv) > 1 else last_seq
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    print(f"[INFO] 拉取消息 (seq={seq}, limit={limit})...", file=sys.stderr)
    
    # 拉取原始数据（用于获取正确的最大seq）
    raw = archive.get_chat_data(seq=seq, limit=limit)
    if not raw or 'chatdata' not in raw or not raw['chatdata']:
        print("[INFO] 无新消息", file=sys.stderr)
        return 0
    
    # 从原始数据中获取最大seq（关键修复！）
    max_seq = max((item.get('seq', 0) for item in raw['chatdata']))
    print(f"[DEBUG] 原始数据中最大seq: {max_seq}", file=sys.stderr)
    
    # 拉取并解密消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key_pem
    )
    
    if not messages:
        print("[INFO] 解密后无消息", file=sys.stderr)
        # 即使没有解密消息，也要更新seq（避免重复拉取）
        state['last_seq'] = max_seq
        state['last_pull_time'] = datetime.now().isoformat()
        save_state(state)
        print(f"[STATE] 已更新状态，last_seq={max_seq}", file=sys.stderr)
        return 0
    
    print(f"[SUCCESS] 拉取到 {len(messages)} 条消息", file=sys.stderr)
    
    # 过滤：只保留外部群消息
    external_msgs = []
    for msg in messages:
        roomid = msg.get('roomid')
        if not roomid:
            continue
        if not is_external_group(roomid):
            print(f"[INFO] 跳过内部群: {roomid}", file=sys.stderr)
            continue
        external_msgs.append(msg)
    
    print(f"[INFO] 外部群消息: {len(external_msgs)} 条", file=sys.stderr)
    
    if not external_msgs:
        # 更新状态
        state['last_seq'] = max_seq
        state['last_pull_time'] = datetime.now().isoformat()
        save_state(state)
        return 0
    
    # 增强消息：补充用户名、群名、格式化时间
    # 先批量获取用户名和群名
    userids = set()
    roomids = set()
    for msg in external_msgs:
        if msg.get('from'):
            userids.add(msg['from'])
        if msg.get('roomid'):
            roomids.add(msg['roomid'])
    
    for userid in userids:
        if userid not in user_cache:
            user_cache[userid] = get_user_name(userid)
    
    for roomid in roomids:
        if roomid not in group_cache:
            group_cache[roomid] = get_group_name(roomid)
    
    # 构建输出消息
    enriched = []
    for msg in external_msgs:
        new_msg = {}
        new_msg['from_name'] = user_cache.get(msg.get('from', ''), msg.get('from', ''))
        new_msg['content'] = msg.get('text', {}).get('content', '') if msg.get('msgtype') == 'text' else ''
        
        # 时间格式化
        msgtime = msg.get('msgtime')
        if msgtime:
            try:
                msgtime_val = float(msgtime)
                if len(str(int(msgtime_val))) > 10:
                    msgtime_val = msgtime_val / 1000.0
                dt = datetime.fromtimestamp(msgtime_val, tz=timezone(timedelta(hours=8)))
                new_msg['time'] = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                new_msg['time'] = str(msgtime)
        else:
            new_msg['time'] = ''
        
        new_msg['room_name'] = group_cache.get(msg.get('roomid', ''), msg.get('roomid', ''))
        enriched.append(new_msg)
    
    # 按群保存（增量保存，去重）
    groups = {}
    for msg in enriched:
        room_name = msg.get('room_name', 'unknown')
        if room_name not in groups:
            groups[room_name] = []
        groups[room_name].append(msg)
    
    today = datetime.now().strftime('%Y-%m-%d')
    for room_name, msgs in groups.items():
        safe_name = "".join(c for c in room_name if c not in r'\/:*?"<>|')
        filename = f"{safe_name}_{today}.json"
        filepath = os.path.join(log_dir, filename)
        
        # 读取已有消息，去重（基于时间和内容）
        existing = []
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    existing = json.load(f)
            except:
                existing = []
        
        existing_keys = {(m.get('time', ''), m.get('content', '')) for m in existing}
        new_msgs = [m for m in msgs if (m.get('time', ''), m.get('content', '')) not in existing_keys]
        
        if new_msgs:
            all_msgs = existing + new_msgs
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(all_msgs, f, ensure_ascii=False, indent=2)
            print(f"[SAVE] 已保存 {len(new_msgs)} 条新消息到: {filename} (总计: {len(all_msgs)})", file=sys.stderr)
    
    # 更新状态（使用从原始数据获取的最大seq）
    state['last_seq'] = max_seq
    state['last_pull_time'] = datetime.now().isoformat()
    save_state(state)
    print(f"[STATE] 已更新状态，last_seq={max_seq}", file=sys.stderr)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
