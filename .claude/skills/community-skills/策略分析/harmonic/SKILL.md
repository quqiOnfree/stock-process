---
name: harmonic
description: 谐波形态交易——Gartley/Butterfly/Bat/Crab/Shark/Cypher等谐波形态识别、斐波那契验证和PRZ交易策略。当用户询问谐波形态、Gartley、蝴蝶形态、蝙蝠形态、螃蟹形态、PRZ时使用此技能。
category: strategy
license: Apache-2.0
---

# 谐波形态交易 

## 概述

基于谐波形态理论（Harmonic Pattern Trading）识别市场中的特定价格结构，利用精确的斐波那契比率关系确定潜在反转区域（PRZ），构建高胜率交易策略。

## 初始化

```
task_create(title="谐波形态分析", steps=["获取K线数据", "识别XABCD结构", "斐波那契比率验证", "确定PRZ区域", "交易方案设计", "输出分析"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股日K线 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| A股分钟K线 | `a_stock_equity(sub_domain="minute", stock_code="{code}")` |
| 美股K线 | `us_stock_equity(sub_domain="price", stock_code="{ticker}")` |
| 港股K线 | `hk_stock_equity(sub_domain="price", stock_code="{code}")` |
| 期货K线 | `futures(sub_domain="price", product_code="{code}")` |
| 外汇K线 | `forex(sub_domain="price", currency_pair="{pair}")` |
| 成交量 | 包含在 price sub_domain 返回中 |
| 谐波形态参考 | `open_search` |

### 三层降级路径

1. **首选**：标准工具（多市场 price sub_domain）
2. **次选**：`open_search` — 知识库检索谐波分析
3. **兜底**：`open_search(query="...")` — 互联网搜索谐波形态

### 批量数据获取（多周期分析）

```
parallel:
 - a_stock_equity(sub_domain="price", stock_code="{code}", period="daily")
 - a_stock_equity(sub_domain="price", stock_code="{code}", period="weekly")
 - a_stock_equity(sub_domain="minute", stock_code="{code}")
```

## 核心概念

### 六大谐波形态

**1. Gartley（伽利形态）**
```
看涨 Gartley:
 XA: 上涨推动浪
 AB: 回撤 0.618 of XA
 BC: 回撤 0.382~0.886 of AB
 CD: 延伸 1.272~1.618 of BC
 D点: 回撤 0.786 of XA ← PRZ
```

**2. Butterfly（蝴蝶形态）**
```
看涨 Butterfly:
 AB: 回撤 0.786 of XA
 BC: 回撤 0.382~0.886 of AB
 CD: 延伸 1.618~2.618 of BC
 D点: 延伸 1.272~1.618 of XA ← PRZ
```

**3. Bat（蝙蝠形态）**
```
看涨 Bat:
 AB: 回撤 0.382~0.500 of XA
 BC: 回撤 0.382~0.886 of AB
 CD: 延伸 1.618~2.618 of BC
 D点: 回撤 0.886 of XA ← PRZ
```

**4. Crab（螃蟹形态）**
```
看涨 Crab:
 AB: 回撤 0.382~0.618 of XA
 BC: 回撤 0.382~0.886 of AB
 CD: 延伸 2.618~3.618 of BC
 D点: 延伸 1.618 of XA ← PRZ
```

**5. Shark（鲨鱼形态）**
```
看涨 Shark:
 AB: 延伸 1.13~1.618 of XA
 BC: 延伸 1.618~2.24 of AB
 D点: 回撤 0.886 of XC ← PRZ
```

**6. Cypher（赛弗形态）**
```
看涨 Cypher:
 AB: 回撤 0.382~0.618 of XA
 BC: 延伸 1.272~1.414 of AB
 D点: 回撤 0.786 of XC ← PRZ
```

### PRZ（潜在反转区域）交易规则
```
入场条件:
 1. 价格到达PRZ区域
 2. 出现反转K线形态（锤子线/吞没/十字星）
 3. 成交量放大确认
 4. RSI/MACD背离加分

止损设置:
 - 看涨形态: 止损设在D点下方X点以下
 - 看空形态: 止损设在D点上方X点以上
 - 止损幅度通常为PRZ区域的1.13倍

目标位:
 - T1: 回撤 0.382 of CD
 - T2: 回撤 0.618 of CD
 - T3: 回撤 1.0 of CD (即C点)
 - T4: 延伸 1.272 of CD
```

### 形态验证清单
```
□ XA浪方向明确
□ AB回撤比率在允许范围内
□ BC回撤比率在允许范围内
□ CD延伸比率在允许范围内
□ D点位于PRZ区域
□ 多个斐波那契比率在PRZ区域汇聚
□ 出现反转K线确认
□ 成交量配合
```

## 输出格式

```
## 谐波形态分析 — [标的代码]

### 形态识别
- 形态类型: [Gartley/Butterfly/Bat/Crab/Shark/Cypher]
- 方向: [看涨/看空]
- 时间周期: [日线/4小时/1小时]

### XABCD 关键点位
| 点 | 价格 | 日期 |
|----|------|------|
| X | XX.XX | YYYY-MM-DD |
| A | XX.XX | YYYY-MM-DD |
| B | XX.XX | YYYY-MM-DD |
| C | XX.XX | YYYY-MM-DD |
| D (PRZ) | XX.XX~XX.XX | 预期 |

### 斐波那契验证
| 比率 | 理论值 | 实际值 | 偏差 | 通过 |
|------|--------|--------|------|------|
| AB/XA | 0.618 | 0.XXX | X% | ✓/✗ |
| BC/AB | 0.382~0.886 | 0.XXX | - | ✓/✗ |
| CD/BC | 1.272~1.618 | 0.XXX | - | ✓/✗ |
| AD/XA | 0.786 | 0.XXX | X% | ✓/✗ |

### 交易方案
- 入场: PRZ区域 [XX.XX~XX.XX]
- 止损: [XX.XX] (风险: X%)
- T1: [XX.XX] (收益: X%, 盈亏比: X:1)
- T2: [XX.XX] (收益: X%, 盈亏比: X:1)
- T3: [XX.XX] (收益: X%, 盈亏比: X:1)
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `scripts/example_signal_engine.py` | 谐波分析信号引擎示例代码 |
| `references/prz.md` | PRZ 潜在反转区交易规则 |
| `references/xabcd.md` | 六大经典 XABCD 形态详解 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股日K线/分钟K线
- `us_stock_equity` — 美股K线
- `hk_stock_equity` — 港股K线
- `futures` — 期货K线
- `forex` — 外汇K线
- `open_search` — 信息检索
- `open_search` — 互联网搜索
- `task_create` — 任务追踪

### 内置脚本依赖
- `pandas`
- `numpy`
- `requests`
- `pyharmonics`

## 注意事项

- 谐波形态识别需要精确的高低点判断，不同分析师可能选择不同的关键点
- 斐波那契比率允许一定偏差（通常±5%），过于严格会错过有效形态
- PRZ区域越多斐波那契比率汇聚，反转概率越高
- 需要多周期验证：大周期确定方向，小周期精确入场
- 谐波形态在趋势市场中失败率较高，适合震荡和反转行情
- 严格止损是谐波交易的核心——形态失效必须止损
