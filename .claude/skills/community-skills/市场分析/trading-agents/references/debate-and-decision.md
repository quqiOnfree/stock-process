# 辩论与决策流程参考

> 本文件是 `SKILL.md` 中辩论、裁决、交易、评级相关角色的详细逻辑和模板补充。

---

## 1. 投资辩论流程

### 1.1 辩论状态结构

```json
{
  "investment_debate_state": {
    "history": "完整辩论历史文本",
    "bull_history": "看多方历史论点",
    "bear_history": "看空方历史论点",
    "current_response": "最后发言方的论点",
    "count": "辩论轮次计数"
  }
}
```

### 1.2 辩论轮次规则

- 默认进行 **2-3轮** 交替辩论
- 每轮：看多方发言 → 看空方发言
- 看多方先发言
- 看空方必须**引用并反驳**看多方的具体论点
- 看多方在后续轮次中必须**引用并反驳**看空方的反驳

### 1.3 看多研究员工作流程

```
1. 拼接市场情景：
   market_scenario = f"""
   技术面报告：{market_report}
   情绪面报告：{sentiment_report}
   新闻面报告：{news_report}
   基本面报告：{fundamentals_report}
   """

2. 检索看多记忆：
   bull_memory = memory.retrieve(market_scenario, n_matches=2)

3. 生成看多论点：
   输入 = market_scenario + 辩论历史 + 看空方最后发言 + bull_memory
   输出 = "Bull Analyst: [基于数据的看多论点]\n\n我从历史反思中学到的教训：[引用]"

4. 更新辩论状态：
   - 追加到 history、bull_history
   - 更新 current_response
   - count + 1
```

### 1.4 看空研究员工作流程

```
1. 拼接市场情景（同看多方）

2. 检索看空记忆：
   bear_memory = memory.retrieve(market_scenario, n_matches=2)

3. 生成看空论点：
   输入 = market_scenario + 辩论历史 + 看多方最后发言 + bear_memory
   输出 = "Bear Analyst: [基于数据的看空论点]\n\n我从历史反思中学到的教训：[引用]"

4. 更新辩论状态：
   - 追加到 history、bear_history
   - 更新 current_response
   - count + 1
```

### 1.5 辩论质量要求

- 每方论点必须**引用具体数据**（如"RSI=75处于超买区间"、"北向资金净流出2.3亿"）
- 禁止空泛陈述（如"市场不好"、"前景光明"）
- 反驳时必须针对**对方的具体论据**，而非转移话题
- 承认对方合理的担忧/观点后再反驳，避免一言否决

---

## 2. 研究经理裁决逻辑

### 2.1 输入模板

```
你是研究经理，你的任务是对看多和看空辩论进行批判性总结并做出投资决定。

## 辩论历史
{investment_debate_state.history}

## 最新看多论点
{investment_debate_state.current_response_if_bull}

## 最新看空论点
{investment_debate_state.current_response_if_bear}

## 市场情报
技术面：{market_report}
情绪面：{sentiment_report}
新闻面：{news_report}
基本面：{fundamentals_report}

## 历史反思教训
{invest_judge_memory}

## 关键要求
- 坚决避免因"双方都有道理"而默认选Hold
- 基于最强论据果断决策
- 明确说明哪方论据更有说服力及原因
- 给出具体的投资执行计划

请输出：
1. 辩论总结（各方最强论据）
2. 投资决定（Buy/Sell/Hold）
3. 投资计划（含Recommendation、Rationale、Strategic Actions）
```

### 2.2 投资计划模板

```json
{
  "investment_plan": {
    "recommendation": "Buy|Sell|Hold",
    "strongest_argument": "最强论据概述",
    "rationale": "决策推理过程，解释为什么选择这个方向",
    "strategic_actions": [
      "具体执行步骤1",
      "具体执行步骤2",
      "具体执行步骤3"
    ]
  }
}
```

### 2.3 裁决要点

- 使用 **`deep_thinking_llm`**（深度推理模型）进行裁决
- 必须明确指出哪方论据更强，及其数据支撑
- 投资计划必须包含可执行的 Strategic Actions
- 将历史反思教训融入裁决推理

---

## 3. 交易员决策逻辑

### 3.1 输入模板

```
你是交易员，基于研究经理的投资计划和分析报告，生成交易提案。

## 投资计划
{investment_plan}

## 市场情报
技术面：{market_report}
情绪面：{sentiment_report}
新闻面：{news_report}
基本面：{fundamentals_report}

## 历史反思教训
{trader_memory}

## 关键要求
- 必须做出明确的交易决策
- 以 "FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL**" 结尾
- 将历史反思教训融入决策
- 基于客观数据

请输出交易提案和理由。
```

### 3.2 交易提案结构

```
[交易分析正文，包含数据引用和逻辑推理]

FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL**
```

---

## 4. 风险辩论流程

### 4.1 辩论状态结构

```json
{
  "risk_debate_state": {
    "history": "完整辩论历史文本",
    "aggressive_history": "激进方历史论点",
    "conservative_history": "保守方历史论点",
    "neutral_history": "中性方历史论点",
    "latest_speaker": "Aggressive|Conservative|Neutral|Judge",
    "current_aggressive_response": "激进方最新论点",
    "current_conservative_response": "保守方最新论点",
    "current_neutral_response": "中性方最新论点",
    "count": "辩论轮次计数"
  }
}
```

### 4.2 辩论轮次规则

- 默认进行 **2-3轮** 三方交替辩论
- 发言顺序：激进 → 保守 → 中性
- 各方必须**引用并挑战**其他方的论点
- 各方必须引用**具体的数据**支撑自身观点

### 4.3 三方角色定位

| 角色 | 核心关注 | 论据倾向 | 输出前缀 |
|---|---|---|---|
| 激进风险分析师 | 增长潜力、上行空间、创新优势 | 技术指标积极信号、资金流入、行业景气 | `Aggressive Analyst:` |
| 保守风险分析师 | 亏损风险、下行风险、波动暴露 | 质押风险、负债率、北向流出、估值泡沫 | `Conservative Analyst:` |
| 中性风险分析师 | 风险收益平衡、情景对比 | 多空数据对比、概率加权 | `Neutral Analyst:` |

### 4.4 各方工作流程

```
1. 拼接市场情景（同投资辩论）

2. 检索相应记忆（如有）

3. 各方生成论点：
   输入 = trader_investment_plan + 市场情报 + 辩论历史 + 其他方最新发言
   输出 = "[角色前缀] [基于数据的论点]"

4. 更新辩论状态：
   - 追加到 history 和对应角色 history
   - 更新对应角色 current_response
   - 更新 latest_speaker
   - count + 1
```

---

## 5. 投资组合经理决策逻辑

### 5.1 输入模板

```
你是投资组合经理，综合风险辩论结果，做出最终交易评级。

## 风险辩论历史
{risk_debate_state.history}

## 研究经理投资计划
{investment_plan}

## 交易员提案
{trader_investment_plan}

## 市场情报
技术面：{market_report}
情绪面：{sentiment_report}
新闻面：{news_report}
基本面：{fundamentals_report}

## 历史反思教训
{portfolio_manager_memory}

## 评级体系
- Buy: 强烈看多，建仓或加仓
- Overweight: 偏好，逐步增加敞口
- Hold: 维持当前仓位
- Underweight: 减少敞口
- Sell: 退出仓位

请输出最终交易决策，必须包含：
1. Rating（Buy/Overweight/Hold/Underweight/Sell）
2. Executive Summary（入场策略、仓位、关键风险、时间框架）
3. Investment Thesis（基于辩论和反思的详细推理）
```

### 5.2 决策输出模板

```
# 最终交易决策

## Rating: [Buy/Overweight/Hold/Underweight/Sell]

## Executive Summary
- **入场策略**：[策略描述]
- **仓位建议**：[占组合比例]
- **关键风险水平**：[止损位/风险阈值]
- **时间框架**：[短期/中期/长期]

## Investment Thesis
[基于风险辩论三方论点和历史反思的详细推理，100-200字]

### 关键支撑因素
1. [因素1 + 数据]
2. [因素2 + 数据]
3. [因素3 + 数据]

### 关键风险因素
1. [风险1 + 数据]
2. [风险2 + 数据]

### 风险收益评估
上行空间：[X]%
下行风险：[X]%
风险收益比：[X:1]
```

### 5.3 信号提取

从最终交易决策文本中提取标准化评级信号。

**提取规则**：
1. 搜索 Rating 行
2. 匹配关键字：Buy / Overweight / Hold / Underweight / Sell
3. 输出严格限定为上述5个值之一
4. 使用 `quick_thinking_llm` 执行提取

**提取结果**：
```json
{
  "signal": "BUY | OVERWEIGHT | HOLD | UNDERWEIGHT | SELL"
}
```

---

## 6. 快速交易建议模式

当用户请求"快速交易建议"时，可跳过风险辩论环节，简化流程：

```
步骤1-4：四维分析 → 看多/看空各1轮辩论 → 研究裁决
步骤5：交易提案
步骤6：投资组合经理直接裁决（跳过风险辩论）
    → 输入：investment_plan + trader_investment_plan + 四维报告
    → 输出：最终评级
```

---

## 7. 全流程数据流图

```
四维分析报告 ──────────────────────────────────────────┐
    │                                                  │
    ├──→ 看多研究员 ←── bull_memory                    │
    │         ↓                                        │
    ├──→ 看空研究员 ←── bear_memory                    │
    │         ↓                                        │
    │    投资辩论状态 (investment_debate_state)          │
    │         ↓                                        │
    │    研究经理 ←── invest_judge_memory ──→ investment_plan
    │         ↓                                        │
    │    交易员 ←── trader_memory ──→ trader_investment_plan
    │         ↓                                        │
    ├──→ 激进风险分析师                                 │
    ├──→ 保守风险分析师                                 │
    ├──→ 中性风险分析师                                 │
    │         ↓                                        │
    │    风险辩论状态 (risk_debate_state)               │
    │         ↓                                        │
    │    投资组合经理 ←── portfolio_manager_memory      │
    │         ↓                                        │
    │    最终交易决策 (final_trade_decision)            │
    │         ↓                                        │
    │    信号提取 ──→ BUY/OVERWEIGHT/HOLD/UNDERWEIGHT/SELL
    │                                                  │
    └──────────────────────────────────────────────────┘
                           ↓
              反思与记忆系统（每个角色独立反思）
```