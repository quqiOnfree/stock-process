量化统计方法——ADF单位根/协整检验、GARCH波动率建模、回归诊断（异方差/自相关）、Bootstrap、假设检验。当用户询问统计检验、协整、GARCH、Bootstrap、假设检验时使用此技能。
# 量化统计方法

## 概述

量化投资中常用的统计方法论，涵盖时间序列检验、波动率建模、回归诊断和统计推断。为策略开发和因子研究提供统计基础。

## 初始化

```
task_create(title="量化统计分析", steps=[
  "获取目标资产价格/收益数据",
  "执行平稳性检验（ADF）",
  "执行协整检验（如需配对交易）",
  "拟合GARCH波动率模型（如需）",
  "执行回归诊断",
  "生成统计检验报告"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股价格序列 | `a_stock_equity(sub_domain="行情数据")` |
| A股指数价格序列 | `a_stock_index(sub_domain="指数行情")` |
| 港股价格序列 | `hk_stock_equity(sub_domain="行情数据")` |
| 美股价格序列 | `us_stock_equity(sub_domain="行情数据")` |
| 宏观经济数据 | `macro(sub_domain="GDP/CPI/PMI等")` |
| 因子数据 | `a_stock_equity(sub_domain="估值数据")` |
| 统计方法参考 | `open_search(query="量化统计方法")`|

### 三层降级路径

1. 首选：标准工具（如上表）
2. 兜底：`open_search(query="量化统计方法")`

### 批量数据获取

```
parallel: [
  a_stock_equity(sub_domain="行情数据"),
  a_stock_index(sub_domain="指数行情"),
  macro(sub_domain="利率数据")
]
```

## 核心概念

### 时间序列检验

#### 1. ADF 单位根检验（平稳性检验）

**重要性**：对非平稳序列直接回归会产生伪回归，结论不可靠。

```python
from statsmodels.tsa.stattools import adfuller

def adf_test(series, significance=0.05):
    """ADF检验：H0=存在单位根（非平稳），H1=平稳"""
    result = adfuller(series.dropna(), autolag='AIC')
    return {
        'adf_statistic': result[0],
        'p_value': result[1],
        'is_stationary': result[1] < significance,
        'critical_values': result[4],
    }
```

**判断规则**：

| p值 | 结论 | 处理 |
|-----|------|------|
| < 0.01 | 强平稳 | 可直接用于回归/建模 |
| 0.01-0.05 | 平稳 | 可用 |
| 0.05-0.10 | 弱证据 | 差分后重新检验 |
| > 0.10 | 非平稳 | 必须差分或用协整处理 |

**常见金融序列平稳性**：

| 序列 | 典型结果 | 处理方式 |
|------|---------|---------|
| 价格序列 | 非平稳（单位根） | 用对数收益率 |
| 对数收益率 | 平稳 | 可直接使用 |
| PE/PB序列 | 通常非平稳 | 用变化量或取对数 |
| 波动率序列 | 通常平稳 | 可直接使用 |

#### 2. 协整检验

**用途**：判断两个非平稳序列是否存在长期均衡关系（配对交易/统计套利的基础）。

```python
from statsmodels.tsa.stattools import coint

def cointegration_test(y, x):
    """Engle-Granger两步协整检验，H0：无协整关系"""
    score, p_value, critical = coint(y, x)
    return {
        'test_statistic': score,
        'p_value': p_value,
        'is_cointegrated': p_value < 0.05,
    }
```

**配对交易信号**：
```
z_score = (价差 - 均值) / 标准差

| z_score | 信号 |
|---------|------|
| > 2.0 | 做空价差（卖y买x） |
| > 1.5 | 小仓做空价差 |
| < -1.5 | 小仓做多价差 |
| < -2.0 | 做多价差（买y卖x） |
| 回到0附近 | 平仓 |
```

#### 3. Granger 因果检验

```python
from statsmodels.tsa.stattools import grangercausalitytests

def granger_test(data, x_col, y_col, max_lag=5):
    """检验x是否Granger因果y（历史x是否有助于预测y）"""
    results = grangercausalitytests(data[[y_col, x_col]].dropna(), maxlag=max_lag)
    return {lag: results[lag][0]['ssr_ftest'][1] for lag in range(1, max_lag+1)}
```

### GARCH 波动率建模

#### GARCH(1,1) 模型

```
收益率: r_t = μ + ε_t
波动率: σ²_t = ω + α×ε²_{t-1} + β×σ²_{t-1}

参数含义:
- ω (omega): 长期方差基线
- α (alpha): 昨日冲击对今日波动率的影响
- β (beta): 昨日波动率对今日的持续性
- α + β: 波动率持续性（通常0.95-0.99）
- 长期波动率 = sqrt(ω / (1 - α - β))
```

#### GARCH 变体

| 模型 | 特点 | 适用场景 |
|------|------|---------|
| GARCH(1,1) | 基准，对称冲击 | 默认选择 |
| EGARCH | 非对称（杠杆效应） | 下跌波动率>上涨波动率 |
| GJR-GARCH | 另一种非对称形式 | 同EGARCH，更易解释 |
| FIGARCH | 长记忆 | 波动率聚集持续很长时间 |

**A股GARCH特征**：
- α 通常 0.05-0.15
- β 通常 0.80-0.90
- 明显杠杆效应（EGARCH拟合更好）
- 波动率聚集持续性强

### 回归诊断

#### 诊断检查清单

```
□ 1. 线性性：残差vs拟合值无明显模式
□ 2. 正态性：残差QQ图接近直线，Jarque-Bera p>0.05
□ 3. 异方差性：White/BP检验 p>0.05，或使用HAC标准误
□ 4. 自相关：DW≈2，Ljung-Box p>0.05
□ 5. 多重共线性：VIF<5
□ 6. 异常值：Cook's D < 4/n
```

**金融数据几乎总是异方差的 → 默认使用HAC标准误**

### Bootstrap 方法

#### 量化投资中的Bootstrap应用

| 场景 | 方法 | 目的 |
|------|------|------|
| Sharpe比率置信区间 | Bootstrap收益序列 | 判断Sharpe是否显著>0 |
| 因子收益检验 | Bootstrap因子值 | 因子溢价是否稳健 |
| 最大回撤分布 | Bootstrap净值路径 | 最大回撤的概率分布 |
| 策略比较 | 配对Bootstrap | 策略A是否显著优于B |

### 假设检验框架

#### 常用检验速查

| 检验目标 | 检验方法 | 原假设 |
|---------|---------|--------|
| 均值=0 | t检验 | μ=0 |
| 两均值相等 | 独立t检验 | μ1=μ2 |
| 正态性 | Jarque-Bera | 正态分布 |
| 平稳性 | ADF | 有单位根（非平稳） |
| 自相关 | Ljung-Box | 无自相关 |
| 异方差 | White/BP | 同方差 |
| 协整 | Engle-Granger | 不协整 |

#### 多重检验问题

```
问题：检验100个因子，用p<0.05筛选 → 预期5个假阳性

校正方法：
1. Bonferroni: p_adj = p × n_tests（最保守）
2. Holm-Bonferroni: 逐步校正（较保守）
3. Benjamini-Hochberg (FDR): 控制错误发现率（推荐）
```

## 输出格式

```markdown
## 统计检验报告

### 平稳性检验
| 序列 | ADF统计量 | p值 | 结论 |
|------|----------|-----|------|
| 价格 | -1.23 | 0.65 | 非平稳 |
| 收益率 | -15.8 | 0.000 | 平稳 *** |

### 协整检验
| 配对 | 统计量 | p值 | 协整 |
|------|--------|-----|------|
| 600519/000858 | -4.52 | 0.002 | 是 ** |

### GARCH模型
| 参数 | 值 | 含义 |
|------|-----|------|
| α | 0.08 | 冲击效应 |
| β | 0.88 | 波动率持续性 |
| 长期波动率 | 22.5% | 年化 |

### Bootstrap结果
| 指标 | 点估计 | 95%置信区间 | 显著 |
|------|--------|-----------|------|
| Sharpe | 1.25 | [0.62, 1.88] | 是 |
| Alpha(月) | 0.8% | [0.1%, 1.5%] | 是 |
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 本 SKILL.md | 量化统计方法完整指南 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情数据
- `a_stock_index` — A股指数数据
- `us_stock_equity` — 美股行情数据
- `hk_stock_equity` — 港股行情数据
- `macro` — 宏观经济数据

### 内置脚本依赖
```bash
pip install pandas numpy statsmodels scipy arch scikit-learn
```

## 注意事项

1. **金融数据非正态**：几乎所有金融收益序列都是厚尾的，使用假设正态的检验需谨慎
2. **多重检验**：回测多个策略/因子时，多重检验校正（FDR控制）是必须的
3. **样本外验证**：统计显著不保证盈利，仍需样本外检验
4. **协整可能崩溃**：历史协整不保证持续，配对交易需持续监控
5. **GARCH预测期限有限**：波动率预测精度在5-10天后快速下降
6. **小样本注意**：金融数据集看似很大，但独立观测数可能很少（如年度数据）
7. **避免p-hacking**：不要反复调整直到p<0.05，预先定义检验计划
