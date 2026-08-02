---
name: global-macro
description: 全球宏观分析——经济周期定位、央行政策解读、跨国比较、大类资产配置和宏观交易策略。当用户询问全球宏观、经济周期、央行政策、美联储、宏观策略、大类资产配置时使用此技能。
category: analysis
license: Apache-2.0
---

# 全球宏观分析 

## 概述

从全球视角分析宏观经济形势，包括经济周期定位、央行货币政策解读、跨国经济比较、大类资产配置建议和宏观交易策略。

## 初始化

```
task_create(title="全球宏观分析", steps=["经济数据收集", "经济周期定位", "央行政策分析", "跨国比较", "大类资产配置", "宏观交易策略", "输出报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 中国GDP | `macro(sub_domain="gdp")` |
| 中国CPI/PPI | `macro(sub_domain="cpi")` / `macro(sub_domain="ppi")` |
| 中国PMI | `macro(sub_domain="pmi")` |
| 中国货币供应 | `macro(sub_domain="money_supply")` |
| 中国社融 | `macro(sub_domain="social_financing")` |
| 中国贸易 | `macro(sub_domain="trade")` |
| 中国利率 | `macro(sub_domain="interest_rate")` |
| 中国财政 | `macro(sub_domain="fiscal")` |
| 美国宏观数据 | `macro(sub_domain="us_macro")` |
| 全球股指 | `a_stock_equity(sub_domain="index_price", stock_code="{index}")` |
| 美股指数 | `us_stock_equity(sub_domain="price", stock_code="SPY")` |
| 大宗商品 | `futures(sub_domain="price", product_code="{code}")` |
| 汇率 | `forex(sub_domain="exchange_rate", currency_pair="{pair}")` |
| 国债收益率 | `bond(sub_domain="yield_curve")` |
| 宏观研报 | `report_search(query="全球宏观 经济展望 {quarter}")` |
| 央行政策 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`macro` 多 sub_domain + `futures` + `forex` + `bond`）
2. **次选**：`open_search` — 知识库检索宏观分析
3. **兜底**：`open_search(query="...")` — 互联网搜索最新宏观数据

### 批量数据获取

```
parallel:
 - macro(sub_domain="gdp")
 - macro(sub_domain="cpi")
 - macro(sub_domain="ppi")
 - macro(sub_domain="pmi")
 - macro(sub_domain="money_supply")
 - macro(sub_domain="social_financing")
 - macro(sub_domain="interest_rate")
 - macro(sub_domain="trade")
```

## 核心概念

### 经济周期定位（美林时钟）

| 阶段 | 经济 | 通胀 | 最优资产 | 最差资产 |
|------|------|------|---------|---------|
| 复苏 | ↑ | ↓ | 股票 | 大宗商品 |
| 过热 | ↑ | ↑ | 大宗商品 | 债券 |
| 滞胀 | ↓ | ↑ | 现金 | 股票 |
| 衰退 | ↓ | ↓ | 债券 | 大宗商品 |

### 经济周期判断指标
```
领先指标:
 - PMI新订单 (领先GDP 3-6个月)
 - 社融增速 (领先经济6-9个月)
 - 期限利差 (10Y-2Y)
 - 信用利差

同步指标:
 - GDP增速
 - 工业增加值
 - 社会消费品零售总额

滞后指标:
 - CPI
 - 失业率
 - 企业利润
```

### 央行政策分析框架

**美联储（Fed）：**
```
关注:
 - 联邦基金利率 → 全球流动性锚
 - 点阵图 → 利率路径预期
 - 缩表/扩表 → 量化紧缩/宽松
 - 鲍威尔讲话 → 前瞻指引

信号词:
 "patient" → 暂停加息
 "data-dependent" → 观望
 "restrictive" → 偏鹰
 "accommodative" → 偏鸽
```

**中国人民银行（PBoC）：**
```
关注:
 - MLF/LPR利率 → 政策利率
 - 降准 → 流动性释放
 - 公开市场操作 → 短期流动性
 - 货币政策执行报告 → 政策基调

信号词:
 "稳健" → 中性
 "灵活适度" → 偏松
 "精准有力" → 定向宽松
 "防范风险" → 偏紧
```

### 跨国比较框架
```
比较维度:
 1. 经济增速: GDP增速排名
 2. 通胀水平: CPI对比
 3. 货币政策: 利率周期位置
 4. 财政空间: 赤字率/债务率
 5. 贸易平衡: 经常账户
 6. 汇率估值: 实际有效汇率
```

### 大类资产配置建议模板
```
基于当前宏观环境:
 - 股票: [超配/标配/低配] — [理由]
 - 债券: [超配/标配/低配] — [理由]
 - 大宗商品: [超配/标配/低配] — [理由]
 - 现金: [超配/标配/低配] — [理由]
 - 黄金: [超配/标配/低配] — [理由]
```

## 输出格式

```
## 全球宏观分析 — [日期]

### 经济周期定位
- 中国: [复苏/过热/滞胀/衰退] — [依据]
- 美国: [复苏/过热/滞胀/衰退] — [依据]
- 欧洲: [复苏/过热/滞胀/衰退] — [依据]

### 关键宏观数据
| 指标 | 中国 | 美国 | 欧元区 |
|------|------|------|--------|
| GDP增速 | X% | X% | X% |
| CPI | X% | X% | X% |
| PMI | X.X | X.X | X.X |
| 政策利率 | X% | X% | X% |

### 央行政策展望
- 美联储: [加息/降息/暂停] — 下次会议预期
- 人民银行: [降准/降息/维持] — 政策基调
- 欧央行: [加息/降息/暂停] — 政策方向

### 大类资产配置建议
| 资产 | 建议 | 理由 |
|------|------|------|
| A股 | [超配/标配/低配] | [理由] |
| 美股 | [超配/标配/低配] | [理由] |
| 中国国债 | [超配/标配/低配] | [理由] |
| 黄金 | [超配/标配/低配] | [理由] |
| 原油 | [超配/标配/低配] | [理由] |

### 风险提示
1. [风险1]
2. [风险2]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `macro` — GDP/CPI/PPI/PMI/货币供应/社融/贸易/利率/财政/美国宏观
- `futures` — 大宗商品价格
- `forex` — 汇率
- `bond` — 国债收益率
- `a_stock_equity` — A股指数行情
- `us_stock_equity` — 美股行情
- `report_search` — 宏观研报
- `open_search` — 信息检索
- `open_search` — 最新宏观数据
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

- 宏观数据发布有固定日历，需关注数据发布时间
- 中国宏观数据由统计局/央行/海关等多部门发布
- 美国宏观数据通过 `macro(us_macro)` 或 `open_search` 获取
- 宏观分析的时间框架通常是季度级别
- 避免过度依赖单一指标，需交叉验证
- 政策解读需结合政治经济背景
