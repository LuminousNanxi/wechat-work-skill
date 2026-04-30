---
name: zabbix-monitor
description: 监控 Zabbix 平台告警，自动检查灾难、严重、一般严重及以上级别的问题，搜索解决方案，并通过企业微信通知用户。触发词：检查zabbix告警、zabbix监控、查看zabbix问题、zabbix告警通知、查询zabbix problem。
---

# Zabbix Monitor

## 概述

自动监控 Zabbix 告警，发现问题时搜索解决方案，通过企业微信通知用户（不自动修复）。

## 完整监控流程

当触发词被检测到时，执行以下流程：

### 1. 检查 Zabbix 告警
```bash
cd skills/zabbix-monitor/scripts
python zabbix_monitor.py --severity 2
```

### 2. 如果发现问题
对每个告警问题执行：
- 提取问题关键词（如 "High memory utilization", "disk space"）
- 使用 `web_search` 搜索解决方案
- 整理方案要点（不执行修复）

### 3. 通过企业微信通知
使用 `message` 工具发送通知到企业微信：
```
🚨 Zabbix 告警通知

发现 N 个告警问题：

[问题1]
• 名称：[问题名称]
• 时间：[时间戳]
• 方案：[搜索到的解决方案摘要]

[问题2]
...
```

**重要：只提供方案，不执行任何修复操作。**

## 核心功能

1. **查询 Zabbix 问题** - 调用 Zabbix API 获取未解决问题
2. **搜索解决方案** - 对每个问题自动搜索网上解决方案
3. **企业微信通知** - 通过 OpenClaw message 工具发送通知
4. **不自动修复** - 只提供方案，禁止执行修复操作

## 使用方法

### 触发词（自动执行完整流程）
- "检查 zabbix 告警"
- "zabbix 监控"
- "查看 zabbix 问题"

### 手动检查（不通知）
```bash
cd skills/zabbix-monitor/scripts
python zabbix_monitor.py --severity 2
```

## 配置

### Zabbix 连接
配置文件：`skills/zabbix-monitor/scripts/config.json`
```json
{
  "zabbix_url": "http://zabbix.whieda.com/zabbix",
  "api_token": "8ed4fca31f947a4688e1b11721aca9227f4b9242590e4d655bac17ea896d1895"
}
```

### 企业微信配置
已配置在 `skills/wecom-chat-archive/scripts/config.json`，用于发送通知。

## 严重级别

- 0 = 未分类
- 1 = 信息
- **2 = 告警/警告** ⚠️ 默认监控阈值
- **3 = 一般严重** ⚠️
- **4 = 严重** 🔥
- **5 = 灾难** 💥

默认监控 **严重级别 >= 2** 的问题。

## 定时监控（推荐）

使用 cron 设置每5分钟自动检查：

```json
{
  "name": "Zabbix告警监控+方案推送",
  "schedule": {"kind": "every", "everyMs": 300000},
  "payload": {
    "kind": "agentTurn",
    "message": "检查 Zabbix 告警，发现问题后搜索解决方案并通过企业微信通知我。记住：只提供方案，不执行修复操作。",
    "timeoutSeconds": 300
  },
  "sessionTarget": "isolated"
}
```

## 脚本参数

### scripts/zabbix_monitor.py

- `--url`: Zabbix URL
- `--token`: API token
- `--severity`: 最小严重级别（默认 2）
- `--days`: 查询最近N天（默认 7天）
- `--output`: 输出格式（text/json）

示例：
```bash
# 查最近14天，严重级别>=3
python zabbix_monitor.py --days 14 --severity 3

# JSON 输出
python zabbix_monitor.py --output json
```

## 参考文档

- Zabbix API 文档：见 `references/zabbix-api.md`
- Problem.get 方法：https://www.zabbix.com/documentation/7.0/zh/manual/api/reference/problem/get
- 企业微信通知：使用 OpenClaw 的 `message` 工具
