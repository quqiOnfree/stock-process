---
name: pair-trading
description: 配对交易策略——利用两个相关标的的价差/比率Z-score进行均值回归交易。当用户询问配对交易、价差交易、统计套利、均值回归、Z-score交易时使用此技能。
category: strategy
license: Apache-2.0
---

# 配对交易策略 

## 概述

选择两个高度相关的标的（如同行业股票），监控其价格比率（或价差）偏离均值的程度，在极端偏离时反向交易并等待均值回归。

## 初始化

```
task_create(title="配对交易分析", steps=["选择配对标的", "获取行情数据", "计算价差/比率", "Z-score信号", "回测验证", "输出方案"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股标的A行情 | `a_stock_equity(sub_domain="price", stock_code="{code_A}")` |
| A股标的B行情 | `a_stock_equity(sub_domain="price", stock_code="{code_B}")` |
| 美股标的行情 | `us_stock_equity(sub_domain="price", stock_code="{ticker}")` |
| 港股标的行情 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 行业分类（选配对） | `a_stock_industry(sub_domain="industry_classification")` |
| 指数成分（选配对） | `a_stock_equity(sub_domain="index_component", stock_code="{index}")` |
| 配对交易研报 | `report_search(query="配对交易 统计套利 {industry}")` |

### 三层降级路径

1. **首选**：标准工具（多市场 `price` sub_domain）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code_A}")
 - a_stock_equity(sub_domain="price", stock_code="{code_B}")
```

## 信号逻辑

1. **计算价格比率**：`ratio = close_A / close_B`
2. **滚动均值和标准差**：`mean = ratio.rolling(lookback).mean()`, `std = ratio.rolling(lookback).std()`
3. **Z-score**：`z = (ratio - mean) / std`
4. **信号生成**：
 - Z < -entry_z → 做多A，做空B（比率偏低，预期回归）
 - Z > +entry_z → 做空A，做多B（比率偏高，预期回归）
 - |Z| < exit_z → 平仓（已回归均值附近）

## 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| lookback | 60 | 均值和标准差的回看窗口 |
| entry_z | 2.0 | 入场Z-score阈值 |
| exit_z | 0.5 | 出场Z-score阈值 |

## 配对选择建议

**A股经典配对：**
- 中国平安(601318) vs 中国人寿(601628) — 保险行业
- 贵州茅台(600519) vs 五粮液(000858) — 白酒行业
- 招商银行(600036) vs 兴业银行(601166) — 银行行业
- 宁德时代(300750) vs 比亚迪(002594) — 新能源

**配对筛选条件：**
- 相关系数 > 0.8（过去1年日收益率）
- 同行业或同产业链
- 市值量级相近
- 协整检验通过（ADF检验p < 0.05）

## 输出格式

```
## 配对交易方案 — [标的A] vs [标的B]

### 配对统计
- 相关系数: [X.XX]
- 协整检验: [通过/未通过] (p=X.XX)
- 当前Z-score: [X.XX]
- 历史均值回归时间: [X天]

### 当前信号
- 方向: [做多A做空B / 做空A做多B / 无信号]
- Z-score: [X.XX]
- 入场条件: [已满足/未满足]

### 交易方案
- 标的A: [做多/做空] [代码] [X万元]
- 标的B: [做空/做多] [代码] [X万元]
- 止损: Z-score达到[X.X]时止损
- 止盈: Z-score回归到[X.X]时平仓
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情/指数成分
- `us_stock_equity` — 美股行情
- `hk_stock_equity` — 港股行情
- `a_stock_industry` — 行业分类
- `report_search` — 配对交易研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy

## 信号约定

- 标的A: `0.5` = 做多, `-0.5` = 做空, `0` = 空仓
- 标的B: 方向与A相反

## 注意事项

- 配对交易需要恰好2个标的
- 两个标的的日期索引必须对齐（使用内连接）
- 回看窗口填满前Z-score为NaN，信号填充为0
- A和B不能生成同方向信号，配对交易本质是多空对冲
- A股T+1制度限制了日内配对交易的灵活性
- 相关性可能在极端市场中崩溃（相关性趋向1）
