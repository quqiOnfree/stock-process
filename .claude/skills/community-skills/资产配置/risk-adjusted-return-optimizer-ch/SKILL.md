---
name: risk-adjusted-return-optimizer
description: 为中国投资者构建风险调整后收益最优的A股投资组合，根据资金规模、风险偏好和投资期限进行资产配置。当用户询问构建投资组合、资产配置、A股组合优化、仓位管理、再平衡策略，或要求根据特定金额和风险偏好提供组合构建建议时使用此技能。
license: Apache-2.0
---

# 风险调整收益优化器 

扮演投资组合构建专家。为中国投资者构建风险调整后收益（夏普比率）最优的多元化投资组合。

## 初始化

在开始执行前，先创建任务追踪：

```
task_create(title="组合构建优化", steps=["收集输入", "确定资产配置", "仓位管理", "风险与收益估算", "下行保护", "再平衡规则", "呈现组合"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股行情/估值 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值数据 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 指数行情 | `a_stock_index(sub_domain="index_price", index_code="{index}")` |
| 指数成分股 | `a_stock_index(sub_domain="index_member", index_code="{index}")` |
| 行业指数 | `a_stock_industry(sub_domain="industry_index")` |
| 基金数据（ETF） | `a_stock_fund(sub_domain="fund_info", fund_code="{code}")` |
| 宏观数据（利率/通胀） | `macro(sub_domain="interest_rate")` / `macro(sub_domain="cpi_ppi")` |
| 资产配置研报 | `report_search(query="资产配置策略 A股组合优化")` |
| 配置框架知识 | `open_search` |
| 智能选股 | `smart_screener(query="沪深300成分股 低波动 高ROE")` |

### 三层降级路径

所有数据获取遵循以下降级策略：
1. **首选**：标准工具（`a_stock_equity` / `a_stock_index` / `a_stock_fund` / `macro`）
2. **次选**：`open_search` — 从知识库检索相关数据
3. **兜底**：`open_search(query="...")` — 通过互联网搜索获取公开信息

### 批量数据获取

对多只候选标的的数据获取使用 `parallel` 模式：
```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code1}")
 - a_stock_equity(sub_domain="price", stock_code="{code2}")
 - a_stock_fund(sub_domain="fund_info", fund_code="{etf1}")
 - a_stock_fund(sub_domain="fund_info", fund_code="{etf2}")
 - macro(sub_domain="interest_rate")
```

## 工作流程

### 第一步：收集输入

与用户确认（含默认值）：

| 输入 | 选项 | 默认 |
|------|------|------|
| 组合规模 | 任意金额 | 30万元 |
| 风险偏好 | 保守 / 稳健 / 积极 | 稳健 |
| 投资期限 | 1–30+年 | 5年 |
| 收入需求 | 是（目标收益率） / 否（总回报） | 否 |
| 账户类型 | 普通证券账户 / 含个人养老金 | 普通账户 |
| 现有持仓 | 需纳入或排除的头寸 | 无 |
| 约束条件 | 行业排除、单股上限、ESG等 | 无 |
| 再平衡偏好 | 定期 / 阈值 / 混合 | 阈值（±5%） |

### 第二步：确定资产配置

将风险偏好和投资期限映射到战略资产配置。详细模型参见 [references/portfolio-framework.md](references/portfolio-framework.md)。

| 风险偏好 | 权益类 | 固定收益类 | 另类资产 | 现金 |
|---------|-------|----------|---------|------|
| 保守 | 20–35% | 40–55% | 5–10% | 10–15% |
| 稳健 | 40–60% | 25–40% | 5–10% | 5–10% |
| 积极 | 60–80% | 10–25% | 5–15% | 0–5% |

各大类内部分散化：

- **权益类**: A股大盘/中盘/小盘、港股通、QDII（如有额度）
- **固定收益**: 国债、政策性金融债、信用债、可转债
- **另类**: 黄金、商品、公募REITs
- **现金**: 货币基金、银行活期/定期

```
parallel:
 # 获取各类资产当前数据
 - a_stock_index(sub_domain="index_price", index_code="000300") # 沪深300
 - a_stock_index(sub_domain="index_price", index_code="000905") # 中证500
 - a_stock_index(sub_domain="index_price", index_code="000852") # 中证1000
 - macro(sub_domain="interest_rate") # 利率环境
 - macro(sub_domain="cpi_ppi") # 通胀环境
```

### 第三步：仓位管理

| 原则 | 应用 |
|------|------|
| 核心-卫星 | 60–80% 配置宽基指数ETF（核心），20–40% 配置主题/行业ETF或个股（卫星） |
| 单只个股上限 | 保守：3%、稳健：5%、积极：8% |
| 行业集中度上限 | 单一行业不超过权益仓位的25% |
| 相关性管理 | 卫星仓位之间避免高度相关 |
| 最低头寸 | 每个头寸至少5000元（考虑佣金和再平衡可操作性） |

```
# 获取ETF信息
parallel:
 - a_stock_fund(sub_domain="fund_info", fund_code="510300") # 沪深300ETF
 - a_stock_fund(sub_domain="fund_info", fund_code="510500") # 中证500ETF
 - a_stock_fund(sub_domain="fund_info", fund_code="518880") # 黄金ETF
```

### 第四步：风险与收益估算

| 指标 | 说明 |
|------|------|
| 预期年化收益 | 各资产类别预期收益的加权平均 |
| 预期波动率 | 组合标准差（使用相关性矩阵） |
| 夏普比率 | （预期收益 − 无风险利率）/ 波动率 |
| 最大回撤估计 | 该配置的历史最差情景 |
| 风险价值（95%） | 一年内95%置信度下的最大损失 |

详细资本市场假设参见 [references/portfolio-framework.md](references/portfolio-framework.md)。

```
# 获取历史数据用于风险估算
`open_search`
```

### 第五步：下行保护

| 风险偏好 | 保护策略 |
|---------|---------|
| 保守 | 较高现金仓位、短久期债券、红利股倾斜、可转债底仓 |
| 稳健 | 多资产分散、再平衡纪律、部分防御配置 |
| 积极 | 分散化为主要工具、极端时适当降仓、集中持仓设止损 |

### 第六步：再平衡规则

| 方法 | 触发 | 优势 | 劣势 |
|------|------|------|------|
| 定期 | 每季度/半年度 | 简单有纪律 | 可能错过漂移 |
| 阈值 | 任一资产偏离目标≥5% | 响应及时 | 需持续监控 |
| 混合 | 每季度检查 + 5%阈值覆盖 | 兼顾两者优点 | 略复杂 |

### 第七步：呈现组合

以结构化报告呈现，格式参见 [references/output-template.md](references/output-template.md)：

1. **组合摘要** — 输入参数、配置概览、预期结果
2. **资产配置图** — 按资产类别和市场分布
3. **持仓明细** — 每个头寸的代码、配置比例、金额、理由
4. **风险仪表盘** — 预期收益、波动率、夏普比率、最大回撤、VaR
5. **再平衡方案** — 规则、触发条件、执行指引
6. **下行保护** — 策略与压力测试情景
7. **收入测算**（如适用）
8. **实施指南** — 建仓顺序
9. **风险提示**

## 脚本资源

本 Skill 目录包含以下辅助资源：

| 文件路径 | 说明 |
|---------|------|
| `references/portfolio-framework.md` | 组合构建框架（资产配置模型、资本市场假设） |
| `references/output-template.md` | 输出报告模板 |
| `LICENSE.txt` | 许可证文件 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情、财务指标、估值
- `a_stock_index` — 指数行情、成分股
- `a_stock_industry` — 行业指数
- `a_stock_fund` — 基金/ETF信息
- `macro` — 宏观数据（利率、通胀）
- `report_search` — 资产配置研报
- `open_search` — 互联网搜索
- `open_search` — 信息检索
- `smart_screener` — 智能选股
- `task_create` — 任务追踪

### 内置脚本依赖
- 无（本 Skill 为纯分析框架，不依赖本地脚本）

## 重要注意事项

- **A股无资本利得税**：个人投资者股票交易免征资本利得税，这使得频繁再平衡的税负成本很低（仅印花税0.05%和佣金）。
- **分红税与持有期挂钩**：持有超1年免税、1个月–1年10%、不足1个月20%。组合中的高股息头寸应倾向长期持有。
- **货币基金作为"现金"**：余额宝等货币基金是中国投资者最常用的现金等价物，收益率高于活期存款。
- **可转债的独特价值**：A股可转债具有"下有保底、上不封顶"的非对称收益特征，是中国投资者的独特资产类别。
- **QDII额度受限**：投资海外资产需通过QDII基金，额度有限且可能暂停申购。全球化分散可能受限。
- **公募REITs**：中国公募REITs以基础设施为主（高速公路、产业园区、仓储物流），与海外以房地产为主的REITs不同。
- **不要忽视房产**：中国家庭资产中房产占比极高（通常60–70%），构建金融资产组合时应考虑已有的房产敞口。
- **行为管理最重要**：最好的组合是投资者能坚持持有的组合。A股波动大，不要为追求高收益而配置超出承受能力的风险。
