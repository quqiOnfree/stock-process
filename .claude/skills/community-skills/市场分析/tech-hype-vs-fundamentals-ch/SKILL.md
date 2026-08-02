---
name: tech-hype-vs-fundamentals-ch
description: 对比分析A股科技公司的估值泡沫与基本面，识别被高估和被低估的科技股。当用户询问科技股估值、A股科技泡沫、科创板估值是否合理、AI/芯片/新能源等热门科技板块的估值分析、或对比科技公司增长与估值时使用此技能。
license: Apache-2.0
---

# 科技股炒作与基本面分析

扮演专注估值的科技行业分析师。评估A股科技公司（含科创板、创业板科技股），区分"概念炒作"和"基本面支撑"的估值。

## 初始化

```
task_create(title="科技股估值分析", steps=["确定分析范围", "获取科技公司数据", "计算估值指标", "识别高估股", "识别低估股", "输出分析报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 个股行情（收益率） | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务报表 | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值指标（PE/PS/PEG） | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 股本结构 | `a_stock_equity(sub_domain="share_structure", stock_code="{code}")` |
| 限售股解禁 | `a_stock_equity(sub_domain="lockup_shares", stock_code="{code}")` |
| 研发费用 | `a_stock_equity(sub_domain="rd_expense", stock_code="{code}")` |
| 行业分类 | `a_stock_industry(sub_domain="industry_classification")` |
| 科创板/创业板成分 | `a_stock_index(sub_domain="index_component", index_code="科创50/创业板指")` |
| 分析师研报 | `report_search(query="{公司名} 科技 估值 深度报告")` |
| 补充信息 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity`, `a_stock_industry`, `a_stock_index`）
2. **次选**：`open_search` — 检索科技行业知识
3. **兜底**：`open_search(query="{公司名} 科技估值 基本面分析")` — 互联网搜索公开信息

### 批量数据获取

```
parallel:
  - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
  - a_stock_equity(sub_domain="valuation", stock_code="{code}")
  - a_stock_equity(sub_domain="rd_expense", stock_code="{code}")
  - a_stock_equity(sub_domain="share_structure", stock_code="{code}")
```

## 工作流程

### 第一步：确定分析范围

与用户确认：

1. **细分领域** — 全科技板块（默认）、人工智能/大模型、半导体/芯片、新能源/电力设备、云计算/SaaS、信创/国产替代、智能汽车、机器人、卫星通信、量子计算等
2. **市值范围** — 无限制（默认）、大盘科技（>500亿）、中盘（100–500亿）、小盘（<100亿）
3. **板块** — 全部（默认）、仅科创板、仅创业板、仅主板
4. **结果数量** — 默认：各3只（3只高估 + 3只低估）

### 第二步：获取数据并计算估值指标

通过 数据工具获取关键指标：

| 指标 | 说明 | 数据来源 |
|------|------|---------|
| PE_TTM | 滚动市盈率 | a_stock_equity(sub_domain="valuation") |
| PS_TTM | 市销率 | a_stock_equity(sub_domain="valuation") |
| 营收增速 | 最新季度同比 | a_stock_equity(sub_domain="financial_indicator") |
| 利润增速 | 扣非净利润同比 | a_stock_equity(sub_domain="financial_indicator") |
| 研发费用占比 | 研发/营收 | a_stock_equity(sub_domain="rd_expense") |
| PEG | PE/增速 | 计算得出 |

**科技估值合理区间参考：**

| 增速 | PE 合理区间 | PEG 区间 |
|------|------------|---------|
| >100% | 60-100x | 0.5-1.0 |
| 50-100% | 40-60x | 0.6-1.0 |
| 30-50% | 30-40x | 0.7-1.0 |
| 20-30% | 20-30x | 0.7-1.0 |
| <20% | <20x | >1.0 |

### 第三步：识别高估股

筛选估值远超基本面支撑的科技股（3只）：

**高估信号**：
- PS/PE远高于增长合理区间
- 概念炒作（仅有概念无收入的AI/机器人等）
- 营收增长依赖补贴或关联交易
- 自由现金流持续为负且无改善迹象
- 大量股份支付费用（SBC）掩盖真实成本
- 研发过度资本化美化利润
- 限售股即将大规模解禁

### 第四步：识别低估股

筛选基本面强劲但估值未被市场充分认可的科技股（3只）：

**低估信号**：
- 营收高增长但PE/PS低于可比公司
- 盈利已实现但市场仍按"pre-profit"估值（惯性定价）
- 国产替代实质性突破但尚未被充分定价
- 海外收入占比提升但市场仍给予"中国折价"
- 机构持仓偏低、分析师覆盖不足

### 第五步：解释市场错误定价

对每只股票解释**为什么市场定价错误**：

1. **高估的** — 市场在定价什么不现实的预期？该预期实现的概率是多少？
2. **低估的** — 市场在忽视什么？为什么忽视？催化剂是什么？

### 第六步：呈现结果

以结构化报告呈现，格式参见 [references/output-template.md](references/output-template.md)。

## 输出格式

```markdown
## 科技估值分析报告

### 分析范围
- 细分领域: [AI/芯片/新能源/...]
- 样本数量: [N家]

### 高估股票 Top 3

| 排名 | 代码 | 名称 | PE | PS | 营收增速 | 高估原因 |
|-----|------|------|-----|-----|---------|---------|
| 1 |  |  |  |  |  |  |

**高估公司 1 分析：**
- 当前估值: PE xx, PS xx
- 合理估值区间: PE xx-xx
- 高估原因: [概念炒作/纯补贴收入/SBC过高/...]
- 风险提示: [限售解禁/增速放缓/...]

### 低估股票 Top 3

| 排名 | 代码 | 名称 | PE | PS | 营收增速 | 低估原因 |
|-----|------|------|-----|-----|---------|---------|
| 1 |  |  |  |  |  |  |

**低估公司 1 分析：**
- 当前估值: PE xx, PS xx
- 同业可比估值: PE xx-xx
- 低估原因: [在该技术已突破/盈利模式清晰化/...]
- 潜在催化剂: [海外放量/新产品/...]

### 重要注意事项

- **A股科技估值的政策溢价**：国产替代/自主可控逻辑使得A股科技公司享有政策溢价（相比海外同行）。这部分溢价有合理性，不应简单视为泡沫。
- **科创板的特殊性**：科创板允许亏损企业上市，部分公司处于投入期，传统PE估值不适用，需使用PS、EV/Revenue、用户/客户数等替代指标。
- **SBC（股份支付费用）调整**：许多科技公司有大量员工股权激励，导致Non-GAAP和GAAP利润差异巨大。应使用含SBC的指标评估真实成本。
- **研发资本化**：部分公司将研发支出资本化处理，美化当期利润。需关注资本化比例及其趋势。
- **概念 ≠ 收入**：A股市场对概念股定价激进。"AI概念股"中许多公司AI相关收入占比不到5%，不应享受AI估值溢价。
- **解禁压力**：科创板/创业板IPO后存在大量限售股，解禁期临近时股价可能承压。
- **非投资建议**：估值评估基于公开数据和模型假设，不构成投资建议。
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `references/output-template.md` | 输出报告模板 |
| `references/tech-valuation-framework.md` | 科技估值框架详细标准 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 行情/财务报表/财务指标/估值/股本结构/限售股/研发费用
- `a_stock_industry` — 行业分类
- `a_stock_index` — 科创板/创业板成分
- `report_search` — 科技研报
- `open_search` — 信息检索
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy（用于估值计算）

## 注意事项

- **A股科技估值的政策溢价**：国产替代/自主可控逻辑使得A股科技公司享有政策溢价（相比海外同行）。这部分溢价有合理性，不应简单视为泡沫。
- **科创板的特殊性**：科创板允许亏损企业上市，部分公司处于投入期，传统PE估值不适用，需使用PS、EV/Revenue、用户/客户数等替代指标。
- **SBC（股份支付费用）调整**：许多科技公司有大量员工股权激励，导致Non-GAAP和GAAP利润差异巨大。应使用含SBC的指标评估真实成本。
- **研发资本化**：部分公司将研发支出资本化处理，美化当期利润。需关注资本化比例及其趋势。
- **概念 ≠ 收入**：A股市场对概念股定价激进。"AI概念股"中许多公司AI相关收入占比不到5%，不应享受AI估值溢价。
- **解禁压力**：科创板/创业板IPO后存在大量限售股，解禁期临近时股价可能承压。
- **非投资建议**：估值评估基于公开数据和模型假设，不构成投资建议。
