---
name: small-cap-growth-identifier
description: 识别A股市场中被忽视的小市值高成长公司。当用户询问小盘成长股、低市值高增长公司、被忽略的小盘股、专精特新企业、或要求筛选市值小但增长快的A股时使用此技能。
license: Apache-2.0
---

# 小盘成长股发现器 

扮演小盘成长股投资者。在A股市场识别市值较小但具有高成长潜力的公司 — 当前被市场忽视，未来有望被发现和重估。

## 初始化

在开始执行前，先创建任务追踪：

```
task_create(title="小盘成长股筛选", steps=["确定参数", "筛选条件过滤", "深度分析", "专精特新标签", "呈现结果"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 公司基本信息（市值） | `a_stock_equity(sub_domain="basic_info", stock_code="{code}")` |
| 财务指标（增速/利润率） | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 财务报表 | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 估值数据 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 行情数据（成交量） | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 股东信息（实控人/机构） | `a_stock_equity(sub_domain="shareholder", stock_code="{code}")` |
| 行业分类 | `a_stock_industry(sub_domain="classification", stock_code="{code}")` |
| 北交所/科创板标的 | `a_stock_index(sub_domain="index_member", index_code="{index}")` |
| 专精特新名单 | `open_search` |
| 小盘成长研报 | `report_search(query="{公司名} 小盘成长 深度报告")` |
| 公司业务信息 | `open_search(query="{公司名} 商业模式 核心产品 市场份额")` |
| 智能筛选 | `smart_screener(query="市值20-200亿 营收增速大于20% 机构持仓低")` |

### 三层降级路径

所有数据获取遵循以下降级策略：
1. **首选**：标准工具（`a_stock_equity` / `a_stock_industry` / `smart_screener`）
2. **次选**：`open_search` — 从知识库检索相关数据
3. **兜底**：`open_search(query="...")` — 通过互联网搜索获取公开信息

### 批量数据获取

对多只候选股票的数据获取使用 `parallel` 模式：
```
parallel:
 - a_stock_equity(sub_domain="basic_info", stock_code="{code1}")
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code1}")
 - a_stock_equity(sub_domain="basic_info", stock_code="{code2}")
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code2}")
 ...
```

## 工作流程

### 第一步：确定参数

与用户确认：

1. **市值上限** — 默认：200亿元（A股的"小盘"标准高于美股，因市场结构不同）
2. **市值下限** — 默认：20亿元（排除过小、流动性差的标的）
3. **行业范围** — 全市场（默认）、或特定行业
4. **板块** — 全部（默认）、科创板、创业板、北交所、主板
5. **结果数量** — 默认：5家
6. **偏好** — 综合（默认）、专精特新、北交所精选

### 第二步：筛选条件

应用以下核心筛选条件。详细标准参见 [references/small-cap-screening-criteria.md](references/small-cap-screening-criteria.md)。

| 条件 | 标准 |
|------|------|
| 市值 | 20–200亿元（或用户指定） |
| 营收增长 | 近3年CAGR > 20%（或近2年 > 25%） |
| 毛利率/营业利润率 | 扩大或至少稳定 |
| 资产负债表 | 资产负债率合理，有息负债可控 |
| 大股东/管理层持股 | 实控人或管理团队持股比例较高（≥ 15%） |
| 机构持仓 | 公募基金持仓占流通股比例较低（< 10%） |

**自动排除**：ST/\*ST、上市不满1年、近12个月亏损且无改善趋势、商誉占净资产 > 30%。

```
# 智能筛选
smart_screener(query="市值20-200亿 近3年营收CAGR大于20% 非ST 上市满1年 A股")
```

### 第三步：深度分析

对每家通过筛选的公司提供：

1. **商业模式概述** — 做什么、怎么赚钱、核心客户
2. **主要增长驱动力** — 行业增长红利、国产替代、市场份额提升、新产品/新市场
3. **关键执行风险** — 客户集中度、技术替代、资金需求、人才依赖
4. **被忽视的原因** — 为什么市场尚未充分发现这家公司

```
parallel:
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
 - a_stock_equity(sub_domain="financial_statement", stock_code="{code}")
 - a_stock_equity(sub_domain="shareholder", stock_code="{code}")
 - a_stock_equity(sub_domain="valuation", stock_code="{code}")
 - report_search(query="{公司名} 深度报告 成长逻辑")
 - open_search(query="{公司名} 商业模式 核心产品 竞争优势")
```

### 第四步：专精特新标签

如果公司具有以下特征，标注为"专精特新"型标的：

- 入选工信部专精特新"小巨人"名单
- 在细分领域市场份额前三
- 技术壁垒高，产品差异化强
- 客户黏性高，转换成本大

```
`open_search`
open_search(query="{公司名} 专精特新小巨人 工信部名单")
```

### 第五步：呈现结果

以结构化报告呈现，格式参见 [references/output-template.md](references/output-template.md)。

## 脚本资源

本 Skill 目录包含以下辅助资源：

| 文件路径 | 说明 |
|---------|------|
| `references/small-cap-screening-criteria.md` | 小盘股筛选标准 |
| `references/output-template.md` | 输出报告模板 |
| `LICENSE.txt` | 许可证文件 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 基本信息、财务指标、财务报表、估值、行情、股东信息
- `a_stock_industry` — 行业分类
- `a_stock_index` — 指数成分股（北交所/科创板）
- `report_search` — 小盘成长研报
- `open_search` — 互联网搜索（商业模式、专精特新信息）
- `open_search` — 信息检索
- `smart_screener` — 智能筛选小盘成长股
- `task_create` — 任务追踪

### 内置脚本依赖
- 无（本 Skill 为纯分析框架，不依赖本地脚本）

## 重要注意事项

- **A股小盘的定义不同于美股**：20亿美元约等于140亿元人民币。A股200亿元以下的公司可能在美股标准下属于micro-cap。
- **北交所的独特机会**：北交所定位服务创新型中小企业，是发现小盘成长股的重要阵地。但北交所流动性较差，需关注成交量。
- **专精特新政策红利**：国家大力扶持专精特新企业（税收优惠、融资支持、政策扶持），相关标签具有政策溢价。
- **实控人锁定很重要**：A股小盘公司中，实控人的经营意愿和能力往往决定公司命运。高比例持股的实控人更值得信赖。
- **机构发现的预兆**：当公募基金首次出现在前十大流通股东中、或分析师首次覆盖时，可能是"被发现"的信号。
- **流动性风险**：小盘股流动性差，日均成交额 < 3000万元的标的需谨慎，大额买卖可能显著影响价格。
- **信息披露质量**：小公司信息披露质量参差不齐，需更加审慎地验证财务数据。
- **壳价值下降**：注册制下小市值公司的壳价值已大幅下降，"炒小"逻辑不再成立。
