---
name: risk-analysis
description: 风险度量与压力测试——VaR/CVaR/最大回撤计算、蒙特卡洛模拟、极端尾部风险分析、历史情景压力测试。当用户询问风险分析、VaR、压力测试、蒙特卡洛模拟时使用此技能。
category: analysis
license: Apache-2.0
---

# 风险度量与压力测试 

## 概述

系统性风险度量方法论，涵盖VaR/CVaR计算、蒙特卡洛模拟、压力测试设计和尾部风险分析。为回测结果提供风险评估，为资产配置提供风险约束。

## 初始化

```
task_create(title="风险分析", steps=[
 "获取组合收益/净值数据",
 "计算描述性统计（均值/波动率/偏度/峰度）",
 "计算VaR/CVaR（历史模拟/参数/蒙特卡洛）",
 "执行压力测试（历史情景+假设情景）",
 "执行尾部风险分析",
 "生成风险分析报告"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股行情 | `a_stock_equity(sub_domain="行情数据")` |
| A股指数行情 | `a_stock_index(sub_domain="指数行情")` |
| 港股行情 | `hk_stock_equity(sub_domain="行情数据")` |
| 美股行情 | `us_stock_equity(sub_domain="行情数据")` |
| 债券数据 | `bond(sub_domain="国债收益率")` |
| 宏观数据 | `macro(sub_domain="利率数据")` |
| 回测结果文件 | `read(file_path="metrics.csv")` |
| 净值曲线文件 | `read(file_path="equity.csv")` |

### 三层降级路径

1. 首选：标准工具（如上表）
2. 次选：`open_search`
3. 兜底：`open_search(query="风险度量方法")`

### 批量数据获取

```
parallel: [
 a_stock_equity(sub_domain="行情数据"),
 a_stock_index(sub_domain="指数行情"),
 bond(sub_domain="国债收益率"),
 macro(sub_domain="利率数据")
]
```

## 核心概念

### 1. VaR（在险价值）

**定义**：在给定置信水平下，特定持有期内的最大预期损失。

#### 三种计算方法

| 方法 | 优点 | 缺点 |
|------|------|------|
| 历史模拟 | 无分布假设 | 依赖历史样本 |
| 参数法（正态） | 计算简单 | 假设正态分布 |
| 蒙特卡洛 | 灵活 | 计算量大 |

```python
# 历史模拟VaR
def historical_var(returns, confidence=0.95, horizon=1):
 sorted_returns = returns.sort_values()
 index = int((1 - confidence) * len(sorted_returns))
 var_1d = -sorted_returns.iloc[index]
 return var_1d * np.sqrt(horizon)

# 参数法VaR
def parametric_var(returns, confidence=0.95, horizon=1):
 mu = returns.mean()
 sigma = returns.std()
 z = norm.ppf(1 - confidence)
 var_1d = -(mu + z * sigma)
 return var_1d * np.sqrt(horizon)
```

### 2. CVaR/ES（条件VaR/期望损失）

**定义**：超过VaR阈值的平均损失，比VaR更保守。

| 指标 | VaR(95%) | CVaR(95%) | 含义 |
|------|----------|-----------|------|
| 典型值 | -2.1% | -3.4% | CVaR通常是VaR的1.3-1.8倍 |
| 次可加性 | 不满足 | 满足 | CVaR可用于组合风险分解 |
| 监管 | Basel II | Basel III | 监管趋势转向CVaR |

### 3. 最大回撤分析

```python
def max_drawdown_analysis(equity):
 peak = equity.cummax()
 drawdown = (equity - peak) / peak
 max_dd = drawdown.min()
 trough_idx = drawdown.idxmin()
 peak_idx = equity[:trough_idx].idxmax()
 return {
 'max_drawdown': max_dd,
 'peak_date': peak_idx,
 'trough_date': trough_idx,
 }
```

### 4. 蒙特卡洛模拟

使用几何布朗运动（GBM）模拟价格路径：
- 模拟10,000条路径
- 输出分布统计和VaR
- 设置随机种子保证可复现

### 5. 压力测试框架

#### 历史情景

| 情景 | 时期 | A股回撤 | 美股回撤 |
|------|------|---------|---------|
| 2008金融危机 | 2008.01-2008.10 | -65% | -50% |
| 2015股灾 | 2015.06-2015.08 | -45% | -10% |
| 2018贸易战 | 2018.01-2018.12 | -25% | -20% |
| 2020新冠 | 2020.01-2020.03 | -15% | -35% |
| 2022加息周期 | 2022.01-2022.10 | -20% | -25% |

#### 假设情景

| 情景 | 股票 | 国债 | 黄金 |
|------|------|------|------|
| 利率上升100bp | -10% | -8% | +5% |
| 信用危机 | -25% | +5% | +10% |
| 流动性枯竭 | -20% | -5% | -5% |
| 地缘冲突 | -15% | +3% | +15% |

### 6. 尾部风险分析

| 指标 | 计算 | 含义 |
|------|------|------|
| 峰度 | `returns.kurtosis()` | >3为厚尾，A股常在4-8 |
| 偏度 | `returns.skew()` | <0为左偏（大跌多于大涨） |
| 尾部比率 | 最差5% / 最好5% | >1表示下行风险更大 |

## 输出格式

```markdown
## 风险分析报告

### 核心风险指标
| 指标 | 值 |
|------|-----|
| 日波动率 | 1.85% |
| 年化波动率 | 29.3% |
| 最大回撤 | -32.5% (2024.09.15→2024.11.20) |
| VaR(95%,1D) | -2.8% |
| CVaR(95%,1D) | -4.2% |
| 偏度 | -0.45 |
| 峰度 | 5.2（厚尾） |

### 压力测试结果
| 情景 | 组合损失 | 是否触发止损 |
|------|---------|------------|
| 2020新冠重演 | -18.5% | 否 |
| 利率+100bp | -12.3% | 否 |
| 流动性枯竭 | -28.7% | 是 |

### 蒙特卡洛模拟（252天，10000条路径）
| 统计量 | 值 |
|--------|-----|
| 预期收益 | +8.2% |
| 亏损概率 | 35% |
| 最差5%情景 | -22.4% |

### 风控建议
1. 建议设置组合止损线 -15%
2. 尾部风险偏高，考虑配置5%黄金对冲
3. 危机中相关性上升，分散化效果会打折
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 本 SKILL.md | 风险度量与压力测试完整指南 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` / `a_stock_index` — A股数据
- `us_stock_equity` / `hk_stock_equity` — 海外市场数据
- `bond` — 债券数据
- `macro` — 宏观数据
- `read` — 读取回测结果

### 内置脚本依赖
```bash
pip install pandas numpy scipy statsmodels
```

## 注意事项

1. **VaR不是最大损失**：VaR只说"95%概率损失不超过X"，剩余5%可能远超
2. **正态假设危险**：金融收益几乎总是厚尾的，参数法VaR会低估风险
3. **历史不等于未来**：结构性变化时历史模拟会失效
4. **相关性不稳定**：正常市场的相关性矩阵在危机中会崩溃（相关性趋向1）
5. **蒙特卡洛种子**：设置随机种子保证可复现，至少10,000条路径
6. **持有期缩放**：时间平方根法则仅在i.i.d.收益下适用
