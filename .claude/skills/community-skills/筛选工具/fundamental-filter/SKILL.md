---
name: fundamental-filter
description: 基本面选股筛选器——多维度财务指标筛选、行业对比排名、综合评分和选股策略。当用户询问选股、基本面筛选、财务指标筛选、股票筛选器时使用此技能。
category: strategy
license: Apache-2.0
---

# 基本面选股筛选器 

## 概述

基于多维度财务指标对股票进行系统化筛选，支持自定义筛选条件、行业对比排名和综合评分。适用于价值投资、成长投资和GARP策略的选股需求。

## 初始化

```
task_create(title="基本面选股", steps=["确定筛选条件", "获取全市场数据", "初筛", "精筛与排名", "行业对比", "输出选股结果"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 股票列表 | `a_stock_equity(sub_domain="stock_list")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值指标 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 财务报表 | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 个股行情 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 公司概况 | `a_stock_equity(sub_domain="company_profile", stock_code="{code}")` |
| 行业分类 | `a_stock_industry(sub_domain="industry_classification")` |
| 指数成分 | `a_stock_equity(sub_domain="index_component", stock_code="{index_code}")` |
| 港股筛选 | `hk_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 美股筛选 | `us_stock_equity(sub_domain="financial_indicator", stock_code="{ticker}")` |
| 选股策略研报 | `report_search(query="选股策略 {strategy_type}")` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity` 多 sub_domain）
2. **次选**：`open_search` — 知识库检索选股策略
3. **兜底**：`open_search(query="...")` — 互联网搜索选股条件

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="stock_list")
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
 - a_stock_equity(sub_domain="valuation", stock_code="{code}")
 - a_stock_industry(sub_domain="industry_classification")
```

## 核心概念

### 预设筛选策略

**1. 价值投资策略（格雷厄姆式）**
```
条件:
 - PE < 15
 - PB < 1.5
 - PE × PB < 22.5
 - 资产负债率 < 50%
 - 流动比率 > 2.0
 - 连续5年盈利
 - 股息率 > 2%
```

**2. 成长投资策略**
```
条件:
 - 营收增速 > 20% (连续3年)
 - 净利润增速 > 25%
 - ROE > 15%
 - 毛利率 > 30%
 - 经营现金流 > 0
 - PEG < 1.5
```

**3. GARP策略（合理价格成长）**
```
条件:
 - 净利润增速 > 15%
 - PEG: 0.5 ~ 1.5
 - ROE > 12%
 - 资产负债率 < 60%
 - 经营现金流/净利润 > 0.7
```

**4. 高股息策略**
```
条件:
 - 股息率 > 3%
 - 连续3年分红
 - 分红率 30%~70%
 - ROE > 10%
 - 资产负债率 < 60%
```

**5. 困境反转策略**
```
条件:
 - 近4季度至少1季度亏损
 - 最新季度扭亏或大幅减亏
 - 营收增速转正
 - 经营现金流改善
 - PB < 行业中位数
```

### 综合评分模型
```
总分 = Σ(维度权重 × 维度得分)

维度:
 - 盈利能力 (25%): ROE、净利率、毛利率
 - 成长性 (25%): 营收增速、利润增速
 - 估值 (20%): PE、PB、PEG
 - 质量 (15%): 现金流、应收账款、存货
 - 安全性 (15%): 资产负债率、流动比率

每个指标在行业内排名，转换为0-100分
```

### 排除条件（硬性）
```
排除:
 - ST/*ST 股票
 - 上市不满1年
 - 停牌超过20个交易日
 - 审计意见非标
 - 最近1年被证监会处罚
```

## 输出格式

```
## 基本面选股结果 — [策略名称]

### 筛选条件
| 指标 | 条件 | 说明 |
|------|------|------|
| ROE | > 15% | 盈利能力 |
| 营收增速 | > 20% | 成长性 |
| ... | ... | ... |

### 筛选结果 (共X只)
| 排名 | 代码 | 名称 | 行业 | ROE | 营收增速 | PE | 综合评分 |
|------|------|------|------|-----|---------|-----|---------|
| 1 | XXXXXX | XXX | XX | X% | X% | X.X | XX分 |
| 2 | ... | ... | ... | ... | ... | ... | ... |

### 行业分布
- [行业1]: X只
- [行业2]: X只

### 风险提示
- [相关风险]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 股票列表/财务指标/估值/财务报表/行情/公司概况/指数成分
- `a_stock_industry` — 行业分类
- `hk_stock_equity` — 港股筛选
- `us_stock_equity` — 美股筛选
- `report_search` — 选股策略研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

- 全市场筛选需要大量数据调用，建议先缩小范围（如指定行业或指数成分）
- 财务数据有滞后性，筛选结果基于最新披露的财报
- 不同行业的财务指标标准不同（如银行PE天然低于科技股）
- 筛选结果仅供参考，不构成投资建议
- 建议结合技术面和资金面做最终决策
