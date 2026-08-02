---
name: elliott-wave
description: 艾略特波浪理论分析——识别推动浪/调整浪结构、波浪计数、斐波那契目标位和波浪失效条件。当用户询问波浪理论、Elliott Wave、推动浪、调整浪、波浪计数时使用此技能。
category: strategy
license: Apache-2.0
---

# 艾略特波浪理论 

## 概述

基于艾略特波浪理论进行市场结构分析，识别5浪推动结构和3浪调整结构，结合斐波那契比率确定目标位和止损位。波浪理论的核心假设：市场以分形方式运动，大浪包含小浪，小浪遵循相同规则。

## 初始化

```
task_create(title="波浪分析", steps=["获取多周期K线", "识别当前波浪结构", "波浪计数验证", "斐波那契目标位", "输出分析"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股日K线 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| A股周K线 | `a_stock_equity(sub_domain="price", stock_code="{code}", period="weekly")` |
| 美股日K线 | `us_stock_equity(sub_domain="price", stock_code="{code}")` |
| 港股日K线 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 指数K线 | `a_stock_equity(sub_domain="index_price", stock_code="{index_code}")` |
| 成交量数据 | 包含在 price sub_domain 返回中 |
| 波浪理论参考 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity(price)` / `us_stock_equity(price)`）
2. **次选**：`open_search` — 知识库检索波浪分析
3. **兜底**：`open_search(query="...")` — 互联网搜索波浪分析

### 批量数据获取（多周期分析）

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code}", period="daily")
 - a_stock_equity(sub_domain="price", stock_code="{code}", period="weekly")
 - a_stock_equity(sub_domain="index_price", stock_code="000001")
```

## 核心概念

### 推动浪规则（5浪结构）
1. **浪2不能回撤超过浪1起点** — 否则计数无效
2. **浪3不能是最短的推动浪** — 通常是最长的
3. **浪4不能进入浪1的价格区域** — 除非是对角三角形
4. **浪1和浪4不重叠** — 基本规则

### 调整浪模式（3浪结构）
| 模式 | 结构 | 特征 |
|------|------|------|
| 锯齿形(Zigzag) | 5-3-5 | 陡峭、快速 |
| 平台形(Flat) | 3-3-5 | 横向整理 |
| 三角形(Triangle) | 3-3-3-3-3 | 收敛/扩散 |
| 复合型 | WXY | 两个或三个简单模式组合 |

### 斐波那契目标位

| 波浪 | 常见比率 | 计算方式 |
|------|---------|---------|
| 浪3 | 1.618×浪1 | 浪1幅度 × 1.618 + 浪2终点 |
| 浪5 | 1.0×浪1 或 0.618×(浪1→浪3) | 等长或黄金比例 |
| 浪A | 1.0×浪5 | 等长回撤 |
| 浪C | 1.0×浪A 或 1.618×浪A | 等长或延伸 |
| 浪2回撤 | 0.5~0.618×浪1 | 黄金分割回撤 |
| 浪4回撤 | 0.382×浪3 | 较浅回撤 |

### 波浪失效条件
- 浪2回撤超过浪1的100% → 计数无效
- 浪3是三浪中最短的 → 计数无效
- 浪4与浪1重叠（非对角三角形） → 计数无效

## 输出格式

```
## 波浪分析 — [标的代码]

### 当前波浪结构
- 大级别: [上升推动浪 / 下降调整浪]
- 当前位置: [第X浪 of 大级别第Y浪]
- 置信度: [高/中/低]

### 波浪计数
- 浪1: [起点] → [终点] (幅度: X%)
- 浪2: [起点] → [终点] (回撤: X%)
- 浪3: [起点] → [终点] (幅度: X%, 浪1的X倍)
- 浪4: [进行中 / 终点] (回撤: X%)
- 浪5: [目标位]

### 斐波那契目标
- 保守目标: [价格] (1.0×浪1)
- 标准目标: [价格] (1.618×浪1)
- 激进目标: [价格] (2.618×浪1)

### 失效条件
- 计数失效价位: [价格]
- 替代计数: [描述]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `scripts/example_signal_engine.py` | 波浪分析信号引擎示例代码 |
| `references/fibonacci-ratio.md` | 波浪间斐波那契比率关系 |
| `references/wave-structure.md` | 波浪结构详解 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股行情/指数
- `us_stock_equity` — 美股行情
- `hk_stock_equity` — 港股行情
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- `pandas`
- `numpy`
- `requests`

## 注意事项

- 波浪计数具有主观性，同一走势可能有多种合理计数
- 始终提供替代计数和失效条件
- 需要多周期（日线+周线+月线）交叉验证
- 成交量应在推动浪方向放大，调整浪方向缩小
- 波浪理论在趋势市场效果好，震荡市场计数困难
