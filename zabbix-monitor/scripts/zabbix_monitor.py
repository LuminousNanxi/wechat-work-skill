#!/usr/bin/env python3
"""
Zabbix Monitor Script
监控 Zabbix 告警，检查指定严重级别以上的问题
"""

import argparse
import json
import os
import sys
import requests
from datetime import datetime

# 修复 Windows 控制台 UTF-8 输出问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 默认配置
DEFAULT_CONFIG = {
    "zabbix_url": "",
    "api_token": "",
    "wecom": {
        "corpid": "wwed3c3fbf8970d699",
        "agentid": 1000009,
        "secret": "7prRhRPPhqToqqOUW4jLHHKY3TcdNHg10UpV2ILnLrg",
        "touser": "YangXiYan"
    }
}

# 严重级别映射
SEVERITY_MAP = {
    0: "未分类",
    1: "信息",
    2: "告警",
    3: "一般严重",
    4: "严重",
    5: "灾难"
}

SEVERITY_EMOJI = {
    3: "⚠️",
    4: "🔥",
    5: "💥"
}


def load_config():
    """加载配置文件"""
    config_path = os.path.join(os.path.dirname(__file__), "config.json")
    config = DEFAULT_CONFIG.copy()
    
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
                config.update(file_config)
        except Exception as e:
            print(f"警告: 无法读取配置文件: {e}", file=sys.stderr)
    
    # 环境变量覆盖
    if os.getenv("ZABBIX_URL"):
        config["zabbix_url"] = os.getenv("ZABBIX_URL")
    if os.getenv("ZABBIX_TOKEN"):
        config["api_token"] = os.getenv("ZABBIX_TOKEN")
    
    return config


def call_zabbix_api(url, token, method, params, use_bearer=True):
    """调用 Zabbix API"""
    api_url = url.rstrip('/') + '/api_jsonrpc.php'
    
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": 1
    }
    
    # Zabbix 5.4+ 使用 Bearer token，不需要 auth 字段
    if not use_bearer:
        payload["auth"] = token
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "ZabbixMonitor/1.0"
    }
    
    # Zabbix 5.4+ 使用 Bearer token 认证
    if use_bearer:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        response = requests.post(api_url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()
        
        if "error" in result:
            print(f"API 错误: {result['error']}", file=sys.stderr)
            return None
        
        return result.get("result")
    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}", file=sys.stderr)
        return None


def get_problems(url, token, severities=None, recent=False, days=7):
    """获取 Zabbix 问题"""
    params = {
        "output": "extend",
        "selectTags": "extend",
        "selectSuppressionData": "extend",
        "recent": recent
    }
    
    # 时间过滤：只查询最近N天的问题
    if days > 0:
        from datetime import datetime, timedelta
        time_from = int((datetime.now() - timedelta(days=days)).timestamp())
        params["time_from"] = time_from
    
    if severities:
        params["severities"] = severities
    
    return call_zabbix_api(url, token, "problem.get", params, use_bearer=True)


def format_time(timestamp):
    """格式化时间戳"""
    try:
        return datetime.fromtimestamp(int(timestamp)).strftime('%Y-%m-%d %H:%M:%S')
    except:
        return str(timestamp)


def format_problems(problems, output_format='text'):
    """格式化问题输出"""
    if not problems:
        return "✅ 未发现告警问题" if output_format == 'text' else json.dumps([], ensure_ascii=False)
    
    if output_format == 'json':
        return json.dumps(problems, ensure_ascii=False, indent=2)
    
    # 统计各级别数量
    severity_count = {}
    for p in problems:
        sev = int(p.get('severity', 0))
        severity_count[sev] = severity_count.get(sev, 0) + 1
    
    # Text 格式输出
    lines = []
    
    # 顶部统计信息
    lines.append(f"🚨 Zabbix 告警通知")
    lines.append(f"发现 {len(problems)} 个告警问题")
    
    # 各级别统计
    if severity_count:
        stats = []
        for sev in sorted(severity_count.keys(), reverse=True):
            name = SEVERITY_MAP.get(sev, "未知")
            emoji = SEVERITY_EMOJI.get(sev, "•")
            stats.append(f"{emoji}{name}: {severity_count[sev]}个")
        lines.append(" | ".join(stats))
    
    lines.append("=" * 50)
    lines.append("")
    
    # 问题详情
    for i, problem in enumerate(problems, 1):
        severity = int(problem.get('severity', 0))
        emoji = SEVERITY_EMOJI.get(severity, "•")
        severity_name = SEVERITY_MAP.get(severity, "未知")
        problem_name = problem.get('name', 'N/A')
        
        # 中文翻译映射
        name_translations = {
            "Windows: FS [(C:)]: Space is critically low (used > 90%, total 500.0GB)": "Windows: C盘空间严重不足（使用率>90%，总容量500GB）",
            "Windows: High memory utilization (>90% for 5m)": "Windows: 内存使用率过高（>90%持续5分钟）",
            "Windows: High swap space usage (less than 20% free)": "Windows: 交换空间使用率过高（剩余<20%）"
        }
        
        chinese_name = name_translations.get(problem_name, problem_name)
        
        lines.append(f"{i}. {emoji} [{severity_name}] {problem_name}")
        lines.append(f"   中文: {chinese_name}")
        lines.append(f"   🕒 时间: {format_time(problem.get('clock', 0))}")
        
        # 解决方案
        solutions = {
            "Windows: FS [(C:)]: Space is critically low (used > 90%, total 500.0GB)": [
                "运行磁盘清理：cleanmgr /d C:",
                "删除临时文件：%temp%、C:\\Windows\\Temp",
                "移动大文件到其他盘",
                "卸载不常用软件：appwiz.cpl",
                "用 TreeSize 分析 C:\\ 空间占用"
            ],
            "Windows: High memory utilization (>90% for 5m)": [
                "任务管理器检查：taskmgr",
                "结束异常/僵尸进程",
                "调整虚拟内存：sysdm.cpl",
                "考虑升级物理内存"
            ],
            "Windows: High swap space usage (less than 20% free)": [
                "确保 C 盘有足够空间",
                "调整分页文件大小：设为物理内存1.5-2倍",
                "考虑增加物理内存"
            ]
        }
        
        if problem_name in solutions:
            lines.append("   💡 解决方案:")
            for sol in solutions[problem_name]:
                lines.append(f"      • {sol}")
        
        lines.append("")
    
    return '\n'.join(lines)


def send_wecom_notification(config, message):
    """发送企业微信通知（支持长消息分批发送）"""
    wecom_config = config.get('wecom', {})
    if not wecom_config:
        print("警告: 未配置企业微信通知", file=sys.stderr)
        return False
    
    corpid = wecom_config.get('corpid')
    secret = wecom_config.get('secret')
    agentid = wecom_config.get('agentid')
    touser = wecom_config.get('touser', '@all')
    
    if not all([corpid, secret, agentid]):
        print("警告: 企业微信配置不完整", file=sys.stderr)
        return False
    
    try:
        # 获取 access_token
        token_url = f'https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={corpid}&corpsecret={secret}'
        resp = requests.get(token_url, timeout=10)
        token_data = resp.json()
        
        if token_data.get('errcode') != 0:
            print(f"获取企业微信token失败: {token_data}", file=sys.stderr)
            return False
        
        access_token = token_data['access_token']
        send_url = f'https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}'
        
        # 企业微信单条消息限制约2048字符，留出100字符余量
        MAX_LEN = 1900
        
        if len(message) <= MAX_LEN:
            # 消息较短，直接发送
            return _send_single_message(send_url, agentid, touser, message)
        else:
            # 消息太长，分批发送
            print(f"消息过长({len(message)}字符)，分批发送...")
            lines = message.split('\n')
            batch = []
            batch_num = 1
            
            for line in lines:
                batch.append(line)
                current_msg = '\n'.join(batch)
                if len(current_msg) > MAX_LEN:
                    # 发送当前批次（去掉最后一行，因为那行让它超长了）
                    batch.pop()
                    current_msg = '\n'.join(batch)
                    if current_msg:
                        suffix = f"\n\n(第{batch_num}部分，未完待续...)"
                        _send_single_message(send_url, agentid, touser, current_msg + suffix)
                        batch_num += 1
                    # 新批次从刚才那行开始
                    batch = [line]
            
            # 发送最后一批
            if batch:
                current_msg = '\n'.join(batch)
                suffix = f"\n\n(第{batch_num}部分，完)"
                _send_single_message(send_url, agentid, touser, current_msg + suffix)
            
            return True
            
    except Exception as e:
        print(f"企业微信通知异常: {e}", file=sys.stderr)
        return False


def _send_single_message(send_url, agentid, touser, content):
    """发送单条企业微信消息"""
    data = {
        'touser': touser,
        'msgtype': 'text',
        'agentid': agentid,
        'text': {
            'content': content
        },
        'safe': 0
    }
    
    resp = requests.post(send_url, json=data, timeout=10)
    result = resp.json()
    
    if result.get('errcode') == 0:
        print(f"✅ 企业微信通知已发送（{len(content)}字符）")
        return True
    else:
        print(f"❌ 企业微信通知发送失败: {result}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(description='Zabbix 监控告警检查')
    parser.add_argument('--url', help='Zabbix URL (可选，优先使用配置文件)')
    parser.add_argument('--token', help='API Token (可选，优先使用配置文件)')
    parser.add_argument('--severity', type=int, default=2, help='最小严重级别 (0-5, 默认 2=告警/警告)')
    parser.add_argument('--recent', action='store_true', help='包含最近已解决的问题')
    parser.add_argument('--days', type=int, default=7, help='查询最近N天的问题 (0=不限制, 默认 7天)')
    parser.add_argument('--output', choices=['text', 'json'], default='text', help='输出格式')
    parser.add_argument('--notify', action='store_true', help='发送企业微信通知')
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config()
    
    # 命令行参数覆盖
    url = args.url or config.get('zabbix_url')
    token = args.token or config.get('api_token')
    
    if not url or not token:
        print("错误: 缺少 Zabbix URL 或 API Token", file=sys.stderr)
        print("请配置 config.json 或设置环境变量 ZABBIX_URL, ZABBIX_TOKEN", file=sys.stderr)
        sys.exit(1)
    
    # 验证严重级别
    if args.severity < 0 or args.severity > 5:
        print("错误: 严重级别必须在 0-5 之间", file=sys.stderr)
        sys.exit(1)
    
    # 获取问题
    severities = list(range(args.severity, 6))  # 从指定级别到最高级
    problems = get_problems(url, token, severities, args.recent, args.days)
    
    if problems is None:
        sys.exit(1)
    
    # 按严重级别排序（高到低）
    problems.sort(key=lambda x: int(x.get('severity', 0)), reverse=True)
    
    # 输出结果
    output = format_problems(problems, args.output)
    print(output)
    
    # 发送企业微信通知
    if args.notify and problems:
        send_wecom_notification(config, output)
    
    # 如果有问题，返回非零退出码
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
