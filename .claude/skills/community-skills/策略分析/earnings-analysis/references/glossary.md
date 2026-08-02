# 盈利分析专业术语表

> 本文档覆盖盈利分析核心术语，按字母/分类索引。

## A

### ARPU（每用户平均收入）
**英文：** Average Revenue Per User 
**计算公式：** ARPU = 总收入 ÷ 用户总数 
**适用行业：** 电信、互联网、SaaS

### ARR（年度经常性收入）
**英文：** Annual Recurring Revenue 
**计算公式：** ARR = MRR × 12 
**适用行业：** SaaS、订阅制企业

## B

### Basis Point（基点，bps）
1个基点 = 0.01% = 0.0001 
100个基点 = 1% 
用于衡量利率、利润率、利差变化

### Beat（超预期）
实际业绩高于一致预期。按幅度分类：
- 小幅超预期：1-3%
- 中幅超预期：3-5%
- 大幅超预期：5%+

### Beat and Sell-Off（超预期但下跌）
财报超预期但股价反而下跌。常见原因：
- 指引大幅下调
- 核心业务指标恶化（如 NRR 下降）
- 一次性收益导致虚假超预期

## C

### Consensus Estimates（一致预期）
卖方分析师对关键财务指标预测的中位数或平均值。 
**取数方式：** A股用 `a_stock_equity` sub_domain="一致预期"，美股/港股用 `open_search`

## D

### DIO（存货周转天数）
**公式：** DIO = （平均存货 ÷ 销货成本）× 365 
**取数方式：** `a_stock_equity` sub_domain="财务指标"

### DPO（应付账款周转天数）
**公式：** DPO = （平均应付账款 ÷ 销货成本）× 365

### DSO（应收账款周转天数）
**公式：** DSO = （平均应收账款 ÷ 收入）× 365

### DDD（现金转换周期）
**公式：** DDD = DSO + DIO - DPO

## E

### EBITDA（税息折旧及摊销前利润）
**公式：** EBITDA = 净利润 + 利息 + 税费 + 折旧 + 摊销

### EPS（每股收益）
**公式：** EPS = （净利润 - 优先股股息）÷ 普通股股数 
- **GAAP EPS：** 按会计准则计算
- **Non-GAAP EPS：** 剔除一次性费用/股权激励等

## F

### FCF（自由现金流）
**公式：** FCF = 经营现金流 - 资本支出 
**FCF Margin：** FCF / 收入 × 100% 
**FCF Conversion：** FCF / EBITDA × 100%（优质标准 >80%）

## G

### GAAP（美国通用会计准则）
**英文：** Generally Accepted Accounting Principles 
中国对应为 CAS（中国企业会计准则），核心逻辑相近

### Guidance（指引）
管理层对未来业绩的预期。类型：
- 收入指引
- EPS 指引
- 运营指标指引

## M

### Miss（低于预期）
实际业绩低于一致预期。

### MRR（月度经常性收入）
**公式：** MRR = ARPU × 活跃用户数

## N

### NRR（净留存率）
**英文：** Net Revenue Retention 
**公式：** NRR = （期初ARR - 流失ARR + 扩张ARR）÷ 期初ARR × 100% 
**标准：** >100% 表示现有客户收入增长；>120% 为行业领先

## P

### P/E（市盈率）
**公式：** P/E = 每股价格 ÷ EPS 
- **远期 P/E（Forward P/E）：** 使用预期 EPS
- **滚动 P/E（Trailing/T TM P/E）：** 使用过去 12 个月 EPS

## R

### ROE（净资产收益率）
**公式：** ROE = 净利润 ÷ 平均净资产

## S

### Same-Store Sales（同店销售，SSS）
零售行业核心指标，排除新开店影响，衡量现有门店表现。

## T

### TTM（过去十二个月）
**英文：** Trailing Twelve Months 
用于平滑季节性波动

### NTM（未来十二个月）
**英文：** Next Twelve Months 
前瞻指标

## W

### Whisper Number（市场隐含预期）
买方实际期望的非公开预测，通常高于一致预期。
