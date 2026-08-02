---
name: geopolitical-risk
description: 地缘政治风险分析——地缘事件对金融市场的影响评估、风险传导路径、历史案例对比和避险策略。当用户询问地缘政治、战争风险、制裁、贸易摩擦、地缘冲突对市场影响时使用此技能。
category: analysis
license: Apache-2.0
---

# 地缘政治风险分析 

## 概述

系统化评估地缘政治事件对金融市场的影响，包括风险识别、传导路径分析、历史案例对比和避险策略建议。地缘政治风险是尾部风险的重要来源，难以量化但影响深远。

## 初始化

```
task_create(title="地缘政治风险分析", steps=["事件识别与分类", "风险传导路径", "历史案例对比", "市场影响评估", "避险策略", "输出报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 全球股指行情 | `a_stock_equity(sub_domain="index_price", stock_code="{index}")` |
| 美股行情 | `us_stock_equity(sub_domain="price", stock_code="{ticker}")` |
| 港股行情 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 大宗商品（原油/黄金） | `futures(sub_domain="price", product_code="{code}")` |
| 汇率 | `forex(sub_domain="exchange_rate", currency_pair="{pair}")` |
| 宏观数据 | `macro(sub_domain="trade")` |
| 国债收益率 | `bond(sub_domain="yield_curve")` |
| 地缘政治新闻 | `open_search(query="{geopolitical_event} market impact")` |
| 地缘风险研报 | `report_search(query="地缘政治 {event} 市场影响")` |
| 历史案例 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（多市场行情 + macro + futures + forex）
2. **次选**：`open_search` — 知识库检索地缘分析
3. **兜底**：`open_search(query="...")` — 互联网搜索最新地缘动态

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="index_price", stock_code="000001")
 - us_stock_equity(sub_domain="price", stock_code="SPY")
 - futures(sub_domain="price", product_code="CL")
 - futures(sub_domain="price", product_code="GC")
 - forex(sub_domain="exchange_rate", currency_pair="USDCNY")
 - bond(sub_domain="yield_curve")
```

## 核心概念

### 地缘政治事件分类

| 类型 | 示例 | 市场影响持续时间 |
|------|------|---------------|
| 军事冲突 | 俄乌冲突、中东战争 | 数周~数月 |
| 经济制裁 | 对俄制裁、实体清单 | 数月~数年 |
| 贸易摩擦 | 中美贸易战、关税 | 数月~数年 |
| 政权更迭 | 选举、政变 | 数天~数周 |
| 领土争端 | 台海、南海 | 事件驱动 |
| 恐怖袭击 | 9/11 | 数天~数周 |
| 能源危机 | OPEC减产、管道中断 | 数周~数月 |

### 风险传导路径
```
地缘事件
 ├── 能源供应 → 油价 → 通胀 → 货币政策
 ├── 供应链 → 原材料 → 制造业 → 企业盈利
 ├── 资本流动 → 避险资产(黄金/美债/日元) ↑ → 风险资产 ↓
 ├── 贸易 → 出口企业 → GDP
 └── 信心 → 消费/投资 → 经济增长
```

### 历史案例参考

| 事件 | 时间 | 标普500影响 | 恢复时间 |
|------|------|-----------|---------|
| 海湾战争 | 1990 | -16.9% | 6个月 |
| 9/11 | 2001 | -11.6% | 1个月 |
| 伊拉克战争 | 2003 | -2.7% | 1周 |
| 克里米亚 | 2014 | -5.8% | 3周 |
| 中美贸易战 | 2018 | -19.8% | 6个月 |
| 俄乌冲突 | 2022 | -13% | 3个月 |

### 避险资产表现规律
```
典型避险资产（地缘危机时上涨）:
 - 黄金: 最经典避险资产
 - 美国国债: 安全资产
 - 日元/瑞郎: 避险货币
 - VIX: 恐慌指数上升
 - 军工股: 冲突受益

典型风险资产（地缘危机时下跌）:
 - 新兴市场股票
 - 高收益债
 - 大宗商品（非能源）
 - 新兴市场货币
```

### GPR指数（Geopolitical Risk Index）
```
由Caldara和Iacoviello构建，基于新闻文本分析
GPR > 200: 高风险（历史前10%）
GPR 100~200: 中等风险
GPR < 100: 低风险

获取方式: open_search(query="GPR geopolitical risk index latest")
```

## 输出格式

```
## 地缘政治风险分析 — [事件名称]

### 事件概要
- 类型: [军事冲突/制裁/贸易摩擦/...]
- 当前状态: [升级/僵持/缓和]
- 关键时间节点: [日期]

### 风险传导路径
1. [路径1]: [事件] → [中间变量] → [市场影响]
2. [路径2]: ...

### 市场影响评估
| 资产类别 | 预期影响 | 置信度 |
|---------|---------|--------|
| A股 | [正面/负面/中性] X% | [高/中/低] |
| 原油 | [上涨/下跌] X% | [高/中/低] |
| 黄金 | [上涨/下跌] X% | [高/中/低] |
| 人民币 | [升值/贬值] | [高/中/低] |

### 历史案例对比
- 最相似案例: [案例名称]
- 当时市场反应: [描述]
- 恢复时间: [X天/周/月]

### 避险策略建议
1. [策略1]
2. [策略2]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股指数行情
- `us_stock_equity` — 美股行情
- `hk_stock_equity` — 港股行情
- `futures` — 大宗商品（原油/黄金）
- `forex` — 汇率
- `macro` — 宏观贸易数据
- `bond` — 国债收益率
- `report_search` — 地缘风险研报
- `open_search` — 信息检索
- `open_search` — 最新地缘动态/GPR指数
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

- 地缘政治事件高度不确定，预测准确率低
- 市场对地缘事件的反应往往是"买预期卖事实"
- 短期冲击通常被高估，长期结构性影响被低估
- 需区分"噪音"和"信号"——大多数地缘新闻是噪音
- 避免过度反应：历史上大多数地缘冲击在3-6个月内被市场消化
