---
name: earnings-analysis
description: "盈利分析专业版（Earnings Analysis Pro）——全球市场财报季盈利分析框架，覆盖财报前瞻（预览）与财报后分析全链路。财报前瞻路径：一致预期追踪、Bull/Base/Bear 情景分析、催化剂识别、交易策略设置。财报后分析路径：Beat/Miss 超预期检测、盈利质量诊断、管理层指引解读、行业横向对比、估值修正。内置 ECharts 可视化规范，支持 A股/港股/美股三市场。触发词：盈利分析、财报分析、业绩分析、超预期、Beat、Miss、EPS、盈利质量、指引、Guidance、一致预期、财报电话会、earnings call、盈利预测、财报前瞻、业绩前瞻、财报前分析、earnings preview、季报分析、年报分析、Beat and Sell-Off、盈利拆解、利润率分析、Bull Case、Bear Case、情景分析、催化剂清单、期权隐含波动。"
---

# 盈利分析专业版（Earnings Analysis）

## 技能定位

本技能提供**财报全链路的盈利分析框架**，覆盖财报前瞻（预览）与财报后分析两大阶段。

**财报前瞻（路径 E）：**
1. 一致预期追踪与修正方向监控
2. Bull/Base/Bear 三种情景构建
3. 催化剂/关键变量识别
4. 财报前交易策略设置

**财报后分析（路径 A/B/C）：**
1. Beat/Miss 超预期检测与分类
2. 收入/利润质量多维诊断
3. 管理层指引解读与可信度评估
4. 行业横向盈利对比
5. 估值修正与目标价推导

## references 路由表

根据用户问题匹配对应子文档：

| 分类 | 触发条件 | 子文档 |
|------|----------|--------|
| **A: 单公司盈利深度分析（财报后）** | 分析某公司财报/盈利/业绩 | `references/core-guide.md` |
| **B: 行业盈利横向对比** | 对比同行业多家公司盈利 | `references/core-guide.md` + `references/industry-metrics.md` |
| **C: 盈利报告生成** | 生成/撰写盈利分析报告 | `references/core-guide.md` + `references/report-template.md` |
| **D: 可视化增强** | 需要图表/可视化/ECharts | 额外加载 `references/visualization-examples.md` |
| **E: 财报前瞻/盈利预览（财报前）** | 财报发布前的一致预期、情景分析、催化剂识别 | `references/earnings-preview-guide.md` |
| **F: 术语/练习** | 查询术语含义、练习盈利分析 | `references/glossary.md` / `references/exercises.md` |

> 补充条件1：当涉及行业特定指标（SaaS/零售/金融/医药等）时，额外加载 `references/industry-metrics.md`。
>
> 补充条件2（同行联动自动触发）：当执行路径 A（单公司分析）时，若在数据收集阶段发现该公司所在行业有 2 家以上同行在近 30 天内发布财报，**自动升级为路径 B**（行业横向对比），追加加载 `references/industry-metrics.md`，在报告中增加"行业盈利对比"模块。判断依据：通过 `open_search` 搜索"[行业名] 财报季 业绩"确认同行财报发布情况。
>
> 补充条件3（财报前/后自动切换）：如果用户 query 明确提到"财报前瞻"、"业绩前瞻"、"财报前"、"earnings preview"，或当前日期距财报发布日还有 1 天以上且财报尚未发布 → 使用路径 E（盈利预览）。如果财报已发布（用户提到"财报"、"业绩预告"、"业绩快报"、"季报"、"年报"） → 使用路径 A/B/C。**当不确定时，先搜索确认财报是否已发布，再选择路径。**

## 全局约束

### 数据工具映射

根据标的市场选择对应工具：

| 数据需求 | A股工具 | 美股工具 | 港股工具 |
|----------|---------|----------|----------|
| 利润表（收入/EPS/利润率） | `a_stock_equity` sub_domain="利润表" | `us_stock_equity` sub_domain="财务报表" | `hk_stock_equity` sub_domain="财务报表" |
| 估值数据（PE/PB/EV） | `a_stock_equity` sub_domain="个股估值" | `us_stock_equity` sub_domain="估值数据" | `hk_stock_equity` sub_domain="估值数据" |
| 日K线（股价走势） | `a_stock_equity` sub_domain="日K线" | `us_stock_equity` sub_domain="行情数据" | `hk_stock_equity` sub_domain="行情数据" |
| 财务指标（ROE/毛利率等） | `a_stock_equity` sub_domain="财务指标" | `us_stock_equity` sub_domain="财务指标" | — |
| 一致预期/盈利预测 | `a_stock_equity` sub_domain="一致预期" | `open_search` | `open_search` |
| 研报/电话会/公告 | `a_stock_equity` sub_domain="公司公告" + `open_search` | `open_search` | `hk_stock_equity` sub_domain="公司公告" + `open_search` |
| 资产负债表 | `a_stock_equity` sub_domain="资产负债表" | `us_stock_equity` sub_domain="财务报表" | `hk_stock_equity` sub_domain="财务报表" |
| 现金流量表 | `a_stock_equity` sub_domain="现金流量表" | `us_stock_equity` sub_domain="财务报表" | `hk_stock_equity` sub_domain="财务报表" |
| 行业对比筛选 | `smart_screener` | `smart_screener` | `smart_screener` |

### Beat/Miss 分类矩阵

| 类型 | 收入 | EPS | 指引 | 预期市场反应 |
|------|------|-----|------|-------------|
| 🟢 全面超预期 | Beat | Beat | 上调 | 强烈上涨 +5~15% |
| 🟡 收入驱动超预期 | Beat | Beat | 维持 | 温和上涨 +2~5% |
| 🟠 成本驱动超预期 | Miss | Beat | 维持 | 平盘或小跌 |
| 🔴 超预期但指引下调 | Beat | Beat | 下调 | 可能下跌（Beat and Sell-Off） |
| ⚫ 全面低于预期 | Miss | Miss | 下调 | 强烈下跌 -5~15% |
| 🔵 表面Miss实际稳健 | Miss | Miss | 维持 | 盘后跌后反弹 |
| 🟣 同比Miss但环比改善 | Miss(YoY) | Miss(YoY) | 维持/上调 | 拐点信号，盘后波动后企稳 |

> **🟣 环比改善型识别规则**：同比仍为 Miss，但环比收入增速/利润率连续 2 个季度改善。此类型在 A 股周期/科技股中常见，是"业绩底→估值底"的前瞻信号。分析时须额外输出环比趋势图（参考可视化规范图表1），并对比行业同行环比趋势。

### ECharts 可视化规范

在报告中根据场景嵌入以下图表（使用 `echarts` 代码块）：

**图表1：季度收入/净利润趋势**（折线图）
- X轴：近8个季度（如 2024Q1~2025Q4）
- Y轴双轴：左=收入（柱状），右=净利润（折线）
- 标注一致预期虚线（如有数据）

**图表2：EPS 实际 vs 预期对比**（分组柱状图）
- X轴：近4-8个季度
- 两组柱：实际EPS（蓝色）、一致预期EPS（灰色）
- 超预期标绿，低于预期标红

**图表3：利润率趋势**（多折线图）
- 毛利率、营业利润率、净利率三条线
- 标注关键拐点原因

**图表4：收入结构演变**（堆叠面积图/堆叠柱状图）
- 按业务/产品/地区拆分收入构成
- 展示结构变化趋势

**图表5：估值区间**（区域折线图）
- PE(TTM) 或 PE(Forward) 的历史走势
- 标注均值线、±1标准差区间
- 标注当前位置

> 每篇盈利报告建议输出 2~4 张图表，优先选图表1和图表2。

### 输出结构（与 SOUL.md 兼容）

1. **核心结论**（2-3句）：Beat/Miss 类型判定 + 盈利质量一句话定性 + 估值影响
2. **关键数据速览**（表格）：收入/EPS/利润率 vs 预期 vs 同比
3. **深度分析**：收入质量 → 盈利能力 → 现金流验证 → 指引解读
4. **ECharts 可视化**：2-4张关键图表
5. **估值影响与修正**：盈利修正对估值的影响
6. **风险提示 + 数据来源**
