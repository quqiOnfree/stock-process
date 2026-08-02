---
name: volatility
description: 波动率策略——基于历史波动率百分位排名的均值回归交易。当用户询问波动率分析、HV、波动率策略、波动率均值回归时使用此技能。
category: strategy
license: Apache-2.0
---

# 波动率策略 

## 概述

利用历史波动率（HV）的百分位排名捕捉波动率均值回归：在低波动率区间建仓等待波动率扩张，在高波动率区间退出或做空以捕捉收缩。

## 初始化

```
task_create(title="波动率分析", steps=[
 "获取目标资产OHLCV数据",
 "计算历史波动率（HV）",
 "计算HV百分位排名",
 "生成波动率交易信号",
 "回测验证"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股行情 | `a_stock_equity(sub_domain="行情数据")` |
| A股指数行情 | `a_stock_index(sub_domain="指数行情")` |
| 港股行情 | `hk_stock_equity(sub_domain="行情数据")` |
| 美股行情 | `us_stock_equity(sub_domain="行情数据")` |
| 期权隐含波动率 | `option(sub_domain="期权行情")` |

### 三层降级路径

1. 首选：标准工具（行情数据）
2. 次选：`open_search`
3. 兜底：`open_search(query="历史波动率计算")`

## 核心概念

### 信号逻辑

1. **计算HV**：过去 `hv_window` 天收益率的年化标准差
2. **百分位排名**：HV在过去 `lookback` 天中的百分位位置（0-100）
3. **信号生成**：
 - 百分位 < `low_pct` → 做多（波动率低，等待扩张）
 - 百分位 > `high_pct` → 退出/做空（波动率高，等待收缩）
 - 中间区域 → 维持当前仓位

### 关键实现

- HV = `returns.rolling(hv_window).std() * sqrt(252)`（年化）
- 百分位 = `hv.rolling(lookback).rank(pct=True) * 100`
- 加密货币使用365而非252作为年化因子

### 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| hv_window | 20 | 历史波动率计算窗口 |
| lookback | 120 | 百分位排名回看期 |
| low_pct | 20.0 | 低波动率阈值（百分位） |
| high_pct | 80.0 | 高波动率阈值（百分位） |
| annualize | 252 | 年化因子（A股252，加密365） |

## 输出格式

信号约定：`1` = 做多（低波动率区间），`-1` = 做空（高波动率区间），`0` = 观望

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 本 SKILL.md | 波动率策略完整指南 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` / `a_stock_index` — A股数据
- `us_stock_equity` / `hk_stock_equity` — 海外市场数据
- `option` — 期权隐含波动率

### 内置脚本依赖
```bash
pip install pandas numpy
```

## 注意事项

1. lookback窗口填满前数据不足以计算百分位，信号应为0（`fillna`）
2. 波动率不是方向——低波动率做多不保证价格上涨，只是波动率扩张统计上更可能
3. 加密货币7×24交易，`annualize` 应设为365
4. 波动率聚集效应：高波动率后往往跟随高波动率，均值回归需要时间
5. 建议结合趋势指标使用，避免在强趋势中逆势操作
