#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业微信聊天记录（外部群专用）：
1. 只拉取并保存外部群的聊天记录
2. 每个外部群单独存一个文件（群名_日期.json）
3. 过滤内部群和内部员工私聊
4. 增量拉取（基于上次seq）
"""

import sys
import os
import json
import requests
import time
from datetime import datetime, timezone, timedelta
from datetime import datetime

# 配置
CORPID = "wwed3c3fbf8970d699"
SECRET_CHAT_ARCHIVE = "BhYieLynarvnsuVXBoCYJoW-pYXsdFa2W-3ODJHT9NU"
SECRET_EXTERNAL_CONTACT = "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg"

# 路径配置
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
workspace = r"C:\Users\Administrator\.openclaw\workspace"
log_dir = os.path.join(workspace, "wecom_logs")
state_file = os.path.join(log_dir, ".state.json")

# 配置文件路径
config_file = os.path.join(project_dir, "config.json")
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
group_members_cache = {}  # {userid: group_nickname}
external_groups_cache = set()  # 已确认的外部群
internal_groups_cache = set()  # 已确认的内部群


def load_state():
    """加载状态文件"""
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
            return access_token_external
    except:
        pass
    return None


def is_external_group(roomid):
    """判断是否为外部群（缓存+API），保守策略：API失败时假设是外部群"""
    if roomid in internal_groups_cache:
        return False
    if roomid in external_groups_cache:
        return True
    
    # 调用外部群API判断
    token = get_access_token_external()
    if token:
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={token}"
        try:
            resp = requests.post(url, json={"chat_id": roomid}, timeout=5)
            data = resp.json()
            if data.get('errcode') == 0:
                external_groups_cache.add(roomid)
                # 缓存群成员信息（包括昵称为空的）
                member_list = data.get('group_chat', {}).get('member_list', [])
                for member in member_list:
                    userid = member.get('userid')
                    if userid and member.get('type') == 2:  # 外部联系人
                        # 优先使用群昵称，如果没有则用userid
                        group_nickname = member.get('group_nickname', '') or userid
                        group_members_cache[userid] = group_nickname
                return True
            elif data.get('errcode') == 90501:
                internal_groups_cache.add(roomid)
                return False
        except Exception as e:
            print(f"[WARN] 外部群API调用异常 {roomid}: {e}，假设为外部群", file=sys.stderr)
            # API调用失败，保守策略：假设是外部群
            return True  # ⚠️ 修改这里：从 False 改为 True
    # 无法获取token，保守策略：假设是外部群
    return True  # ⚠️ 修改这里：从 False 改为 True


def get_group_name(roomid):
    """获取群名（仅外部群）"""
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
        # 外部联系人：先尝试API，再尝试群成员缓存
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
            if name:  # 只有非空才使用
                user_cache[userid] = name
                return name
        
        # 查不到名字：可能是普通微信用户（非外部联系人）
        # 显示友好提示，而不是一堆乱码似的 userid
        display_name = "微信用户"
        user_cache[userid] = display_name
        return display_name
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


def filter_and_enrich(messages, debug_file=None):
    """过滤并增强消息：只保留外部群消息"""
    print(f"[INFO] 开始处理 {len(messages)} 条消息...", file=sys.stderr)
    
    # 调试：记录所有消息的判断结果
    if debug_file is None:
        debug_file = r"C:\Users\Administrator\.openclaw\workspace\wecom_logs\filter_debug.txt"
    
    with open(debug_file, 'w', encoding='utf-8') as f:
        f.write(f"Total messages: {len(messages)}\n\n")
        
        # 第一步：过滤消息（只保留外部群）
        external_messages = []
        for msg in messages:
            roomid = msg.get('roomid')
            seq = msg.get('seq', 0)
            msgtime = msg.get('msgtime', 0)
            
            # 跳过私聊（roomid为空）
            if not roomid:
                f.write(f"seq={seq} | SKIP (no roomid)\n")
                continue
            
            # 判断是否为外部群
            is_external = is_external_group(roomid)
            f.write(f"seq={seq} | room={roomid[:20]} | is_external={is_external}\n")
            
            if is_external:
                external_messages.append(msg)
            else:
                print(f"[INFO] 跳过非外部群消息: {roomid}", file=sys.stderr)
        
        f.write(f"\nFiltered: {len(external_messages)} external messages\n")
    
    print(f"[INFO] 过滤后保留 {len(external_messages)} 条外部群消息", file=sys.stderr)
    
    if not external_messages:
        return []
    
    # 第二步：增强消息（补充用户名和群名）
    # 收集所有用户ID和群ID
    userids = set()
    roomids = set()
    for msg in external_messages:
        if msg.get('from'):
            userids.add(msg['from'])
        for to in msg.get('tolist', []):
            userids.add(to)
        if msg.get('roomid'):
            roomids.add(msg['roomid'])
    
    # 获取群名
    for roomid in roomids:
        if roomid not in group_cache:
            group_cache[roomid] = get_group_name(roomid)
    
    # 获取用户名
    for userid in userids:
        if userid not in user_cache:
            user_cache[userid] = get_user_name(userid)
    
    # 构建只包含必要字段的消息（用户名、消息内容、时间、群聊名）
    enriched = []
    for msg in external_messages:
        new_msg = {}
        
        # 0. 保留seq用于状态更新（不输出到最终文件，但在状态更新时使用）
        new_msg['_seq'] = msg.get('seq', 0)
        
        # 1. 消息ID（用于去重） - 已移除，不输出
        # new_msg['msgid'] = msg.get('msgid', '')
        
        # 1. 用户名（from_name）
        if msg.get('from'):
            new_msg['from_name'] = user_cache.get(msg['from'], msg['from'])
        else:
            new_msg['from_name'] = ''
        
        # 2. 消息内容（content，只处理文本类型）
        if msg.get('msgtype') == 'text' and msg.get('text'):
            new_msg['content'] = msg['text'].get('content', '')
        else:
            new_msg['content'] = ''  # 非文本消息暂时留空
        
        # 3. 时间（格式化，UTC+8 时区，处理毫秒/秒级时间戳）
        msgtime = msg.get('msgtime')
        if msgtime:
            try:
                # 处理毫秒级（13位）和秒级（10位）时间戳
                msgtime_val = float(msgtime)
                if len(str(int(msgtime_val))) > 10:  # 毫秒级，转换为秒
                    msgtime_val = msgtime_val / 1000.0
                dt = datetime.fromtimestamp(msgtime_val, tz=timezone(timedelta(hours=8)))
                new_msg['time'] = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception as e:
                print(f"[WARN] 时间转换失败: {e}", file=sys.stderr)
                new_msg['time'] = str(msgtime)  # 转换失败则用原时间戳
        else:
            new_msg['time'] = ''
        
        # 4. 群聊名（room_name）
        if msg.get('roomid'):
            roomid = msg['roomid']
            if roomid not in group_cache:
                group_cache[roomid] = get_group_name(roomid)
            new_msg['room_name'] = group_cache.get(roomid, roomid)
        else:
            new_msg['room_name'] = ''
        
        enriched.append(new_msg)
    
    print(f"[SUCCESS] 增强完成", file=sys.stderr)
    return enriched


def save_by_group(messages):
    """按群分组保存消息（每个群一个文件）"""
    if not messages:
        return
    
    print(f"[DEBUG] save_by_group: 收到 {len(messages)} 条消息", file=sys.stderr)
    
    # 按room_name分组
    groups = {}
    for msg in messages:
        room_name = msg.get('room_name', '')
        # 如果 room_name 为空，用 roomid 作为备用
        if not room_name:
            room_name = msg.get('roomid', 'unknown_room')
        if room_name not in groups:
            groups[room_name] = []
        groups[room_name].append(msg)
    
    print(f"[DEBUG] 分组完成: {len(groups)} 个群", file=sys.stderr)
    
    # 每个群保存一个文件
    for room_name, msgs in groups.items():
        # 清理文件名非法字符
        safe_name = "".join(c for c in room_name if c not in r'\/:*?"<>|')
        date_str = datetime.now().strftime('%Y-%m-%d')
        filename = f"{safe_name}_{date_str}.json"
        filepath = os.path.join(log_dir, filename)
        
        print(f"[DEBUG] 保存路径: {filepath}", file=sys.stderr)
        
        # 增量保存：直接合并所有消息（不做去重，因为 msgid 已移除）
        existing = []
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    existing = json.load(f)
            except:
                existing = []
        
        # 合并新消息
        all_msgs = existing + msgs
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(all_msgs, f, ensure_ascii=False, indent=2)
        print(f"[SAVE] 已保存 {len(msgs)} 条新消息到: {filename} (总计: {len(all_msgs)})", file=sys.stderr)


def main():
    print("[INFO] 企业微信聊天记录（外部群专用）", file=sys.stderr)
    
    # 加载配置
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    with open(private_key_file, 'r', encoding='utf-8') as f:
        private_key = f.read()
    
    # 加载状态
    state = load_state()
    last_seq = state.get('last_seq', 0)
    
    # 初始化SDK
    archive = WeComChatArchive(dll_path=dll_file)
    archive.init(config['corpid'], config['secret'])
    
    # 获取参数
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
    
    # 过滤并增强消息（只保留外部群）
    enriched = filter_and_enrich(messages)
    
    if not enriched:
        print("[INFO] 无外部群消息", file=sys.stderr)
        print("[]")
        return 0
    
    # 按群分组保存
    save_by_group(enriched)
    
    # 更新状态
    max_seq = max(msg.get('_seq', 0) for msg in enriched)
    state['last_seq'] = max_seq
    state['last_pull_time'] = datetime.now().isoformat()
    save_state(state)
    print(f"[STATE] 已更新状态，last_seq={max_seq}", file=sys.stderr)
    
    # 输出JSON
    print(json.dumps(enriched, ensure_ascii=False, indent=2))
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
