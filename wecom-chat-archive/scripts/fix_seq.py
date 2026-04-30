#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys

# 读取文件
with open('fetch_external_groups.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 替换1: 修改 max_seq 的计算方式
old = "max_seq = max(msg.get('_seq',0) for msg in enriched)"
new = "max_seq = max((msg.get('seq', 0) for msg in messages), default=last_seq)"
content = content.replace(old, new)

# 写回文件
with open('fetch_external_groups.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('修改完成！')
