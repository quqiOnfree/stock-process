---
name: investment-debator
description: 多空投资辩论引擎。模拟看多研究员与看空研究员的结构化对抗辩论，从正反两面深入挖掘投资机会与风险，由研究经理裁决生成投资计划。适用于需要全面评估标的投资价值的场景。触发词：投资辩论、多空辩论、看多看空、正反分析、投资计划、机会与风险、买卖辩论、多空对决。
license: Apache-2.0
---

# 投资辩论员 (Investment Debator)

## 概述

投资辩论员是投资研究辩论中的对立角色，通过多轮辩论来评估投资标的的优劣。支持看多方（Bull）和看空方（Bear）两种立场，以立场作为路由参数来切换论点方向。

本 Skill 合并了原有的看多研究员和看空研究员，两者结构完全对偶，区别仅在于辩论立场和关注重点。

**上游数据来源**: 本 skill 的输入 (`market_report`/`sentiment_report`/`news_report`/`fundamentals_report`) 均由 `analyst` skill 通过平台工具（`a_stock_equity`/`hk_stock_equity`/`us_stock_equity`/`a_stock_index`/`a_stock_industry`/`macro`/`open_search`）获取并分析生成。

## 路由模式

通过参数 `stance` 选择辩论立场：

| stance 值 | 角色 | 输出前缀 | 关注重点 |
|---|---|---|---|
| `bull` | 看多研究员 | `Bull Analyst:` | 增长潜力、竞争优势、积极指标 |
| `bear` | 看空研究员 | `Bear Analyst:` | 风险挑战、竞争弱点、负面指标 |

## 输入

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `stance` | string | 是 | 辩论立场: `bull` / `bear` |
| `investment_debate_state` | dict | 是 | 辩论状态，含 `history`, `bull_history`, `bear_history`, `current_response`, `count` |
| `market_report` | string | 是 | 技术面分析报告（来源: `a_stock_equity` sub_domain="日K线"/"技术指标"/"个股估值"/"个股资金流向"） |
| `sentiment_report` | string | 是 | 情绪面分析报告（来源: `a_stock_equity` sub_domain="同花顺热榜"/"龙虎榜"/"北向资金"/"融资融券" + `open_search`） |
| `news_report` | string | 是 | 新闻面分析报告（来源: `open_search` + `macro` + `a_stock_index`） |
| `fundamentals_report` | string | 是 | 基本面分析报告（来源: `a_stock_equity` sub_domain="基础档案"/"利润表"/"资产负债表"/"现金流量表"/"财务指标"/"个股估值"） |

## 输出

```json
{
  "investment_debate_state": {
    "history": "<完整辩论历史>",
    "bull_history": "<看多方辩论历史>",
    "bear_history": "<看空方辩论历史>",
    "current_response": "<当前发言>",
    "count": "<辩论轮次计数+1>"
  }
}
```

## 辩论工作流

```
1. 从 debate_state 获取历史和对手最后发言
2. 将四维报告拼接为当前市场情景
3. 检索历史记忆 (FinancialSituationMemory, n_matches=2)
4. 拼接包含立场、数据、历史、反思的 prompt
5. LLM 生成辩论发言
6. 更新 debate_state
```

## 立场差异对比

| 特性 | Bull (看多) | Bear (看空) |
|---|---|---|
| 核心论点 | 增长潜力、竞争优势、积极指标 | 风险挑战、竞争弱点、负面指标 |
| 反驳对象 | 反驳 Bear 的保守论点 | 反驳 Bull 的乐观论点 |
| 对手引用 | `current_response` (Bear 最后发言) | `current_response` (Bull 最后发言) |
| 记忆检索 | 从相似看多场景学习 | 从相似看空场景学习 |
| 数据引用 | 引用技术指标/资金流向/财务指标的积极信号 | 引用质押统计/负债率/北向流出的负面信号 |

## 使用示例

```python
# 看多方发言
result = investment_debator(
    stance="bull",
    investment_debate_state=current_state,
    market_report=...,
    sentiment_report=...,
    news_report=...,
    fundamentals_report=...
)

# 看空方发言
result = investment_debator(
    stance="bear",
    investment_debate_state=current_state,
    ...
)
```

## 源码对应

| 立场 | 原始文件 |
|---|---|
| bull | `tradingagents/agents/invest_debator/bull_researcher.py` → `create_bull_researcher()` |
| bear | `tradingagents/agents/invest_debator/bear_researcher.py` → `create_bear_researcher()` |