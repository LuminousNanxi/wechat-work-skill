#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信会话存档 - 完整优化版
优化点：
1. 正确更新 last_seq（从原始消息中获取最大seq）
2. 确保只拉取新消息（增量拉取）
3. 正确获取群名和用户名
4. 只保存外部群消息
5. 避免重复保存（增量保存时去重）
"""

import sys
import os
import json
import requests
import time
from datetime import datetime, timezone, timedelta

# 配置
CORPID = "wwed3c3fbf8970d699"
SECRET_CHAT = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"
SECRET_EXTERNAL = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"

# 路径配置
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
state_file = os.path.join(log_dir, ".state.json")
private_key_file = os.path.join(project_dir, "private_key.pem")
dll_file = os.path.join(script_dir, "WeWorkFinanceSdk.dll")

sys.path.insert(0, script_dir)
from wecom_chat_archive import WeComChatArchive

# 全局缓存
access_token_chat = None
access_token_external = None
token_expiry_chat = 0
token_expiry_external = 0
user_cache = {}
group_cache = {}
group_members_cache = {}
external_groups_cache = set()
internal_groups_cache = set()


def load_state():
    """加载状态文件"""
    if os.path.exists(state_file):
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"last_seq": 0, "last_pull_time": None}


def save_state(state):
    """保存状态文件"""
    os.makedirs(log_dir, exist_ok=True)
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_access_token_chat():
    """获取会话存档的 access_token"""
    global access_token_chat, token_expiry_chat
    if access_token_chat and time.time() < token_expiry_chat:
        return access_token_chat
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_CHAT}"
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
    
    url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORPID}&corpsecret={SECRET_EXTERNAL}"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if data.get('errcode') == 0:
            access_token_external = data['access_token']
            token_expiry_external = time.time() + data.get('expires_in', 7200) - 300
            return access_token_external
    except:
        pass
    return None


def is_external_group(roomid):
    """判断是否为外部群"""
    if roomid in internal_groups_cache:
        return False
    if roomid in external_groups_cache:
        return True
    
    token = get_access_token_external()
    if token:
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
        try:
            resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
            data = resp.json()
            if data.get('errcode') == 0:
                external_groups_cache.add(roomid)
                # 缓存群成员
                member_list = data.get('group_chat', {}).get('member_list', [])
                for member in member_list:
                    userid = member.get('userid')
                    if userid and member.get('type') == 2:
                        group_nickname = member.get('group_nickname', '') or userid
                        group_members_cache[userid] = group_nickname
                return True
            elif data.get('errcode') == 90501:
                internal_groups_cache.add(roomid)
                return False
        except:
            pass
    # 保守策略：假设是外部群
    return True


def get_group_name(roomid):
    """获取群名"""
    if roomid in group_cache:
        return group_cache[roomid]
    
    token = get_access_token_external()
    if token:
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
        try:
            resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
            data = resp.json()
            if data.get('errcode') == 0:
                name = data.get('group_chat', {}).get('name', roomid)
                group_cache[roomid] = name
                return name
        except:
            pass
    return roomid


def get_user_name(userid):
    """获取用户名称"""
    if userid in user_cache:
        return user_cache[userid]
    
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
                    user_cache[userid] = name
                    return name
            except:
                pass
        
        # 从群成员缓存获取
        if userid in group_members_cache:
            name = group_members_cache[userid]
            if name:
                user_cache[userid] = name
                return name
        
        user_cache[userid] = "微信用户"
        return "微信用户"
    else:
        # 内部员工
        token = get_access_token_chat()
        if token:
            url = f"https://qyapi.weixin.qq.com/cgi-bin/user/get?access_token={token}&userid={userid}"
            try:
                resp = requests.get(url, timeout=5)
                data = resp.json()
                if data.get('errcode') == 0:
                    name = data.get('name', userid)
                    user_cache[userid] = name
                    return name
            except:
                pass
    
    user_cache[userid] = userid
    return userid


def filter_and_enrich(messages):
    """过滤并增强消息：只保留外部群消息"""
    if not messages:
        return []
    
    # 收集所有需要查询的ID
    roomids = set()
    userids = set()
    
    for msg in messages:
        roomid = msg.get('roomid')
        if roomid:
            roomids.add(roomid)
        if msg.get('from'):
            userids.add(msg['from'])
    
    # 预先获取群名和用户名（批量查询，减少API调用）
    for roomid in roomids:
        if roomid not in group_cache:
            group_cache[roomid] = get_group_name(roomid)
    
    for userid in userids:
        if userid not in user_cache:
            user_cache[userid] = get_user_name(userid)
    
    # 过滤并增强
    enriched = []
    for msg in messages:
        roomid = msg.get('roomid')
        
        # 跳过私聊
        if not roomid:
            continue
        
        # 判断是否为外部群
        if not is_external_group(roomid):
            print(f"[INFO] 跳过内部群: {group_cache.get(roomid, roomid)}", file=sys.stderr)
            continue
        
        # 构建增强消息
        new_msg = {}
        
        # 用户名
        from_user = msg.get('from', '')
        new_msg['from_name'] = user_cache.get(from_user, from_user)
        
        # 消息内容（只处理文本）
        if msg.get('msgtype') == 'text' and msg.get('text'):
            new_msg['content'] = msg['text'].get('content', '')
        else:
            new_msg['content'] = ''
        
        # 时间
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
        
        # 群名
        new_msg['room_name'] = group_cache.get(roomid, roomid)
        
        enriched.append(new_msg)
    
    return enriched


def save_by_group(messages):
    """按群分组保存消息（增量保存，去重）"""
    if not messages:
        return
    
    # 按群分组
    groups = {}
    for msg in messages:
        room_name = msg.get('room_name', 'unknown')
        if room_name not in groups:
            groups[room_name] = []
        groups[room_name].append(msg)
    
    # 每个群保存一个文件
    for room_name, msgs in groups.items():
        safe_name = "".join(c for c in room_name if c not in r'\/:*?"<>|')
        date_str = datetime.now().strftime('%Y-%m-%d')
        filename = f"{safe_name}_{date_str}.json"
        filepath = os.path.join(log_dir, filename)
        
        # 增量保存：读取已有消息，合并（简单去重：基于时间和内容）
        existing = []
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    existing = json.load(f)
            except:
                existing = []
        
        # 合并（这里简单合并，实际应该基于msgid去重，但我们已经移除了msgid）
        # 使用时间和内容作为简单去重
        existing_keys = {(m.get('time', ''), m.get('content', '')) for m in existing}
        new_msgs = [m for m in msgs if (m.get('time', ''), m.get('content', '')) not in existing_keys]
        
        if new_msgs:
            all_msgs = existing + new_msgs
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(all_msgs, f, ensure_ascii=False, indent=2)
            print(f"[SAVE] 已保存 {len(new_msgs)} 条新消息到: {filename} (总计: {len(all_msgs)})", file=sys.stderr)
        else:
            print(f"[INFO] 没有新消息需要保存到: {filename}", file=sys.stderr)


def main():
    print("[INFO] 企业微信聊天记录（外部群专用 - 优化版）", file=sys.stderr)
    
    # 加载状态
    state = load_state()
    last_seq = state.get('last_seq', 0)
    
    # 读取私钥
    with open(private_key_file, 'r', encoding='utf-8') as f:
        private_key = f.read()
    
    # 初始化SDK
    archive = WeComChatArchive(dll_path=dll_file)
    archive.init(CORPID, SECRET_CHAT)
    
    # 获取参数
    if len(sys.argv) > 1:
        seq = int(sys.argv[1])
    else:
        seq = last_seq
    
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    
    print(f"[INFO] 拉取消息 (seq={seq}, limit={limit})...", file=sys.stderr)
    
    # 拉取并解密消息
    messages = archive.get_and_decrypt_messages(
        seq=seq,
        limit=limit,
        private_key_pem=private_key
    )
    
    if not messages:
        print("[INFO] 无新消息", file=sys.stderr)
        return 0
    
    print(f"[SUCCESS] 拉取到 {len(messages)} 条消息", file=sys.stderr)
    
    # 过滤并增强消息（只保留外部群）
    enriched = filter_and_enrich(messages)
    
    if not enriched:
        print("[INFO] 无外部群消息", file=sys.stderr)
        return 0
    
    print(f"[INFO] 过滤后保留 {len(enriched)} 条外部群消息", file=sys.stderr)
    
    # 按群分组保存
    save_by_group(enriched)
    
    # 更新状态 - 从原始消息中获取最大seq
    max_seq = max((msg.get('seq', 0) for msg in messages), default=last_seq)
    state['last_seq'] = max_seq
    state['last_pull_time'] = datetime.now().isoformat()
    save_state(state)
    print(f"[STATE] 已更新状态，last_seq={max_seq}", file=sys.stderr)
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
