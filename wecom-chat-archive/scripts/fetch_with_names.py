#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录完整流程（增量版）：
1. 增量拉取新消息（基于上次seq）
2. 补充用户名和群聊名（API + 本地映射表）
3. 保存到每日文件（wecom_logs/wecom_chats_YYYY-MM-DD.json）
4. 更新状态文件（.state.json）
"""

import sys
import os
import json
import requests
import time
from datetime import datetime

# 配置
CORPID = "wwed3c3fbf8970d699"
SECRET_CHAT_ARCHIVE = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"  # 会话存档 secret
SECRET_EXTERNAL_CONTACT = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"  # 客户联系 secret（自建应用）

# 路径配置
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
state_file = os.path.join(log_dir, ".state.json")
daily_file = os.path.join(log_dir, f"wecom_chats_{datetime.now().strftime('%Y-%m-%d')}.json")
mapping_file = os.path.join(project_dir, "user_mapping.json")

# 配置文件路径
config_file = os.path.join(project_dir, "config.json")
private_key_file = os.path.join(project_dir, "private_key.pem")
dll_file = os.path.join(script_dir, "WeWorkFinanceSdk.dll")

# 添加脚本目录到路径
sys.path.insert(0, script_dir)

from wecom_chat_archive import WeComChatArchive

# 全局缓存
access_token_chat = None
access_token_external = None
token_expiry_chat = 0
token_expiry_external = 0
user_cache = {}
group_cache = {}
# 新增：群成员缓存（用于外部联系人昵称备用）
group_members_cache = {}  # {userid: group_nickname}
def load_user_mapping():
    """加载本地用户映射表"""
    if os.path.exists(mapping_file):
        with open(mapping_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"users": {}, "groups": {}}


def save_user_mapping(mapping):
    """保存本地用户映射表"""
    with open(mapping_file, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)


def load_state():
    """加载状态文件（记录上次拉取的seq）"""
    if os.path.exists(state_file):
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"last_seq": 0, "last_pull_time": None}


def save_state(state):
    """保存状态文件"""
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_access_token_chat():
    """获取会话存档的 access_token"""
    global access_token_chat, token_expiry_chat
    
    if access_token_chat and time.time() < token_expiry_chat:
        return access_token_chat
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_CHAT_ARCHIVE}"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if data.get('errcode') == 0:
            access_token_chat = data['access_token']
            token_expiry_chat = time.time() + data.get('expires_in', 7200) - 300
            return access_token_chat
    except:
        pass
    
    return None


def get_access_token_external():
    """获取客户联系的 access_token"""
    global access_token_external, token_expiry_external
    
    if access_token_external and time.time() < token_expiry_external:
        return access_token_external
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_EXTERNAL_CONTACT}"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if data.get('errcode') == 0:
            access_token_external = data['access_token']
            token_expiry_external = time.time() + data.get('expires_in', 7200) - 300
            print(f"[INFO] 客户联系 access_token 获取成功", file=sys.stderr)
            return access_token_external
        else:
            print(f"[WARN] 客户联系 access_token 获取失败: {data}", file=sys.stderr)
    except Exception as e:
        print(f"[WARN] 客户联系 access_token 获取异常: {e}", file=sys.stderr)
    
    return None


def get_user_name_via_api(userid):
    """通过API获取用户姓名（支持内部员工和外部联系人）"""
    if userid.startswith(('wm', 'wo')):
        # 外部联系人
        token = get_access_token_external()
        if token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/get?access_token={token}&external_userid={userid}"
            try:
                resp = requests.get(url, timeout=5)
                data = resp.json()
                if data.get('errcode') == 0:
                    name = data.get('external_contact', {}).get('name', userid)
                    print(f"[INFO] 外部联系人 {userid} -> {name}", file=sys.stderr)
                    return name
            except:
                pass
        
        # 如果外部联系人API失败，尝试从群成员缓存中获取昵称
        if userid in group_members_cache:
            nickname = group_members_cache[userid]
            print(f"[INFO] 从群成员缓存获取昵称 {userid} -> {nickname}", file=sys.stderr)
            return nickname
        
        # 都失败了，返回userid
        print(f"[INFO] {userid} 无法解析，使用ID作为名称", file=sys.stderr)
        return userid
    else:
        # 内部员工
        token = get_access_token_chat()
        if not token:
            return userid
        
        url = f"https://qyapi.weixin.qq.com/cgi-bin/user/get?access_token={token}&userid={userid}"
        try:
            resp = requests.get(url, timeout=5)
            data = resp.json()
            if data.get('errcode') == 0:
                return data.get('name', userid)
        except:
            pass
    
    return userid


def get_group_name_via_api(roomid):
    """通过API获取群聊名称（自动判断内部群/外部群）"""
    # 优先尝试外部群API（适用于 wr 开头的外部群）
    if roomid.startswith('wr'):
        token = get_access_token_external()
        if token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
            try:
                resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
                data = resp.json()
                if data.get('errcode') == 0:
                    name = data.get('group_chat', {}).get('name', roomid)
                    # 缓存群成员信息（用于外部联系人昵称备用）
                    member_list = data.get('group_chat', {}).get('member_list', [])
                    for member in member_list:
                        userid = member.get('userid')
                        if userid and member.get('type') == 2:  # 外部联系人
                            group_nickname = member.get('group_nickname', '')
                            if group_nickname:
                                group_members_cache[userid] = group_nickname
                                print(f"[INFO] 缓存外部联系人昵称: {userid} -> {group_nickname}", file=sys.stderr)
                    print(f"[INFO] 外部群 {roomid} -> {name}", file=sys.stderr)
                    return name
                # 如果不是外部群（错误90501），降级到内部群API
                elif data.get('errcode') == 90501:
                    print(f"[INFO] {roomid} 不是外部群，尝试内部群API", file=sys.stderr)
            except Exception as e:
                print(f"[WARN] 外部群查询异常 {roomid}: {e}", file=sys.stderr)
    
    # 降级：尝试内部群API
    token = get_access_token_chat()
    if not token:
        return roomid
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/appchat/get?access_token={token}&chatid={roomid}"
    try:
        resp = requests.get(url, timeout=5)
        data = resp.json()
        if data.get('errcode') == 0:
            name = data.get('name', roomid)
            print(f"[INFO] 内部群 {roomid} -> {name}", file=sys.stderr)
            return name
    except:
        pass
    
    return roomid


def enrich_messages(messages, mapping):
    """增强消息：补充用户名和群聊名（仅内存缓存）"""
    print(f"[INFO] 开始增强 {len(messages)} 条消息...", file=sys.stderr)
    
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
    
    users_mapping = mapping.get('users', {})
    groups_mapping = mapping.get('groups', {})
    
    # 先处理群聊（建立群成员缓存，用于外部联系人昵称）
    for roomid in roomids:
        if roomid in groups_mapping:
            group_cache[roomid] = groups_mapping[roomid]
            continue
        
        name = get_group_name_via_api(roomid)
        if name:
            group_cache[roomid] = name
        else:
            group_cache[roomid] = roomid
    
    # 再处理用户（现在可以使用群成员缓存了）
    for userid in userids:
        if userid in users_mapping:
            user_cache[userid] = users_mapping[userid]
            continue
        
        name = get_user_name_via_api(userid)
        if name:
            user_cache[userid] = name
        else:
            user_cache[userid] = userid
    
    # 不再保存映射表到文件（只用内存缓存）
    print(f"[INFO] 用户和群聊缓存已建立（仅内存）", file=sys.stderr)
    
    enriched = []
    for msg in messages:
        new_msg = msg.copy()
        
        if msg.get('from'):
            new_msg['from_name'] = user_cache.get(msg['from'], msg['from'])
        
        if msg.get('tolist'):
            new_msg['tolist_names'] = [user_cache.get(uid, uid) for uid in msg['tolist']]
        
        if msg.get('roomid'):
            new_msg['room_name'] = group_cache.get(msg['roomid'], msg['roomid'])
        
        enriched.append(new_msg)
    
    print(f"[SUCCESS] 增强完成", file=sys.stderr)
    return enriched


def load_daily_messages():
    """加载当天的消息文件（如果存在）"""
    if os.path.exists(daily_file):
        with open(daily_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_daily_messages(messages):
    """保存消息到当天文件（追加模式）"""
    os.makedirs(log_dir, exist_ok=True)
    
    # 加载已有消息
    existing = load_daily_messages()
    
    # 合并消息（去重，基于 msgid）
    existing_ids = {msg.get('msgid') for msg in existing}
    new_messages = [msg for msg in messages if msg.get('msgid') not in existing_ids]
    
    if not new_messages:
        print(f"[INFO] 无新消息需要追加", file=sys.stderr)
        return
    
    all_messages = existing + new_messages
    
    with open(daily_file, 'w', encoding='utf-8') as f:
        json.dump(all_messages, f, ensure_ascii=False, indent=2)
    
    print(f"[SAVE] 已追加 {len(new_messages)} 条消息到: {daily_file}", file=sys.stderr)


def main():
    print("[INFO] 企业微信聊天记录（增量模式）", file=sys.stderr)
    
    # 加载配置
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    with open(private_key_file, 'r', encoding='utf-8') as f:
        private_key = f.read()
    
    # 加载本地映射表
    mapping = load_user_mapping()
    
    # 加载状态
    state = load_state()
    last_seq = state.get('last_seq', 0)
    
    # 初始化 SDK
    archive = WeComChatArchive(dll_path=dll_file)
    archive.init(config['corpid'], config['secret'])
    
    # 获取参数（如果提供则使用，否则使用上次seq）
    if len(sys.argv) > 1:
        seq = int(sys.argv[1])
    else:
        seq = last_seq
    
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    print(f"[INFO] 拉取消息 (seq={seq}, limit={limit})...", file=sys.stderr)
    
    # 拉取消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key,
    )
    
    if not messages:
        print("[INFO] 无新消息", file=sys.stderr)
        print("[]")
        return 0
    
    print(f"[SUCCESS] 拉取到 {len(messages)} 条消息", file=sys.stderr)
    
    # 增强消息
    enriched_messages = enrich_messages(messages, mapping)
    
    # 保存到当天文件（增量追加）
    save_daily_messages(enriched_messages)
    
    # 更新状态（记录最大的seq）
    max_seq = max(msg.get('_seq', 0) for msg in enriched_messages)
    state['last_seq'] = max_seq
    state['last_pull_time'] = datetime.now().isoformat()
    save_state(state)
    print(f"[STATE] 已更新状态，last_seq={max_seq}", file=sys.stderr)
    
    # 输出JSON到终端
    print(json.dumps(enriched_messages, ensure_ascii=False, indent=2))
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
