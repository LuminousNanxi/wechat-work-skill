---
name: wecom-chat-archive
description: 企业微信会话内容存档与查询。通过官方SDK获取企业微信聊天记录，支持文本、图片、语音、视频、文件等多种消息类型的解密与解析。触发场景：(1) 获取企业微信聊天记录，(2) 拉取企业微信消息，(3) 查看企业微信会话历史，(4) 导出指定时间范围的聊天记录，(5) 企业微信会话存档查询，(6) 客户聊天记录追溯。
---

# 企业微信会话存档技能

## 功能描述
通过企业微信官方 SDK 获取会话内容存档，支持文本、图片、语音、视频、文件等多种消息类型的解密与解析。

## 前置要求
使用此技能前，必须完成以下配置：

### 1. 企业微信后台配置
- 登录企业微信管理后台
- 进入「管理工具」→「聊天内容存档」
- 开启会话存档功能
- 配置 RSA 公钥（2048bit，PKCS1 格式）
- 获取 **Secret**（存档密钥）

### 2. 获取企业信息
- **corpid**：我的企业 → 企业信息 → 企业ID
- **secret**：管理工具 → 聊天内容存档 → Secret
- **RSA 私钥**：与后台配置公钥配对的私钥（PEM 格式）

### 3. 下载 SDK
从官方下载 Windows SDK：
```
https://wwcdn.weixin.qq.com/node/wework/images/sdk_win_v3.zip
```
解压后将 `WeWorkFinanceSdk.dll` 放到技能目录。

### 4. 安装 Python 依赖
```bash
pip install pycryptodome
```

## 配置文件
在技能目录创建 `config.json`（此文件包含敏感信息，不会提交到 Git）：

```json
{
  "corpid": "your_corpid_here",
  "secret": "your_secret_here",
  "private_key_path": "private_key.pem"
}
```

同时创建 `private_key.pem` 文件，放入 RSA 私钥内容。

## 使用方法

### 基础用法
用户只需说：
> "获取企业微信聊天记录"

AI 会自动：
1. 读取配置文件
2. 初始化 SDK
3. 拉取并解密消息
4. 返回格式化的聊天记录

### 高级用法
指定参数：
> "获取企业微信聊天记录，从 seq=1000 开始，拉取 500 条"

## 脚本说明
- `scripts/wecom_chat_archive.py` - 主脚本，包含完整的 SDK 封装和消息解密逻辑
- `scripts/test_*.py` - 测试脚本
- `config.json` - 配置文件（不提交 Git）
- `private_key.pem` - RSA 私钥文件（不提交 Git）
- `WeWorkFinanceSdk.dll` - 企业微信官方 SDK（与脚本同目录）

## 注意事项
1. 每次最多拉取 1000 条，超过 5 天的消息无法获取
2. API 频率限制：4000 次/分钟
3. **私钥和 Secret 是敏感信息，切勿提交到 Git 仓库**
4. 首次拉取使用 `seq=0`，后续使用返回的最大 seq 继续拉取
5. 消息类型包括：文本、图片、语音、视频、文件、链接、红包、会议等

## 输出格式
解密后的消息为 JSON 格式，包含：
- `msgid` - 消息ID
- `action` - 动作（send/recall/switch）
- `from` - 发送方
- `tolist` - 接收方列表
- `roomid` - 群ID（单聊为空）
- `msgtime` - 时间戳
- `msgtype` - 消息类型
- 具体消息内容（根据 msgtype 不同）

## 错误处理
- 如果 SDK 初始化失败：检查 corpid 和 secret 是否正确
- 如果解密失败：检查 RSA 私钥是否匹配后台配置的公钥
- 如果拉取失败：检查网络、代理设置、API 频率限制
