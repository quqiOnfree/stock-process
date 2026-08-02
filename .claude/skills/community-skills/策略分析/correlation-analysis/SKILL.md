---
name: correlation-analysis
description: 相关性与协整分析——联动发现、深度收益率相关分析、板块聚类、已实现相关性、Engle-Granger/Johansen协整检验、半衰期、Kalman动态对冲比率、跨市场联动分析、配对交易信号生成。当用户询问相关性分析、协整检验、配对交易、对冲比率时使用此技能。
category: analysis
license: Apache-2.0
---

# 相关性与协整分析 

## 概述

相关性分析是配对交易、组合构建和风险管理的基础工具。覆盖四种分析模式、完整协整检验框架、跨市场联动分析，以及从分析到配对交易信号的完整工作流。

## 初始化

```
task_create(title="相关性与协整分析", steps=["获取资产数据", "计算相关性矩阵", "协整检验", "半衰期计算", "信号生成", "输出报告"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股行情 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 港股个股行情 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 美股个股行情 | `us_stock_equity(sub_domain="price", stock_code="{code}")` |
| A股指数行情 | `a_stock_index(sub_domain="index_quote", index_code="{code}")` |
| A股行业指数 | `a_stock_industry(sub_domain="industry_index")` |
| 行业分类 | `a_stock_industry(sub_domain="classification", stock_code="{code}")` |
| 外汇汇率 | `forex(sub_domain="exchange_rate", pair="{pair}")` |
| 期货行情 | `futures(sub_domain="quote", contract_code="{code}")` |
| 相关性研报 | `report_search(query="配对交易 相关性分析 协整")` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity` / `hk_stock_equity` / `us_stock_equity`）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code1}")
 - a_stock_equity(sub_domain="price", stock_code="{code2}")
 - a_stock_equity(sub_domain="price", stock_code="{code3}")
 - a_stock_index(sub_domain="index_quote", index_code="000300")
 - a_stock_industry(sub_domain="classification", stock_code="{code1}")
```

## 四种分析模式

### 模式1：联动发现
给定目标资产，扫描候选池中高相关资产，构建配对交易候选池。

### 模式2：深度收益率相关分析
对两个资产进行完整的双变量相关研究，包括Pearson/Spearman/Kendall、Beta/R²、滚动相关性、价差Z-Score。

### 模式3：板块聚类
对N个资产的相关性矩阵进行层次聚类，发现板块结构。

### 模式4：已实现相关性
计算滚动相关性时间序列，按市场状态（牛市/熊市/高波动）分析条件相关性。

## 协整分析

### Engle-Granger 两步法
适用于两变量配对，快速直观。H0：不存在协整关系。

### Johansen 协整检验
适用于三个及以上资产，估计协整向量数量（秩）。

### 半衰期计算
衡量价差偏离均衡后回归均值所需时间。
- <5天：极快回归，适合日内/隔夜交易
- 5-20天：快速回归，短期配对交易理想区间
- 20-60天：中速回归，中期持有
- >60天：慢速回归，配对交易风险高

### Kalman滤波动态对冲比率
静态OLS对冲比率无法捕捉协整关系的渐变漂移，Kalman滤波提供持续更新的动态对冲比率。

## 跨市场相关性

### 经验性跨市场联动规律

| 市场对 | 平均相关性 | 传导方向 | 滞后 |
|-------|---------|---------|------|
| A股↔港股 | 0.5-0.7 | 双向，港股略领先 | 0-1天 |
| A股↔美股 | 0.2-0.4 | 美股隔夜领先 | 1天 |
| 人民币汇率↔A股 | -0.2~0.3 | 人民币贬值→外资流出→A股走弱 | 0-2天 |

## 配对交易信号生成

### 完整工作流

1. 资产筛选：Pearson>0.6 + 协整p<0.05
2. 价差质量评估：半衰期5-60天 + ADF p<0.05
3. 对冲比率选择：稳定配对用OLS，漂移配对用Kalman
4. 信号生成：Z-Score阈值（entry=2.0, exit=0.5, stop=3.5）
5. 信号监控：每日更新Z-Score，每月重新检验协整

## 输出格式

```markdown
## 相关性与协整分析报告

### 配对: [资产A] vs [资产B]

#### 相关性统计
| 指标 | 值 | 解读 |
|------|------|------|
| Pearson r | 0.82 | 强线性正相关 |
| Beta (A/B) | 1.15 | A对B的敏感度 |
| R² | 0.67 | B解释A 67%的收益方差 |

#### 协整检验
| 方法 | 统计量 | p值 | 结论 |
|------|--------|------|------|
| Engle-Granger | -4.12 | 0.008 | 协整 ** |

#### 均值回归特征
| 指标 | 值 |
|------|------|
| OLS对冲比率 | 1.23 |
| 半衰期 | 18.5天 |

#### 推荐配对交易参数
| 参数 | 值 |
|------|-----|
| entry_z | 2.0 |
| exit_z | 0.5 |
| stop_z | 3.5 |
| lookback | 60天 |
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情数据
- `hk_stock_equity` — 港股行情数据
- `us_stock_equity` — 美股行情数据
- `a_stock_index` — A股指数数据
- `a_stock_industry` — 行业分类/指数
- `forex` — 外汇数据
- `futures` — 期货数据
- `report_search` — 相关性研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- `pandas` / `numpy` / `scipy` / `statsmodels` — 统计计算
- `matplotlib` / `seaborn` — 可视化

## 注意事项

1. **价格vs收益率**：协整检验用价格序列（非平稳），相关性分析用收益率序列（平稳）
2. **数据对齐**：跨市场分析必须处理假日错位，用内连接对齐
3. **协整≠高相关**：两个序列可以Pearson<0.3但协整，反之亦然
4. **样本外验证**：必须验证协整关系在样本外是否存续
5. **危机期风险**：危机时相关性跳升，配对两腿可能同时崩溃
6. **A股特殊性**：A股含大量非交易日，跨市场比较时日期对齐尤为重要
7. **多重检验**：同时检验N个资产对时，需用BH-FDR调整p值
