---
name: earnings-revision
description: 盈利预期修正、管理层指引分析与盈余公告后漂移（PEAD）——跟踪分析师一致预期变化、盈利惊喜模式和管理层指引变动，适用于美股/港股。当用户询问earnings revision、guidance analysis、PEAD、美股/港股盈利分析时使用此技能。
category: analysis
license: Apache-2.0
---

# 盈利预期修正与指引分析 

## 概述

跟踪卖方分析师预期修正、管理层指引变化和盈余公告后价格漂移，生成投资信号。盈利修正是股票市场中最持久且有据可查的Alpha因子之一。

## 初始化

```
task_create(title="盈利修正分析", steps=["获取一致预期快照", "分析最近财报事件", "评估修正动量", "盈利质量检查", "输出信号"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 美股财务报表 | `us_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 美股分析师预期 | `us_stock_equity(sub_domain="analyst", stock_code="{code}")` |
| 美股行情 | `us_stock_equity(sub_domain="price", stock_code="{code}")` |
| 美股内幕交易 | `us_stock_equity(sub_domain="insider", stock_code="{code}")` |
| 港股财务报表 | `hk_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 港股分析师预期 | `hk_stock_equity(sub_domain="analyst", stock_code="{code}")` |
| 港股行情 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 盈利修正研报 | `report_search(query="{company} earnings revision guidance")` |
| 财报电话会纪要 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`us_stock_equity` / `hk_stock_equity`）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

### 批量数据获取

```
parallel:
 - us_stock_equity(sub_domain="financial_statement", stock_code="{code}")
 - us_stock_equity(sub_domain="analyst", stock_code="{code}")
 - us_stock_equity(sub_domain="price", stock_code="{code}")
 - us_stock_equity(sub_domain="insider", stock_code="{code}")
```

## 核心概念

### 修正信号层级（从强到弱）
1. 盈利惊喜（实际vs一致预期）→ PEAD 60-90天
2. 一致预期修正广度（上调vs下调比例）→ 3-6个月
3. 预期变化幅度 → 1-3个月
4. 管理层指引修正 → 即时+30-60天漂移
5. Whisper number偏差 → 1-2周

### PEAD交易规则
| 惊喜分位 | 平均60天漂移 | 策略 |
|---------|------------|------|
| Q5（最大惊喜） | +4~+8% | 做多，持有60-90天 |
| Q1（最差惊喜） | -4~-8% | 做空/回避 |

### 管理层指引分析
- "Raising full-year outlook" → 强正面信号
- "Withdrawing guidance" → 强负面信号
- "Narrowing to upper half" → 软性上调

### 盈利质量指标
- FCF转换率 > 0.8 = 好，< 0.5 = 差
- 应计比率 < 5% = 好，> 10% = 关注
- Non-GAAP与GAAP差距大 = 红旗

## 输出格式

```
## 盈利修正分析 — [Ticker]

### 一致预期快照
- 当前FY EPS一致预期: $X.XX (N位分析师)
- 30天修正: [上调/下调 X%]
- 预期离散度: [低/中/高]

### 最近财报事件
- EPS: $X.XX 实际 vs $X.XX 一致预期 (惊喜: +X%)
- 指引: [上调/维持/下调]

### 修正动量
- 广度: [+0.6 → 强上调动量]
- PEAD状态: [仍在60天漂移窗口内]

### 信号
- 方向: [看多/中性/看空]
- 置信度: [高/中/低]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `us_stock_equity` — 美股财务/分析师/行情/内幕交易
- `hk_stock_equity` — 港股财务/分析师/行情
- `report_search` — 盈利修正研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

- 实时一致预期数据需要专业终端，通过analyst sub_domain和report_search获取
- PEAD在公告后30天内最强，60天后显著衰减
- 指引撤回几乎总是负面信号
- "Beat and lower"（当季超预期但下调前瞻指引）通常净负面
