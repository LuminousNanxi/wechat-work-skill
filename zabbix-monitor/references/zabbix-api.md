# Zabbix API 参考

## Problem.get 方法

### 描述
检索问题（告警）信息。

### 参数

| 参数 | 类型 | 描述 |
|------|------|------|
| output | query | 输出字段，建议使用 "extend" 获取所有字段 |
| severities | integer/array | 按严重级别过滤 (0-5) |
| recent | boolean | true=返回未解决和最近已解决的问题；false=仅返回未解决的问题（默认） |
| selectTags | query | 返回问题的标签信息 |
| selectSuppressionData | query | 返回抑制数据 |
| sortfield | string/array | 排序字段，如 "eventid" |
| sortorder | string/array | 排序方式，"ASC" 或 "DESC" |

### 严重级别

| 值 | 名称 | 中文 | Emoji |
|----|------|------|-------|
| 0 | Not classified | 未分类 | • |
| 1 | Information | 信息 | ℹ️ |
| 2 | Warning | 告警 | ⚠️ |
| 3 | Average | 一般严重 | ⚠️ |
| 4 | High | 严重 | 🔥 |
| 5 | Disaster | 灾难 | 💥 |

### 请求示例

```json
{
  "jsonrpc": "2.0",
  "method": "problem.get",
  "params": {
    "output": "extend",
    "severities": [3, 4, 5],
    "recent": false,
    "sortfield": ["eventid"],
    "sortorder": "DESC"
  },
  "auth": "API_TOKEN_HERE",
  "id": 1
}
```

### 响应示例

```json
{
  "jsonrpc": "2.0",
  "result": [
    {
      "eventid": "1245463",
      "source": "0",
      "object": "0",
      "objectid": "15112",
      "clock": "1472457242",
      "ns": "209442442",
      "name": "Zabbix agent on localhost is unreachable for 5 minutes",
      "acknowledged": "0",
      "severity": "3",
      "suppressed": "0",
      "tags": [
        {"tag": "environment", "value": "production"}
      ]
    }
  ],
  "id": 1
}
```

## 认证方式

### API Token (Zabbix 5.4+)
在请求的 `auth` 字段直接使用 API token：

```json
{
  "auth": "your-api-token-here"
}
```

或在 HTTP 头中使用 Bearer 认证：
```
Authorization: Bearer your-api-token-here
```

## API 端点

Zabbix API 端点通常是：
```
https://your-zabbix-server/zabbix/api_jsonrpc.php
```

## 参考链接

- 官方文档：https://www.zabbix.com/documentation/7.0/zh/manual/api/reference/problem/get
- Zabbix API 概览：https://www.zabbix.com/documentation/7.0/zh/manual/api
