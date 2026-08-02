# 行业特定盈利指标

> 不同行业的盈利分析侧重不同。本文档提供行业特定指标及其对应的 数据获取方式。

## 行业指标速查表

### 1. 科技/SaaS 行业

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 净留存率 | NRR (Net Revenue Retention) | >120% | `open_search` "公司名 NRR" |
| 年度经常性收入 | ARR (Annual Recurring Revenue) | 持续增长 | 财报/`open_search` |
| 每用户平均收入 | ARPU | 趋势向上 | 财报/`open_search` |
| 客户获取成本回收期 | CAC Payback | <18个月 | `open_search` |
| LTV/CAC | — | >3x | `open_search` |
| 研发费用率 | R&D % Revenue | 15-25% | `a_stock_equity` sub_domain="财务指标" 或 `us_stock_equity` sub_domain="财务指标" |
| 剩余履约义务 | RPO (Remaining Performance Obligations) | 增速>收入增速 | 10-Q/财报披露 |

**SaaS 盈利分析重点：**
- NRR 趋势比当季收入超预期更重要
- 关注"Rule of 40"：收入增速% + FCF Margin% ≥ 40%
- 大客户贡献占比变化
- billings vs revenue 差异

### 2. 零售/消费行业

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 同店销售增速 | SSS (Same-Store Sales) | >3% | `open_search` "公司名 同店" |
| 毛利率 | Gross Margin | 趋势稳定/向上 | `a_stock_equity` sub_domain="财务指标" |
| 存货周转天数 | DIO | 趋势下降 | `a_stock_equity` sub_domain="财务指标" |
| 客单价 | ASP (Average Selling Price) | 温和上涨 | 财报/`open_search` |
| 新店坪效 | Sales per sqft | 稳定 | `open_search` |
| 线上渗透率 | Online Penetration | 趋势提升 | `open_search` |

**零售盈利分析重点：**
- 拆分同店 vs 新店贡献
- 量价拆分：销量增长 vs 提价贡献
- 库存健康度（存货增速 vs 收入增速）
- 季节性调整（Q4 节日效应）

### 3. 金融/银行业

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 净息差 | NIM (Net Interest Margin) | 趋势稳定 | `a_stock_equity` sub_domain="财务指标" + `open_search` |
| 不良贷款率 | NPL Ratio | <1.5% | `a_stock_equity` sub_domain="财务指标" |
| 拨备覆盖率 | Provision Coverage | >150% | `a_stock_equity` sub_domain="财务指标" |
| 资本充足率 | CAR | >12% | `open_search` "公司名 资本充足率" |
| 非息收入占比 | Non-interest % | 趋势提升 | `a_stock_equity` sub_domain="利润表" |
| ROE | Return on Equity | >12% | `a_stock_equity` sub_domain="财务指标" |

**银行盈利分析重点：**
- NIM 受利率环境影响大，需与 LPR/政策利率联动分析
- 资产质量（NPL→关注类→逾期贷款的前瞻性链条）
- A 股银行需关注拨备覆盖率是否有"以丰补歉"现象

### 4. 医药/生物科技行业

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 研发管线进展 | Pipeline Updates | 关键里程碑 | `open_search` "公司名 管线 临床" |
| 研发费用率 | R&D % Revenue | 15-30% | `a_stock_equity` sub_domain="财务指标" |
| 核心产品收入 | Key Drug Revenue | 增速>总收入增速 | `open_search` 财报解读 |
| 集采影响 | VBP Impact（A股特有） | 量增能否对冲价降 | `open_search` "公司名 集采" |
| 创新药收入占比 | Innovation % | 趋势提升 | `open_search` |

**医药盈利分析重点：**
- 创新药 vs 仿制药/传统药收入占比演变
- 管线催化剂时间表（临床数据读出、NDA/BLA 审批）
- A 股特殊：集采降价冲击 + 国谈续约

### 5. 制造业/周期行业

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 产能利用率 | Capacity Utilization | >80% | `open_search` |
| 订单/收入比 | Book-to-Bill | >1.0 | `open_search` |
| 原材料成本占比 | Material % COGS | 趋势可控 | `a_stock_equity` sub_domain="利润表" |
| 存货变化 | Inventory Change | 与需求匹配 | `a_stock_equity` sub_domain="资产负债表" |
| 资本支出/折旧 | CapEx/D&A | 1.0-1.5x 为健康 | `a_stock_equity` sub_domain="现金流量表" |

**制造业盈利分析重点：**
- 上游原材料价格趋势对毛利率的传导时滞
- 订单能见度（在手订单/季度收入比值）
- 产能扩张节奏与需求匹配度

### 6. 房地产行业（A股/港股特色）

| 指标 | 英文 | 优质标准 | 取数方式 |
|------|------|----------|----------|
| 合同销售额 | Contracted Sales | 同比趋势 | `open_search` "公司名 销售公告" |
| 已售未结转 | Unrecognized Revenue | 充足 | `open_search` |
| 净负债率 | Net Gearing | <100% | `a_stock_equity` sub_domain="财务指标" |
| 融资成本 | Average Funding Cost | <6% | `open_search` |
| 土储质量 | Land Bank Quality | 一二线占比 | `open_search` |

## 跨行业通用指标

无论什么行业，以下指标必须检查：

| 指标 | 计算 | 警戒线 |
|------|------|--------|
| 净现比 | 经营现金流 / 净利润 | <0.8 为警告 |
| 应收增速/收入增速 | 应收同比增速 / 收入同比增速 | >1.3 为警告 |
| 存货增速/收入增速 | 存货同比增速 / 收入同比增速 | >1.5 为警告 |
| 商誉/净资产 | 商誉 / 净资产 | >30% 需关注减值风险 |
| 经营现金流趋势 | 连续3季度方向 | 连续下降为警告 |
