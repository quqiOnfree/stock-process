---
name: earnings-forecast
description: 盈利预测与一致预期分析（自上而下/自下而上预测法/SUE/PEAD/分析师预期修正），捕捉业绩超预期交易机会。当用户询问盈利预测、业绩超预期、SUE、PEAD、分析师预期修正时使用此技能。
category: analysis
license: Apache-2.0
---

# 盈利预测与一致预期 

## 概述

围绕企业盈利预测和市场一致预期偏差构建交易信号。核心逻辑：股价短期由盈利预期差驱动，捕捉「预期差」比预测绝对盈利更有价值。

## 初始化

```
task_create(title="盈利预测分析", steps=["构建盈利预测", "获取一致预期", "计算SUE", "PEAD信号判断", "分析师动量评估", "输出报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 财务报表（收入/利润） | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 财务指标（ROE/毛利率等） | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 分析师预期/评级 | `a_stock_equity(sub_domain="analyst", stock_code="{code}")` |
| 业绩预告/快报 | `a_stock_equity(sub_domain="announcement", stock_code="{code}")` |
| 个股行情（PEAD验证） | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 宏观GDP预测 | `macro(sub_domain="gdp")` |
| 行业数据 | `a_stock_industry(sub_domain="industry_index")` |
| 一致预期研报 | `report_search(query="{company} 盈利预测 一致预期 EPS")` |
| 业绩预告汇总 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity(analyst)` / `a_stock_equity(financial_statement)`）
2. **次选**：`open_search` — 知识库检索一致预期
3. **兜底**：`open_search(query="...")` — 互联网搜索分析师预期

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="financial_statement", stock_code="{code}")
 - a_stock_equity(sub_domain="analyst", stock_code="{code}")
 - a_stock_equity(sub_domain="announcement", stock_code="{code}")
 - a_stock_equity(sub_domain="price", stock_code="{code}")
```

## 核心概念

### SUE（标准化未预期盈利）
```
SUE = (actual_EPS - consensus_EPS) / std(actual_EPS - consensus_EPS)
SUE > +2.0: 大幅超预期 → 强买入信号
SUE < -2.0: 大幅低于预期 → 强卖出信号
```

### PEAD（盈余公告后漂移）
业绩公告后，超预期方向的股价漂移可持续30-60个交易日。
A股PEAD策略：SUE > +1.5 买入持有40个交易日。

### 分析师预期修正动量
- ERM（预期修正比率）= (上调家数 - 下调家数) / 总覆盖家数
- ERM > +0.3 且 eps_change_pct > +5% → 买入信号

### 财报日历（A股关键时间节点）

| 时间 | 事件 | 策略动作 |
|------|------|---------|
| 1月中旬 | 年报业绩预告披露高峰 | 抢先捕捉预期差 |
| 3-4月 | 年报正式发布 | 确认SUE，PEAD建仓 |
| 7月中旬 | 中报业绩预告 | 半年度预期修正 |
| 10月31日 | 三季报截止日 | Q3数据验证全年预期 |

## 输出格式

```
## 盈利预测分析 — [标的代码] [公司名称]

### 盈利预测
- 预测方法：[Top-Down / Bottom-Up]
- 预测EPS：[X元]

### 一致预期对比
- 一致预期EPS：[X元]
- SUE：[+X.X]
- 预期离散度：[X.X]

### 分析师动量
- ERM：[+X.X]
- 预期变化幅度：[+X%]

### 信号判断
- SUE信号：[强买入/买入/无/卖出/强卖出]
- PEAD建仓窗口：[是/否]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 财务报表/财务指标/分析师/公告/行情
- `a_stock_industry` — 行业数据
- `macro` — 宏观GDP
- `report_search` — 盈利预测研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

- 一致预期数据需要专业终端，通过 `a_stock_equity(analyst)` 和 `report_search` 获取
- SUE计算需要至少8个季度的历史预测偏差数据
- 业绩预告比正式财报更早但精度较低
- 一次性损益会扭曲EPS，需用扣非EPS
- 小市值股票分析师覆盖少，一致预期统计意义弱
