---
name: cross-market-strategy
description: 编写跨市场组合（A股+港股+美股+期货+外汇等）的signal_engine.py，处理日历对齐、共享资金和市场规则。当用户需要跨市场回测策略时使用此技能。
category: strategy
license: Apache-2.0
---

# 跨市场策略 

## 适用场景

当用户请求包含**不同市场**标的的回测时使用——如 `["000001.SZ", "700.HK"]` 或 `["AAPL.US", "600519.SH"]`。

## 初始化

```
task_create(title="跨市场策略构建", steps=["识别市场类型", "获取各市场数据", "设置市场参数", "波动率调整权重", "生成信号", "输出配置"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股行情 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 港股行情 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 美股行情 | `us_stock_equity(sub_domain="price", stock_code="{code}")` |
| 期货行情 | `futures(sub_domain="quote", contract_code="{code}")` |
| 外汇行情 | `forex(sub_domain="exchange_rate", pair="{pair}")` |
| A股指数 | `a_stock_index(sub_domain="index_quote", index_code="{code}")` |
| 宏观数据 | `macro(sub_domain="interest_rate")` |

### 三层降级路径

1. **首选**：标准工具（按市场类型路由）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="000001.SZ")
 - hk_stock_equity(sub_domain="price", stock_code="700.HK")
 - us_stock_equity(sub_domain="price", stock_code="AAPL.US")
 - forex(sub_domain="exchange_rate", pair="USD/CNY")
```

## 关键概念

### 1. 市场分类与参数表

不同市场动态差异很大，使用相同参数效果差。

| 参数 | A股 | 港股 | 美股 | 外汇 |
|------|-----|------|------|------|
| MA快线 | 5 | 10 | 10 | 10 |
| MA慢线 | 20 | 30 | 50 | 30 |
| RSI周期 | 14 | 14 | 14 | 14 |
| 波动率回看 | 20 | 20 | 20 | 20 |
| 典型日波动 | 1-2% | 1-2% | 1-2% | 0.3-0.8% |

### 2. 波动率调整权重（关键）

不同市场波动率差异大，不做波动率调整会导致高波动资产吃掉全部风险预算。

```python
def _vol_adjust(self, signals, data_map):
 vols = {}
 for code, df in data_map.items():
 ret = df["close"].pct_change().dropna()
 vols[code] = ret.rolling(20).std().iloc[-1]
 inv_vols = {c: 1.0 / (v + 1e-10) for c, v in vols.items()}
 total_inv = sum(inv_vols.values())
 adjusted = {}
 for code, sig in signals.items():
 weight = inv_vols[code] / total_inv * len(signals)
 adjusted[code] = (sig * weight).clip(-1.0, 1.0)
 return adjusted
```

### 3. 跨市场信号模式

1. **动量溢出**：港股动量作为A股科技板块的叠加信号
2. **风险开关**：美元/人民币汇率 + VIX代理 → 降低股票仓位
3. **对冲**：做多A股 + 做空港股对冲系统性风险
4. **相关性状态**：滚动相关性>0.6时降至单市场暴露；<0.2时最大化分散

### 4. 市场检测规则

| 模式 | 市场 |
|------|------|
| `000001.SZ`, `600519.SH` | A股 |
| `700.HK`, `9988.HK` | 港股 |
| `AAPL.US`, `MSFT.US` | 美股 |
| `IF2406.CFFEX` | 中国期货 |
| `EUR/USD` | 外汇 |

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `example_signal_engine.py` | 完整跨市场策略示例代码 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情
- `hk_stock_equity` — 港股行情
- `us_stock_equity` — 美股行情
- `futures` — 期货行情
- `forex` — 外汇行情
- `a_stock_index` — A股指数
- `macro` — 宏观数据
- `task_create` — 任务追踪

### 内置脚本依赖
- `example_signal_engine.py` — 跨市场策略示例

## 注意事项

- A股T+1交易制度，港美股T+0
- 跨市场日历对齐需处理假日错位
- 波动率调整是跨市场策略的核心，不可省略
- 汇率波动会影响跨市场收益计算
