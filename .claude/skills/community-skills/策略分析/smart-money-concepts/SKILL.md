---
name: smart-money-concepts
description: Smart Money Concepts (ICT) 信号引擎——使用smartmoneyconcepts库实现机构交易学派的BOS、ChoCH、FVG、订单块(OB)分析。当用户询问聪明钱概念、ICT、BOS、ChoCH、FVG、订单块时使用此技能。
category: strategy
license: Apache-2.0
---

# 聪明钱概念 

## 概述

现代机构交易学派（ICT / Inner Circle Trader），核心思想是追踪"聪明钱"（机构资金）的行为：

| 概念 | 英文 | 含义 |
|------|------|------|
| 结构突破 | BOS (Break of Structure) | 趋势延续信号 |
| 性质转变 | ChoCH (Change of Character) | 趋势反转信号 |
| 公允价值缺口 | FVG (Fair Value Gap) | 价格回补目标 |
| 订单块 | Order Blocks | 机构订单集中区域 |
| 流动性 | Liquidity | 止损猎杀目标区域 |

## 初始化

```
task_create(title="SMC聪明钱分析", steps=[
 "获取目标资产OHLCV数据",
 "识别摆动高低点（Swing High/Low）",
 "检测BOS和ChoCH结构信号",
 "识别FVG公允价值缺口",
 "标记订单块区域",
 "生成综合交易信号"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| A股个股K线数据 | `a_stock_equity(sub_domain="行情数据")` |
| A股指数K线数据 | `a_stock_index(sub_domain="指数行情")` |
| 港股K线数据 | `hk_stock_equity(sub_domain="行情数据")` |
| 美股K线数据 | `us_stock_equity(sub_domain="行情数据")` |
| 技术分析参考 | `open_search` |

### 三层降级路径

1. 首选：标准工具（行情数据）
2. 次选：`open_search`
3. 兜底：`open_search(query="Smart Money Concepts ICT")`

### 批量数据获取

```
parallel: [
 a_stock_equity(sub_domain="行情数据"),
 a_stock_index(sub_domain="指数行情")
]
```

## 核心概念

### 信号逻辑

方向由 ChoCH 确定 + BOS 确认 + FVG 过滤：
- **做多**：看多 ChoCH/BOS + 存在看多 FVG
- **做空**：看空 ChoCH/BOS + 存在看空 FVG
- **观望**：无结构信号或方向冲突

### 关键概念详解

#### BOS（结构突破）
- 价格突破前一个摆动高/低点
- 表示当前趋势延续
- 上升趋势中突破前高 = 看多BOS
- 下降趋势中突破前低 = 看空BOS

#### ChoCH（性质转变）
- 价格突破与当前趋势相反方向的结构
- 表示趋势可能反转
- 上升趋势中跌破前低 = 看空ChoCH
- 下降趋势中突破前高 = 看多ChoCH

#### FVG（公允价值缺口）
- 三根K线中，第一根和第三根之间存在价格缺口
- 市场倾向于回补这些缺口
- 可作为入场区域

#### 订单块（Order Blocks）
- 机构大量下单的区域
- 通常是趋势反转前的最后一根反向K线
- 价格回到订单块区域时可能获得支撑/阻力

### 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| swing_length | 10 | 摆动高低点检测窗口 |
| close_break | True | BOS/ChoCH是否要求收盘价突破 |

## 输出格式

信号约定：`1` = 做多，`-1` = 做空，`0` = 观望

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| `scripts/example_signal_engine.py` | SMC 聪明钱分析引擎示例代码 |
| `references/structure-break.md` | SMC 结构突破 (BOS/ChoCH) 图解说明 |
| `references/order-block-fvg.md` | 订单块 (OB) 与公允价值缺口 (FVG) 说明 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — A股K线数据
- `a_stock_index` — A股指数数据
- `us_stock_equity` / `hk_stock_equity` — 海外市场数据

### 内置脚本依赖
```bash
pip install smartmoneyconcepts pandas numpy requests
```

## 注意事项

1. SMC是主观性较强的分析方法，不同交易者对结构的判断可能不同
2. `swing_length` 参数对信号敏感度影响大，需根据时间框架调整
3. 建议结合成交量分析验证订单块的有效性
4. FVG回补不是100%确定的，需设置止损
5. 多时间框架分析（如日线确定方向，小时线找入场）效果更好
