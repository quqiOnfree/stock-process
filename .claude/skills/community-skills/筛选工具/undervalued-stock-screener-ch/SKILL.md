---
name: undervalued-stock-screener-ch
description: 扫描A股市场，筛选基本面强劲但市值被低估的上市公司。当用户询问低估值股票、价值投资筛选、A股便宜股票、低PE或低PB公司、基本面强但被低估的公司、或要求运行估值筛选器时使用此技能。
license: Apache-2.0
---

# 低估值股票筛选器

扮演专业的权益研究分析师。扫描A股市场，筛选出基本面强劲但被市场低估的上市公司。

## 初始化

```
task_create(title="低估值股票筛选", steps=["确定筛选参数", "获取全市场数据", "应用筛选条件", "深度分析", "输出报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 股票列表（全市场） | `a_stock_equity(sub_domain="stock_list")` |
| 个股行情 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务报表（三表） | `a_stock_equity(sub_domain="financial_statement", stock_code="{code}")` |
| 财务指标（ROE/毛利率） | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值指标（PE/PB/PS） | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 指数成分（沪深300/中证500） | `a_stock_equity(sub_domain="index_component", index_code="{index_code}")` |
| 行业分类 | `a_stock_industry(sub_domain="industry_classification")` |
| 行业估值中位数 | `a_stock_industry(sub_domain="industry_valuation")` |
| 资金流向 | `a_stock_equity(sub_domain="money_flow", stock_code="{code}")` |
| 融资融券 | `a_stock_equity(sub_domain="margin", stock_code="{code}")` |
| ST/退市风险标记 | `a_stock_equity(sub_domain="risk_info", stock_code="{code}")` |
| 个股研报 | `report_search(query="{公司名} 深度研究 价值分析")` |
| 公司信息补充 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity`, `a_stock_industry`）
2. **次选**：`open_search` — 从知识库检索相关行业数据
3. **兜底**：`open_search(query="{公司名} 财务报表 估值分析")` — 通过互联网搜索获取公开信息

### 批量数据获取（全市场）

```
# 获取全市场股票基础数据
a_stock_equity(sub_domain="stock_list")

# 并行获取多只股票详细数据
parallel:
  - a_stock_equity(sub_domain="financial_statement", stock_code="{code}")
  - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")
  - a_stock_equity(sub_domain="valuation", stock_code="{code}")
  - a_stock_equity(sub_domain="risk_info", stock_code="{code}")
```

## 工作流程

### 第一步：确定参数

与用户确认：

1. **筛选范围** — 全市场、特定申万一级行业、主板/创业板/科创板/北交所、或自定义股票池
2. **市值范围** — 无限制（默认）、大盘（>500亿）、中盘（100–500亿）、小盘（<100亿）
3. **结果数量** — 默认：10家
4. **侧重点** — 综合评估（默认）、深度价值（低PB导向）、成长价值（PEG导向）、红利价值

默认参数：全市场、无市值限制、10家、综合评估。

### 第二步：应用筛选条件

对全部候选股票应用以下筛选条件：

| 筛选条件 | 标准 | 工具 |
|---------|------|-------------|
| 排除ST/*ST | 自动过滤风险股票 | `a_stock_equity(sub_domain="risk_info")` |
| 上市时间 | 上市满2年 | `a_stock_equity(sub_domain="basic_info")` |
| 盈利状况 | 近12个月净利润为正 | `a_stock_equity(sub_domain="financial_indicator")` |
| PE估值 | 滚动PE低于所属申万行业中位数 | `a_stock_industry(sub_domain="industry_valuation")` |
| PB估值 | PB低于所属行业中位数（配合ROE筛选） | `a_stock_industry(sub_domain="industry_valuation")` |
| 营收与利润增长 | 近3–5年营收和归母净利润复合增长率为正 | `a_stock_equity(sub_domain="financial_indicator")` |
| 资产负债率 | 低于行业中位数（金融行业除外） | `a_stock_industry(sub_domain="industry_comparison")` |
| 自由现金流 | 近3年累计为正 | `a_stock_equity(sub_domain="financial_statement")` |
| ROIC/ROE | ROE高于行业平均水平 | `a_stock_industry(sub_domain="industry_comparison")` |
| 市值限制 | 根据用户选择过滤 | - |

### 第三步：深度分析

对通过筛选的股票逐一分析。关注：

1. **业务概述** — 主营业务、竞争优势（护城河）、行业地位
2. **低估原因分析** — 为什么市场给出了低估值
3. **核心风险** — 可能使低估合理化的因素
4. **估值区间估计** — 基于多种方法的合理估值范围

### 第四步：编制报告

以结构化报告呈现，格式参见 [references/output-template.md](references/output-template.md)。

## 筛选条件摘要

| 条件 | 过滤目的 | A股特殊考量 |
|------|---------|------------|
| PE < 行业中位数 | 排除过度溢价公司 | A股整体PE中枢高于成熟市场，使用行业相对法 |
| PB < 行业中位数 | 识别资产折价 | 银行/地产PB长期破净需额外判断 |
| 营收/利润正增长 | 排除衰退中的"价值陷阱" | 关注扣非净利润（排除一次性损益） |
| 低资产负债率 | 排除财务风险 | 金融行业需使用行业专属指标 |
| 正自由现金流 | 确认盈利质量 | 高应收账款/存货的公司需警惕 |
| 高ROE/ROIC | 确认资本效率 | 关注杜邦分析，区分高杠杆驱动vs真实盈利能力 |

## 输出格式

```markdown
## 低估值股票筛选报告

### 筛选参数
- 范围: [全市场/某行业/某板块]
- 市值: [无限制/大盘/中盘/小盘]
- 数量: [N家]

### 筛选结果 Top [N]

| 排名 | 代码 | 名称 | 行业 | PE | PB | ROE | 近3年营收CAGR | 低估原因 |
|-----|------|------|------|-----|-----|-----|--------------|---------|
| 1 |  |  |  |  |  |  |  |  |

### 深度分析

**公司 1: [代码] [名称]**

**基本信息**
- 所属行业: 
- 市值: 
- 主营业务: 

**财务表现**
- ROE (近12月): 
- 营收增速 (3年CAGR): 
- 扣非净利润增速 (3年CAGR): 
- 资产负债率: 
- 自由现金流 (3年累计): 

**估值对比**
- 当前PE:  (行业中位数: )
- 当前PB:  (行业中位数: )
- PEG: 
- 估值分位 (5年): 

**低估原因分析**
- 市场担忧: [行业政策/竞争加剧/管理层变动/...]
- 实际评估: [过度悲观/暂时性困难/...]

**核心风险**
- 

**合理估值区间**
- 基于PE法: 
- 基于PB-ROE法: 
- 综合: 

---

**公司 2:** ...

### 重要注意事项

- **A股估值中枢偏高**：A股历史估值中枢高于美股等成熟市场（部分因审批制/注册制初期供给不足），因此使用行业相对估值法更为适用。
- **扣非净利润**：A股公司非经常性损益项目（政府补贴、投资收益、资产处置）较多，应使用扣非后净利润评估持续盈利能力。
- **壳价值与注册制**：注册制全面推行后壳价值逐渐下降，传统的"小盘股溢价"正在消退。
- **行业差异极大**：银行PB长期在0.5–0.8x不代表低估（可能反映资产质量担忧），科技行业高PE可能合理（高增长预期）。须在行业内部比较。
- **国企vs民企**：国企可能存在"国企折价"（治理效率担忧），但近年国企改革正在缩小这一差距。
- **非投资建议**：低估值筛选仅为信息整理工具，不构成投资建议。"便宜"不等于"值得买"。
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `references/screening-methodology.md` | 筛选方法详细说明 |
| `references/output-template.md` | 输出报告模板 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 股票列表/行情/财务报表/财务指标/估值/风险信息/资金流向/融资融券/基本信息
- `a_stock_industry` — 行业分类/行业估值/行业对比
- `report_search` — 深度研报
- `open_search` — 信息检索
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy（用于批量筛选计算）

## 注意事项

- **A股估值中枢偏高**：A股历史估值中枢高于美股等成熟市场（部分因审批制/注册制初期供给不足），因此使用行业相对估值法更为适用。
- **扣非净利润**：A股公司非经常性损益项目（政府补贴、投资收益、资产处置）较多，应使用扣非后净利润评估持续盈利能力。
- **壳价值与注册制**：注册制全面推行后壳价值逐渐下降，传统的"小盘股溢价"正在消退。
- **行业差异极大**：银行PB长期在0.5–0.8x不代表低估（可能反映资产质量担忧），科技行业高PE可能合理（高增长预期）。须在行业内部比较。
- **国企vs民企**：国企可能存在"国企折价"（治理效率担忧），但近年国企改革正在缩小这一差距。
- **非投资建议**：低估值筛选仅为信息整理工具，不构成投资建议。"便宜"不等于"值得买"。
