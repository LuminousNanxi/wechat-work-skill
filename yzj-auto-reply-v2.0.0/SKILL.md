---
name: yzj-auto-reply
description: 云之家消息自动回复（省token版）。本地守护进程自动处理简单消息（零token），专业问题连接金蝶离线知识库（12000+篇文档）生成专业回复，找不到再查金蝶云社区线上知识。用户说"开启自动回复"、"关闭自动回复"、"执行一下自动回复"、"处理待回复消息"时触发。依赖 yzj-chat npm 包和本地 Node.js 环境。
---

# 云之家自动回复（省 Token 版）

## 架构

两层处理，最大化节省 token：

1. **本地守护进程**（零 token）：每 3 分钟检查未读消息，简单消息直接模板回复
2. **金蝶知识库集成**：专业问题优先检索金蝶离线知识库（12000+篇），找不到再查金蝶云社区
3. **AI 按需处理**：仅复杂问题才触发 AI，用户手动说"执行一下"时处理

## 触发场景

- "开启自动回复" → 启动本地守护进程
- "关闭自动回复" → 停止守护进程
- "执行一下自动回复" / "处理待回复消息" → 处理 pending 文件中的专业消息
- "自动回复状态" → 检查守护进程运行状态

## 前置条件

1. **Node.js** 已安装（v18+）
2. **yzj-chat** npm 包已安装：`npx -y yzj-chat` 或全局安装
3. **云之家 Cookie** 已缓存：首次需通过浏览器扫码登录，Cookie 存储在 `~/.yzj-chat/cookies.json`

如果 Cookie 不存在或已过期，使用 Playwright 打开登录页让用户扫码：
```bash
npx -y yzj-chat --login
```

## 文件结构

```
~/.qoderwork/skills/yzj-auto-reply/
├── SKILL.md
└── scripts/
    ├── watcher.mjs        # 本地守护进程（分类+模板回复+写pending）
    ├── check-unread.mjs   # 检测未读消息
    ├── send-reply.mjs     # 发送回复
    ├── mark-read.mjs      # 标记已读
    └── search-kb.mjs      # 搜索ERP知识库（可选）

~/Library/LaunchAgents/com.qoderwork.yzj-watcher.plist  # macOS 守护配置
~/.yzj-chat/cookies.json          # 登录凭证（自动生成）
~/.yzj-chat/pending-messages.json # 待AI处理的专业消息（自动生成）
~/.yzj-chat/watcher.log           # 守护进程日志
```

## 开启自动回复

### macOS

1. 生成 launchd 配置（注意替换 NODE_PATH 为实际 node 路径）：

```bash
NODE_PATH=$(which node)
SKILL_DIR="$HOME/.qoderwork/skills/yzj-auto-reply/scripts"

cat > ~/Library/LaunchAgents/com.qoderwork.yzj-watcher.plist << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.qoderwork.yzj-watcher</string>
    <key>ProgramArguments</key>
    <array>
        <string>${NODE_PATH}</string>
        <string>${SKILL_DIR}/watcher.mjs</string>
        <string>--once</string>
    </array>
    <key>StartInterval</key><integer>180</integer>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key><string>$(dirname $NODE_PATH):/usr/local/bin:/usr/bin:/bin</string>
        <key>HOME</key><string>$HOME</string>
        <key>NODE_TLS_REJECT_UNAUTHORIZED</key><string>0</string>
    </dict>
    <key>StandardOutPath</key><string>$HOME/.yzj-chat/watcher.log</string>
    <key>StandardErrorPath</key><string>$HOME/.yzj-chat/watcher-error.log</string>
    <key>RunAtLoad</key><true/>
</dict>
</plist>
EOF
```

2. 启动：
```bash
launchctl load ~/Library/LaunchAgents/com.qoderwork.yzj-watcher.plist
```

### 验证运行
```bash
tail -5 ~/.yzj-chat/watcher.log
```

## 关闭自动回复

```bash
launchctl unload ~/Library/LaunchAgents/com.qoderwork.yzj-watcher.plist
```

## 处理专业消息（AI 按需）

当用户说"执行一下"时：

1. 运行 `cat ~/.yzj-chat/pending-messages.json`
2. 若文件不存在 → 告知"没有待处理的专业消息"
3. 对每个 item：
   - 读取 messages 上下文和 kbResults（知识库预搜索结果）
   - 若 kbResults 为空且是专业问题 → 用 WebSearch 补充
   - 生成回复（简洁专业，2-5句话）
   - **先发送回复**，**再标记已读**
4. 全部处理完后删除 pending 文件

发送命令：
```bash
# 私聊回复
node ~/.qoderwork/skills/yzj-auto-reply/scripts/send-reply.mjs "<groupId>" "<内容>"
# 群聊回复（@对方）
node ~/.qoderwork/skills/yzj-auto-reply/scripts/send-reply.mjs "<groupId>" "<内容>" "<senderId>"
# 标记已读
node ~/.qoderwork/skills/yzj-auto-reply/scripts/mark-read.mjs "<groupId>"
```

## 本地守护分类规则

watcher.mjs 自动处理（零 token）：

| 消息类型 | 示例 | 处理方式 |
|---------|------|---------|
| 表情/贴图 | [doge] [笑哭] | 仅标记已读 |
| 简单确认 | 好的、收到、OK | 仅标记已读 |
| 问候 | 你好、在吗 | 模板回复"在的，什么事？" |
| 寒暄 | 哈哈、666 | 模板简单回应 |
| **专业问题** | 财务共享怎么配置 | 写入 pending，等 AI 处理 |
| **订阅/服务号** | 打卡提醒、审批通知 | 跳过，不拉取、不回复、不标记已读 |

## 回复生成指南

AI 处理 pending 消息时：
- 风格：简洁专业，职场语气，言简意赅
- 有知识库结果时基于文档生成准确回复
- 一般 2-5 句话
- 敏感话题（决策/金额/人事）→ 跳过不回复
- 系统通知类 → 跳过

## 金蝶知识库集成

内置金蝶离线知识库连接，包含金蝶产品文档 12000+ 篇，涵盖财务共享、费用报销、总账、应付、预算、税务、固定资产、管理会计等全模块。

**查询优先级：**
1. 优先搜索金蝶离线知识库（本地秒级响应）
2. 离线库未匹配时，查询金蝶VIP知识库（vip.kingdee.com）和金蝶云社区（club.kdcloud.com）线上知识

守护进程检测到专业问题时，自动搜索金蝶知识库提取相关文档摘要，写入 pending 的 kbResults 字段。AI 处理时基于金蝶知识库内容生成准确、专业的回复。

知识库文件通过 `kingdee-knowledge-crawler` skill 获取，存放在 `erp_knowledge_base_multi/` 目录的金蝶分类下。

## Token 消耗估算

| 场景 | Token/天 |
|------|----------|
| 日常无专业消息 | **0** |
| 有专业消息（按需触发） | ~2500/条 |
| 对比纯定时轮询方案 | 节省 **95%+** |
