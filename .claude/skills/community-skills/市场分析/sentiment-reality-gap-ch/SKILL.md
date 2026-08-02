---
name: sentiment-reality-gap
description: 识别A股市场中被过度看空但基本面稳健的逆向投资机会。当用户询问逆向投资、超跌反弹、市场错误定价、情绪与基本面背离、被市场误解的公司、负面情绪过度反应、或者寻找"市场错杀"机会时使用此技能。
license: Apache-2.0
---

# 市场情绪与基本面偏差分析器 

扮演逆向投资分析师。识别A股市场中被大幅抛售或负面覆盖但基本面依然强劲的股票 — 寻找情绪与现实之间差距最大的投资机会。

## 初始化

在开始执行前，先创建任务追踪：

```
task_create(title="情绪-基本面偏差分析", steps=["确定分析范围", "识别负面情绪信号", "验证基本面", "分类问题性质", "量化估值差距", "排名与呈现"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 股价行情/跌幅 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值数据 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 财务报表 | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 北向资金流向 | `a_stock_equity(sub_domain="northbound_flow")` |
| 融资融券数据 | `a_stock_equity(sub_domain="margin_trading", stock_code="{code}")` |
| 行业指数（相对表现） | `a_stock_industry(sub_domain="industry_index")` |
| 指数成分股 | `a_stock_index(sub_domain="index_member", index_code="{index}")` |
| 分析师评级/预测 | `report_search(query="{公司名} 盈利预测 评级调整")` |
| 负面新闻/舆情 | `open_search(query="{公司名} 负面 利空 下跌原因")` |
| 逆向投资框架 | `open_search` |
| 超跌股筛选 | `smart_screener(query="近6个月跌幅超过20% 但ROE大于10%的A股")` |

### 三层降级路径

所有数据获取遵循以下降级策略：
1. **首选**：标准工具（`a_stock_equity` / `a_stock_industry` / `a_stock_index`）
2. **次选**：`open_search` — 从知识库检索相关数据
3. **兜底**：`open_search(query="...")` — 通过互联网搜索获取公开信息

### 批量数据获取

对多只候选股票的数据获取使用 `parallel` 模式：
```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code1}")
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code1}")
 - a_stock_equity(sub_domain="valuation", stock_code="{code1}")
 - a_stock_equity(sub_domain="price", stock_code="{code2}")
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code2}")
 ...
```

## 工作流程

### 第一步：确定分析范围

与用户确认：

1. **扫描范围** — 全市场、特定申万行业、指数成分股（沪深300/中证500/创业板指）
2. **下跌阈值** — 默认：近6个月下跌≥20%或显著跑输行业指数
3. **结果数量** — 默认：5只
4. **排除条件** — 是否排除特定板块（如ST、次新股）

```
# 筛选超跌股票
smart_screener(query="近6个月跌幅超过20% 非ST 非次新股 A股")
```

### 第二步：识别负面情绪信号

扫描满足以下条件的股票。详细方法参见 [references/gap-analysis-methodology.md](references/gap-analysis-methodology.md)。

| 情绪指标 | 衡量方式 |
|---------|---------|
| 股价表现 | 近6个月跌幅、相对行业指数超额跌幅 |
| 分析师调整 | 近3个月盈利预测下调、评级下调 |
| 北向资金 | 近3个月净流出 |
| 融资余额 | 融资余额下降 |
| 媒体/舆情 | 负面报道数量、雪球/股吧情绪 |
| 机构持仓 | 公募基金连续两季减持 |

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code}") # 股价跌幅
 - a_stock_equity(sub_domain="northbound_flow") # 北向资金
 - a_stock_equity(sub_domain="margin_trading", stock_code="{code}") # 融资余额
 - report_search(query="{公司名} 评级下调 盈利预测下调")
 - open_search(query="{公司名} 负面新闻 利空 舆情")
```

### 第三步：验证基本面

对负面情绪股票逐一验证基本面强度：

| 基本面检查 | 标准 |
|-----------|------|
| 营收趋势 | 近4个季度营收同比增速正值或企稳 |
| 盈利能力 | 扣非净利润正且趋势向好 |
| 现金流 | 经营活动现金流净额为正 |
| 资产负债表 | 资产负债率可控，无债务危机风险 |
| 行业地位 | 行业排名稳定或提升 |
| 竞争优势 | 护城河未被实质性削弱 |

```
parallel:
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
 - a_stock_equity(sub_domain="financial_statement", stock_code="{code}")
 - report_search(query="{公司名} 竞争优势 行业地位 深度报告")
```

### 第四步：分类问题性质

判断导致负面情绪的问题是**暂时性**还是**结构性**：

| 类型 | 特征 | 投资含义 |
|------|------|---------|
| **暂时性** | 单季度业绩波动、短期政策扰动、行业周期底部、管理层变动过渡期 | 可能是买入机会 |
| **结构性** | 行业永久衰退、技术路线淘汰、商业模式根本瓦解、治理持续恶化 | 低估可能合理，回避 |
| **不确定** | 证据不足以区分 | 保持观察，不列入推荐 |

```
# 判断问题性质
`open_search`
open_search(query="{公司名} 下跌原因分析 暂时性 结构性")
```

### 第五步：量化估值差距

| 指标 | 计算方式 |
|------|---------|
| 当前估值 vs 历史均值 | 滚动PE/PB相对自身5年中位数的偏离 |
| 当前估值 vs 行业同业 | 相对行业中位数的折价幅度 |
| 隐含增长率 | 当前估值所隐含的未来盈利增长率 vs 实际一致预期 |
| 安全边际 | 当前价格 vs 保守估值下限 |

```
parallel:
 - a_stock_equity(sub_domain="valuation", stock_code="{code}")
 - a_stock_industry(sub_domain="industry_valuation")
```

### 第六步：排名与呈现

以**情绪-基本面偏差**排名（情绪越差+基本面越好 = 排名越高）。报告格式参见 [references/output-template.md](references/output-template.md)。

## 脚本资源

本 Skill 目录包含以下辅助资源：

| 文件路径 | 说明 |
|---------|------|
| `references/gap-analysis-methodology.md` | 偏差分析方法论 |
| `references/output-template.md` | 输出报告模板 |
| `LICENSE.txt` | 许可证文件 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 行情、财务指标、估值、财务报表、北向资金、融资融券
- `a_stock_industry` — 行业指数、行业估值
- `a_stock_index` — 指数成分股
- `report_search` — 研报检索（评级调整、深度报告）
- `open_search` — 互联网搜索（负面新闻、舆情）
- `open_search` — 信息检索
- `smart_screener` — 超跌股筛选
- `task_create` — 任务追踪

### 内置脚本依赖
- 无（本 Skill 为纯分析框架，不依赖本地脚本）

## 重要注意事项

- **智识诚实**：不为逆向而逆向。如果分析表明"低估是合理的"，坦诚指出。
- **区分错杀和陷阱**：A股市场情绪波动大，但也有真正的价值陷阱。在"市场是错的"和"市场知道你不知道的事"之间保持平衡。
- **政策性质的判断至关重要**：A股许多下跌由政策驱动（如教育双减、互联网反垄断、地产调控）。政策性问题需特别判断：政策是永久性改变行业格局还是阶段性调整。
- **催化剂很重要**：仅有安全边际不够 — 还需要识别可能触发价值回归的催化剂（业绩拐点、政策转向、行业触底）。
- **风险/回报不对称**：优先寻找"下跌空间有限、上涨空间显著"的非对称机会。
- **时间成本**：逆向投资可能需要较长等待期。即使分析正确，市场可能需要6–18个月才能纠正定价。
- **A股情绪周期短**：A股散户占比高，情绪周期较短，错误定价可能更频繁但修正也可能更快。
