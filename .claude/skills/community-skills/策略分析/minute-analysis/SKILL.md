---
name: minute-analysis
description: 分钟级数据分析与回测——获取分钟K线、计算日内指标(VWAP/TWAP/成交量分布)，支持分钟级回测。当用户询问分钟级分析、日内策略、VWAP、TWAP、分钟K线时使用此技能。
category: strategy
license: Apache-2.0
---

# 分钟级数据分析与回测 

## 概述

获取分钟级K线数据并计算日内指标（VWAP、TWAP、成交量分布等）。支持分钟级回测：设置interval参数即可运行日内策略。

## 初始化

```
task_create(title="分钟级分析", steps=["获取分钟K线", "计算日内指标", "信号生成", "输出分析"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股分钟K线 | `a_stock_equity(sub_domain="minute", stock_code="{code}")` |
| A股日K线（对比） | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 美股分钟K线 | `us_stock_equity(sub_domain="minute", stock_code="{ticker}")` |
| 港股分钟K线 | `hk_stock_equity(sub_domain="minute", stock_code="{code}")` |
| 资金流向 | `a_stock_equity(sub_domain="money_flow", stock_code="{code}")` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity(minute)` / `us_stock_equity(minute)`）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

## 指标计算模板

### VWAP（成交量加权平均价）
```python
typical_price = (high + low + close) / 3
vwap = cumsum(typical_price × volume) / cumsum(volume)
```

### TWAP（时间加权平均价）
```python
twap = close.expanding().mean()
```

### 成交量分布
```python
vol_pct = volume / total_volume × 100
hourly_vol = resample("1h").sum()
```

## 支持的数据源和周期

| 数据源 | 支持周期 | 说明 |
|--------|---------|------|
| A股 | 1m/5m/15m/30m/1H | A股分钟数据 |
| 美股 | 1m/5m/15m/30m/1H | 美股分钟数据 |
| 港股 | 1m/5m/15m/30m/1H | 港股分钟数据 |

## 参数

| 参数 | 说明 |
|------|------|
| stock_code | 标的代码 |
| interval | K线周期: 1m/5m/15m/30m/1H |
| limit | 获取记录数 |

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `scripts/example_signal_engine.py` | 分钟级分析与 VWAP 计算示例代码 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股分钟K线/日K线/资金流
- `us_stock_equity` — 美股分钟K线
- `hk_stock_equity` — 港股分钟K线
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy（指标计算）

## 注意事项

- 分钟级数据量大，建议限制时间范围：1m不超过7天，5m不超过30天，1H不超过1年
- 分钟策略交易成本应设置更低（如0.05%而非0.1%），因为日内交易频繁
- 时间戳需注意时区转换
- A股分钟数据可能不完整，需用日级数据估算补充
