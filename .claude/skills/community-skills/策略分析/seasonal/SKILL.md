---
name: seasonal
description: 季节性/日历效应策略——基于月份效应、星期效应等时间规律生成交易信号。当用户询问季节性效应、日历效应、春季躁动、Sell in May时使用此技能。
category: strategy
license: Apache-2.0
---

# 季节性/日历效应策略 

## 概述

利用金融市场中的时间规律性（月份效应、星期效应等）生成交易信号。例如A股"春季躁动"（1-3月）和"五月卖出"效应。

## 初始化

```
task_create(title="季节性效应分析", steps=[
 "获取目标资产历史行情数据",
 "按月份/星期统计收益分布",
 "识别显著的日历效应",
 "生成季节性交易信号",
 "回测验证效应稳定性"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股历史行情 | `a_stock_equity(sub_domain="行情数据")` |
| A股指数历史行情 | `a_stock_index(sub_domain="指数行情")` |
| 港股历史行情 | `hk_stock_equity(sub_domain="行情数据")` |
| 美股历史行情 | `us_stock_equity(sub_domain="行情数据")` |
| 宏观日历事件 | `macro(sub_domain="经济日历")` |
| 季节性效应研究 | `report_search(query="A股季节性效应 春季躁动")` |

### 三层降级路径

1. 首选：标准工具（如上表）
2. 次选：`open_search`
3. 兜底：`open_search(query="季节性效应统计")`

### 批量数据获取

```
parallel: [
 a_stock_index(sub_domain="指数行情"),
 a_stock_equity(sub_domain="行情数据"),
 report_search(query="季节性效应 日历效应")
]
```

## 核心概念

### 信号逻辑

#### 月份效应（默认）

- 指定看多月份 → 做多
- 指定看空月份 → 做空/空仓
- 其他月份 → 空仓

#### 星期效应（可选叠加）

- 周一/周五效应
- 月初/月末效应

#### 组合模式

月份信号 × 星期信号，两者同时确认才开仓。

### 常见日历效应参考

| 效应 | 描述 | 参考配置 |
|------|------|---------|
| 春季躁动 | A股1-3月上涨概率较高 | bullish_months=[1,2,3] |
| 五月卖出 | 5-10月表现较弱 | bearish_months=[5,6,7,8,9,10] |
| 年末效应 | 12月机构调仓 | bullish_months=[11,12] |
| 周一效应 | 周一收益偏低 | bearish_weekdays=[0] |
| 周五效应 | 周五收益偏高 | bullish_weekdays=[4] |

### 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| bullish_months | [1, 2, 3, 11, 12] | 看多月份 |
| bearish_months | [5, 6, 7, 8, 9] | 看空月份 |
| use_weekday | False | 是否启用星期效应 |
| bullish_weekdays | [4] | 看多星期（0=周一，4=周五） |
| bearish_weekdays | [0] | 看空星期 |

## 输出格式

信号约定：`1` = 做多（看多窗口），`-1` = 做空（看空窗口），`0` = 空仓

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 本 SKILL.md | 季节性策略完整指南 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` / `a_stock_index` — A股行情数据
- `us_stock_equity` / `hk_stock_equity` — 海外市场数据
- `report_search` — 季节性效应研报

### 内置脚本依赖
```bash
pip install pandas numpy
```

## 注意事项

1. `pd.DatetimeIndex.month` 从1开始（1=一月）
2. `pd.DatetimeIndex.weekday` 从0开始（0=周一，4=周五）
3. 季节性策略是统计规律而非确定性信号，注意回测样本量
4. 中性月份（既不在bullish也不在bearish中）应输出0，不能跳过
5. 日历效应可能随市场结构变化而减弱，需定期重新验证
