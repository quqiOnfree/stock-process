---
name: ichimoku
description: 一目均衡表（Ichimoku Kinko Hyo）五线系统信号引擎——转换线/基准线交叉、云层位置判断和迟行线确认。纯pandas实现的日本技术分析框架。当用户询问一目均衡表、Ichimoku、云图、转换线、基准线时使用此技能。
category: strategy
license: Apache-2.0
---

# 一目均衡表 

## 概述

独立的日本技术分析框架，使用五线系统和云层提供完整的趋势评估结构：

| 线 | 日文名 | 计算 | 含义 |
|----|--------|------|------|
| 转换线 | Tenkan-sen | (9H+9L)/2 | 短期趋势 |
| 基准线 | Kijun-sen | (26H+26L)/2 | 中期趋势 |
| 先行带A | Senkou Span A | (Tenkan+Kijun)/2 前移26期 | 云层上边界 |
| 先行带B | Senkou Span B | (52H+52L)/2 前移26期 | 云层下边界 |
| 迟行线 | Chikou Span | 收盘价后移26期 | 趋势确认 |

## 初始化

```
task_create(title="一目均衡表分析", steps=["获取K线数据", "计算五线", "信号判断", "输出分析"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股日K线 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 美股日K线 | `us_stock_equity(sub_domain="price", stock_code="{ticker}")` |
| 港股日K线 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 期货K线 | `futures(sub_domain="price", product_code="{code}")` |
| 外汇K线 | `forex(sub_domain="price", currency_pair="{pair}")` |

### 三层降级路径

1. **首选**：标准工具（多市场 `price` sub_domain）
2. **次选**：`open_search` — 知识库检索
3. **兜底**：`open_search(query="...")` — 互联网搜索

## 信号逻辑

信号仅在TK交叉事件时触发，配合三重过滤：
- **强买入**：看涨TK交叉 + 价格在云层上方 + 看涨云（A > B）
- **强卖出**：看跌TK交叉 + 价格在云层下方 + 看跌云（A < B）
- 其他情况 → 观望

预热需要78根K线（52+26）。

## 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| tenkan_period | 9 | 转换线周期 |
| kijun_period | 26 | 基准线周期 |
| senkou_b_period | 52 | 先行带B周期 |
| displacement | 26 | 前移/后移周期 |

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `scripts/example_signal_engine.py` | 一目均衡表信号引擎示例代码 |
| `references/lines-calc.md` | 五线计算公式及说明 |
| `references/signal-system.md` | 信号系统与三重过滤原则 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情
- `us_stock_equity` — 美股行情
- `hk_stock_equity` — 港股行情
- `futures` — 期货行情
- `forex` — 外汇行情
- `task_create` — 任务追踪

### 内置脚本依赖
- pandas, numpy（计算五线系统）

## 信号约定

- `1` = 做多, `-1` = 做空, `0` = 观望

## 注意事项

- 一目均衡表参数（9/26/52）源自日本股市（每周6天交易），现代市场可考虑调整为7/22/44
- 云层提供动态支撑/阻力，比固定均线更灵活
- 迟行线是最容易被忽略但最有价值的确认信号
- 在震荡市场中信号频繁且胜率下降
