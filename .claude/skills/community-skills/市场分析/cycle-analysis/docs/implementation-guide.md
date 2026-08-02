# 指标计算实现指南

## 目录

1. [数据获取（工具链）](#1-数据获取 工具链)
2. [周期指标计算](#2-周期指标计算)
3. [风险指标计算](#3-风险指标计算)
4. [估值指标计算](#4-估值指标计算)
5. [投资决策指标](#5-投资决策指标)

---

## 1. 数据获取（工具链）

### 1.1 指数数据获取

**工具**：`a_stock_index`

| 数据类型 | sub_domain | 参数示例 |
|---------|-----------|---------|
| 指数行情 | 指数行情 | `symbol="证券公司", limit=5` |
| 指数估值（当前） | 指数估值 | `symbol="证券公司", limit=5` |
| **指数估值（5 年历史）** | **指数估值** | `symbol="证券公司", start_date="20210407", end_date="20260407", limit=300` |
| 指数成分股 | 指数成分股 | `symbol="证券公司", limit=50` |

### 1.2 个股数据获取

**工具**：`a_stock_equity`

| 数据类型 | sub_domain | 参数示例 |
|---------|-----------|---------|
| 个股行情 | 日 K 线 | `symbol="贵州茅台", limit=5` |
| 个股估值（当前） | 估值数据 | `symbol="贵州茅台", limit=5` |
| **个股估值（5 年历史）** | **估值数据** | `symbol="贵州茅台", start_date="20210407", end_date="20260407", limit=300` |
| **财务指标（5 年历史）** | **财务指标** | `symbol="贵州茅台", start_date="20210407", limit=20` |
| **资产负债表** | **资产负债表** | `symbol="贵州茅台", start_date="20210407", limit=20` |
| **利润表** | **利润表** | `symbol="贵州茅台", start_date="20210407", limit=20` |
| **现金流量表** | **现金流量表** | `symbol="贵州茅台", start_date="20210407", limit=20` |

### 1.3 宏观数据获取

**工具**：`macro`

| 数据类型 | sub_domain | 参数示例 |
|---------|-----------|---------|
| 国债收益率 | 货币金融数据 | `limit=10` |
| 市场利率 | SHIBOR/LPR | `limit=10` |

---

## 2. 周期指标计算

### 2.1 周期位置计算

```python
def calculate_cycle_position(price_history: list) -> float:
 """
 计算周期位置 (0-100%)
 
 原理：
 1. 计算当前价格在历史价格序列中的百分位
 2. 使用波动率进行调整
 
 返回：0-100% 的周期位置
 """
 import numpy as np
 
 prices = np.array(price_history)
 current_price = prices[-1]
 
 # 计算百分位
 sorted_prices = np.sort(prices)
 position = np.searchsorted(sorted_prices, current_price) / len(prices) * 100
 
 # 波动率调整
 volatility = np.std(prices) / np.mean(prices)
 adjusted_position = position * (1 - 0.1 * volatility)
 
 return min(max(adjusted_position, 0), 100)
```

### 2.2 ROE 周期位置计算

```python
def calculate_roe_cycle_position(current_roe: float, historical_roe: list) -> float:
 """
 计算 ROE 周期位置 (-100% 到 +100%)
 
 原理：
 - ROE 处于历史高位时，行业可能已景气见顶
 - ROE 处于历史低位时，行业可能处于周期底部
 
 返回：-100% 到 +100% 的周期位置
 """
 import numpy as np
 
 roe_array = np.array(historical_roe)
 roe_mean = np.mean(roe_array)
 roe_std = np.std(roe_array)
 
 # Z-score 标准化
 z_score = (current_roe - roe_mean) / roe_std
 
 # 转换为 -100% 到 +100%
 roe_cycle_position = np.clip(z_score * 30, -100, 100)
 
 return roe_cycle_position
```

---

## 3. 风险指标计算

### 3.1 长期风险水平

```python
def calculate_long_term_risk(price_history: list) -> float:
 """
 计算长期风险水平 (0-1)
 
 原理：
 1. 基于周期位置计算基础风险
 2. 考虑历史最大回撤进行调整
 
 返回：0-1 范围的风险水平
 """
 import numpy as np
 
 prices = np.array(price_history)
 
 # 计算周期位置
 cycle_pos = calculate_cycle_position(prices) / 100
 
 # 计算最大回撤
 peak = prices[0]
 max_drawdown = 0
 for price in prices:
 if price > peak:
 peak = price
 dd = (peak - price) / peak
 if dd > max_drawdown:
 max_drawdown = dd
 
 # 综合风险
 risk = cycle_pos * 0.7 + max_drawdown * 0.3
 
 return min(max(risk, 0), 1)
```

### 3.2 短期风险情绪

```python
def calculate_short_term_sentiment(price_changes: list, window: int = 20) -> float:
 """
 计算短期风险情绪 (0-1)
 
 原理：
 - 当市场过度乐观或悲观时，情绪指标接近极端值
 
 返回：0-1 范围的情绪指标
 """
 import numpy as np
 
 recent_changes = np.array(price_changes[-window:])
 
 if len(recent_changes) < 2:
 return 0.5
 
 avg_change = np.mean(recent_changes)
 volatility = np.std(recent_changes)
 
 # 情绪指标
 sentiment = abs(avg_change) / (abs(avg_change) + volatility)
 
 return min(max(sentiment, 0), 1)
```

---

## 4. 估值指标计算

### 4.1 估值百分位计算

```python
def calculate_valuation_percentile(current_value: float, historical_values: list) -> dict:
 """
 计算估值百分位
 
 返回：
 - percentile: 百分位 (0-100%)
 - status: 状态 (低估/正常/高估)
 """
 values = np.array(historical_values)
 
 # 计算百分位
 percentile = (values < current_value).sum() / len(values) * 100
 
 # 判断状态
 if percentile < 10:
 status = "严重低估"
 elif percentile < 30:
 status = "低估"
 elif percentile < 70:
 status = "正常"
 elif percentile < 90:
 status = "高估"
 else:
 status = "严重高估"
 
 return {'percentile': percentile, 'status': status}
```

### 4.2 综合估值分数（适配公司类型）

```python
def calculate_composite_valuation(
 pb_percentile: float,
 pe_percentile: float,
 ps_percentile: float,
 company_type: str = "default"
) -> float:
 """
 根据公司类型计算综合估值分数
 
 权重配置：
 - 强周期型：PB 40%, PE 15%, PS 25%
 - 弱周期型：PB 20%, PE 45%, PS 15%
 - 成长型：PB 10%, PE 20%, PS 50%
 - 价值型：PB 35%, PE 30%, PS 10%
 """
 weights = {
 'strong_cycle': {'pb': 0.40, 'pe': 0.15, 'ps': 0.25},
 'weak_cycle': {'pb': 0.20, 'pe': 0.45, 'ps': 0.15},
 'growth': {'pb': 0.10, 'pe': 0.20, 'ps': 0.50},
 'value': {'pb': 0.35, 'pe': 0.30, 'ps': 0.10},
 'default': {'pb': 0.30, 'pe': 0.30, 'ps': 0.20}
 }
 
 w = weights.get(company_type, weights['default'])
 
 return (
 w['pb'] * pb_percentile +
 w['pe'] * pe_percentile +
 w['ps'] * ps_percentile
 )
```

---

## 5. 投资决策指标

### 5.1 风险收益比（赔率）

```python
def calculate_risk_return_ratio(
 current_price: float,
 historical_high: float,
 historical_low: float,
 dividend_yield: float = 0
) -> float:
 """
 计算风险收益比
 
 公式：赔率 = 预期收益 / 可能亏损
 
 返回：风险收益比
 """
 if current_price > 0:
 upside = (historical_high - current_price) / current_price
 downside = (current_price - historical_low) / current_price
 else:
 upside = 0
 downside = 0
 
 # 赔率计算
 if downside > 0:
 ratio = upside / downside
 else:
 ratio = upside
 
 # 考虑股息率调整
 ratio = ratio + dividend_yield / 100
 
 return round(ratio, 3)
```

### 5.2 长期投资胜率

```python
def calculate_win_rate(
 cycle_position: float,
 risk_return_ratio: float,
 roe_cycle: float
) -> float:
 """
 计算长期投资胜率
 
 综合考虑周期位置、赔率、ROE 周期
 
 返回：0-100% 的胜率
 """
 # 周期位置贡献 (越低越好)
 cycle_score = 1 - cycle_position / 100
 
 # 赔率贡献 (越高越好)
 risk_return_score = min(risk_return_ratio / 2, 1)
 
 # ROE 周期贡献
 if roe_cycle < -30:
 roe_score = 0.8 # 周期低位加分
 elif roe_cycle > 30:
 roe_score = 0.2 # 周期高位减分
 else:
 roe_score = 0.5 # 周期中段
 
 # 综合得分
 composite_score = (
 cycle_score * 0.4 +
 risk_return_score * 0.3 +
 roe_score * 0.3
 )
 
 return round(composite_score * 100, 2)
```

### 5.3 财务健康度评估

```python
def assess_financial_health(
 goodwill_ratio: float,
 debt_ratio: float,
 debt_structure: float,
 receivable_ratio: float,
 company_type: str = "default"
) -> dict:
 """
 评估财务健康度
 
 根据公司类型调整阈值
 """
 thresholds = {
 'strong_cycle': {'goodwill': 30, 'debt': 75, 'structure': 60, 'receivable': 35},
 'weak_cycle': {'goodwill': 15, 'debt': 60, 'structure': 40, 'receivable': 20},
 'growth': {'goodwill': 40, 'debt': 65, 'structure': 50, 'receivable': 30},
 'value': {'goodwill': 20, 'debt': 70, 'structure': 50, 'receivable': 25},
 'default': {'goodwill': 30, 'debt': 70, 'structure': 50, 'receivable': 30}
 }
 
 t = thresholds.get(company_type, thresholds['default'])
 
 checks = []
 
 # 商誉检查
 checks.append({
 'indicator': '商誉健康度',
 'value': goodwill_ratio,
 'threshold': t['goodwill'],
 'status': '✅' if goodwill_ratio < t['goodwill'] else '🔴'
 })
 
 # 负债检查
 checks.append({
 'indicator': '负债水平',
 'value': debt_ratio,
 'threshold': t['debt'],
 'status': '✅' if debt_ratio < t['debt'] else '🔴'
 })
 
 # 债务结构检查
 checks.append({
 'indicator': '债务结构',
 'value': debt_structure,
 'threshold': t['structure'],
 'status': '✅' if debt_structure < t['structure'] else '🔴'
 })
 
 # 应收账款检查
 checks.append({
 'indicator': '应收账款',
 'value': receivable_ratio,
 'threshold': t['receivable'],
 'status': '✅' if receivable_ratio < t['receivable'] else '🔴'
 })
 
 all_pass = all(c['status'] == '✅' for c in checks)
 overall_status = '✅ 良好' if all_pass else '⚠️ 需关注'
 
 return {'checks': checks, 'overall_status': overall_status}
```

---

## 附录：指标速查表

| 指标类型 | 指标名称 | 取值范围 | 低阈值 | 高阈值 | 说明 |
|---------|---------|---------|-------|-------|------|
| 基础 | 长期投资胜率 | 0-100% | <10% | >90% | 越高越有机会 |
| 风险 | 短期风险情绪 | 0-1 | <0.02 | >0.98 | 接近 0 或 1 时需关注 |
| 风险 | 长期风险水平 | 0-1 | <0.10 | >0.90 | 越低越有机会 |
| 估值 | PB/PE/PS 百分位 | 0-100% | <10% | >90% | 低估值/高估值 |
| 收益 | 风险收益比 | >0 | >1.5 | <1.0 | 越高越优质 |
| 收益 | 股息率 | 0-100% | <1% | >3% | 越高现金回报越好 |
| 收益 | ROE 周期 | -100%-+100% | <-30% | >+30% | 负数偏低周期 |

---

**更新日期**: 2026-04-07
**版本**: 1.0.0
