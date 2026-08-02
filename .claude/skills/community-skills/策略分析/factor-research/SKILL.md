---
name: factor-research
description: 量化因子研究——因子构建、IC分析、因子衰减、多空组合回测、因子正交化和因子合成、多因子截面选股。当用户询问因子研究、因子IC、因子衰减、因子正交化、Alpha因子、因子合成、多因子选股、截面排名时使用此技能。
category: analysis
license: Apache-2.0
---

# 量化因子研究 

## 概述

系统化的量化因子研究框架，覆盖因子构建、有效性检验、衰减分析、多空组合回测、因子合成与多因子组合构建。适用于A股多因子选股模型的因子开发和评估。

## 初始化

```
task_create(title="因子研究", steps=["因子定义与构建", "因子数据获取", "IC分析", "分层回测", "因子衰减分析", "因子正交化", "多因子组合构建", "输出研究报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 个股行情（收益率） | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务报表 | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值指标 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 资金流向 | `a_stock_equity(sub_domain="money_flow", stock_code="{code}")` |
| 融资融券 | `a_stock_equity(sub_domain="margin", stock_code="{code}")` |
| 分析师预期 | `a_stock_equity(sub_domain="analyst", stock_code="{code}")` |
| 股票列表 | `a_stock_equity(sub_domain="stock_list")` |
| 行业分类 | `a_stock_industry(sub_domain="industry_classification")` |
| 指数成分 | `a_stock_equity(sub_domain="index_component", stock_code="{index_code}")` |
| 因子研究文献 | `report_search(query="因子研究 {factor_name} IC")` |
| 因子数据补充 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity` 多 sub_domain）
2. **次选**：`open_search` — 知识库检索因子研究
3. **兜底**：`open_search(query="...")` — 互联网搜索因子文献

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
 - a_stock_equity(sub_domain="valuation", stock_code="{code}")
 - a_stock_equity(sub_domain="price", stock_code="{code}")
 - a_stock_equity(sub_domain="money_flow", stock_code="{code}")
```

## 核心概念

### 经典因子分类

| 大类 | 因子 | 数据来源 |
|------|------|---------|
| 价值 | PE/PB/PS/PCF/EV_EBITDA | valuation |
| 成长 | 营收增速/利润增速/ROE变化 | financial_indicator |
| 质量 | ROE/毛利率/资产负债率/FCF | financial_statement |
| 动量 | 过去N日收益率/相对强弱 | price |
| 波动 | 历史波动率/特质波动率 | price |
| 流动性 | 换手率/Amihud非流动性 | price |
| 资金 | 主力净流入/融资余额变化 | money_flow/margin |
| 分析师 | 预期修正/评级变化 | analyst |

### IC分析框架
```
IC (Information Coefficient) = rank_corr(因子值, 下期收益率)

评估标准:
 |IC均值| > 0.03: 有效因子
 IC_IR (IC均值/IC标准差) > 0.5: 稳定因子
 IC > 0 的比例 > 55%: 方向一致性好
```

### 分层回测
```
1. 每期按因子值排序，分为5组（Q1~Q5）
2. 计算每组等权/市值加权收益率
3. 多空组合 = Q1 - Q5（或 Q5 - Q1）
4. 评估:
 - 多空年化收益 > 10%: 好
 - 单调性: Q1 > Q2 > ... > Q5
 - 最大回撤 < 15%
```

### 因子衰减分析
```
计算 IC(t, t+1), IC(t, t+2), ..., IC(t, t+20)
衰减半衰期 = IC降至初始值50%所需期数
半衰期 > 10天: 低频因子，月度调仓
半衰期 3~10天: 中频因子，周度调仓
半衰期 < 3天: 高频因子，日度调仓
```

### 因子正交化
```
目的: 去除因子间的共线性
方法:
 1. 对行业和市值做截面回归，取残差
 2. Schmidt正交化
 3. 对称正交化（推荐）
```

### 因子合成
```
方法:
 1. 等权合成: composite = mean(z_score(factor_i))
 2. IC加权: composite = sum(IC_i × z_score(factor_i))
 3. IC_IR加权: composite = sum(IC_IR_i × z_score(factor_i))
 4. 最大化IC_IR: 优化权重使组合IC_IR最大
```

### 多因子截面选股（新增）

在同一时间截面上，计算多只股票的多个因子值，标准化后合成综合评分，选取排名靠前的股票构建组合。

**选股流程：**
1. **因子计算**：为每只股票计算N个因子（动量、价值、质量等）
2. **截面标准化**：每个因子在截面上做Z-score标准化
3. **综合评分**：等权（或IC加权）加总得到综合分
4. **排名选股**：做多TopN，每只权重=1/N

**常用因子列表：**

| 因子名 | 计算方法 | 方向 |
|--------|---------|------|
| momentum | 过去N日收益率 | 正向（越高越好） |
| reversal | 过去5日收益率 | 反向（越低越好） |
| volatility | 过去N日收益率标准差 | 反向（越低越好） |
| volume_ratio | 当日成交量/N日均量 | 正向 |
| pe_factor | 1/PE | 正向（越大越便宜） |
| pb_factor | 1/PB | 正向 |
| roe_factor | ROE | 正向（越大越好） |

**参数推荐：**

| 参数 | 默认值 | 说明 |
|------|--------|------|
| momentum_window | 20 | 动量回看窗口 |
| vol_window | 20 | 波动率回看窗口 |
| top_n | 3 | 选股数量 |
| rebalance_freq | 20 | 调仓频率(交易日) |

**注意事项：**
- 截面标准化至少需要3只股票，否则Z-score无意义
- 调仓日之间保持上期信号不变
- 因子方向不同：动量正向排序，波动率反向排序，需统一方向后再标准化
- 组合权重需归一化：TopN每只1/N，其余为0

## 输出格式

```
## 因子研究报告 — [因子名称]

### 因子定义
- 公式: [因子计算公式]
- 数据频率: [日/周/月]
- 调仓频率: [日/周/月]

### IC分析
- IC均值: [X.XXX]
- IC标准差: [X.XXX]
- IC_IR: [X.XX]
- IC > 0 比例: [X%]

### 分层回测
- 多空年化收益: [X%]
- 多空夏普比率: [X.XX]
- 多空最大回撤: [X%]
- 单调性: [好/一般/差]

### 因子衰减
- 半衰期: [X天]
- 建议调仓频率: [日/周/月]

### 多因子组合（如适用）
- 合成方法: [等权/IC加权/IC_IR加权]
- TopN选股: [N只]
- 组合年化收益: [X%]
- 组合夏普: [X.XX]
- 最大回撤: [X%]

### 结论
- 因子有效性: [强/中/弱/无效]
- 建议: [纳入模型/进一步研究/放弃]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 行情/财务报表/财务指标/估值/资金流/融资融券/分析师/股票列表/指数成分
- `a_stock_industry` — 行业分类
- `report_search` — 因子研究文献
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy, scipy (用于因子计算与统计检验)

## 注意事项

- 因子研究需要大量截面数据（全市场股票），通过 stock_list + 批量查询获取
- IC分析至少需要36个月的历史数据
- 需控制行业和市值的影响（中性化处理）
- 过拟合风险：样本内IC高不代表样本外有效
- A股特有因子：涨停/跌停/ST标记需特殊处理
- 因子拥挤度：热门因子可能已被充分定价
