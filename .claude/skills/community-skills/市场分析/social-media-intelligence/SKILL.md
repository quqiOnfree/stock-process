---
name: social-media-intelligence
description: 社交媒体情报——从Twitter/X、Telegram、Discord、Reddit提取金融信号，用于情绪驱动的交易策略。当用户询问社交媒体情绪、舆情分析、Twitter情绪、Reddit WSB时使用此技能。
category: tool
license: Apache-2.0
---

# 社交媒体情报 

## 概述

整合Twitter/X、Telegram、Discord、Reddit四大社交平台的金融情报采集方法和量化应用。将社交媒体讨论转化为可量化的情绪因子，用于辅助投资决策。

## 初始化

```
task_create(title="社交媒体情报分析", steps=[
 "确定目标资产和监控平台",
 "采集社交媒体数据",
 "执行情绪量化分析",
 "计算讨论热度指标",
 "构建情绪因子并检验",
 "生成情报分析报告"
])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 中文社交媒体舆情（雪球/股吧） | `open_search(query="雪球 {股票} 讨论热度")` |
| 英文社交媒体舆情（Twitter/Reddit） | `open_search(query="Twitter {ticker} sentiment")` |
| 加密社区情绪 | `open_search(query="crypto sentiment {token}")` |
| A股个股行情（用于因子检验） | `a_stock_equity(sub_domain="行情数据")` |
| 美股个股行情 | `us_stock_equity(sub_domain="行情数据")` |
| 研报中的情绪分析 | `report_search(query="市场情绪分析 舆情")` |
| 知识库参考 | `open_search` |

### 三层降级路径

1. 首选：标准工具（行情数据用于因子检验）
2. 次选：`open_search`
3. 兜底：`open_search(query="...")` ← **社交媒体数据主要使用此路径**

### 批量数据获取

```
parallel: [
 open_search(query="雪球 目标股票 讨论"),
 open_search(query="Twitter $TICKER sentiment"),
 a_stock_equity(sub_domain="行情数据"),
 report_search(query="市场情绪 舆情分析")
]
```

## 核心概念

### 四大金融社交平台

#### Twitter/X — FinTwit 生态

| 角色类型 | 信号价值 |
|---------|---------|
| 卖方分析师 | 中等，略滞后 |
| 基金经理 | 高，但混有主观 |
| 宏观评论员 | 高，情绪晴雨表 |
| 加密KOL | 波动大，操纵风险高 |
| 散户噪音 | 极端时有反向信号价值 |

#### Telegram — 加密情报核心场所

| 频道类型 | 使用方式 |
|---------|---------|
| 信号频道 | 作为情绪温度计，不盲目跟单 |
| 研究推送 | 聚合信息，提取关键数据 |
| 宏观快讯 | 事件驱动信号 |
| 鲸鱼警报 | 资金流信号 |

#### Discord — 量化社区与项目生态

- 社区活跃度直接反映项目健康度
- 开发者频道显示实际开发进度
- 治理参与度反映持币者意愿

#### Reddit — 散户情绪晴雨表

| 子版块 | 主要信号 |
|--------|---------|
| r/wallstreetbets | Meme股热度、异常期权讨论 |
| r/investing | 长期情绪、ETF流向 |
| r/cryptocurrency | BTC/ETH周期情绪 |

### 情绪量化方法

#### 文本情绪评分

| 方法 | 适用场景 | 特点 |
|------|---------|------|
| VADER | 实时Twitter/Reddit批处理 | 低延迟，无需GPU |
| FinBERT | 财报相关文本 | 金融术语理解强 |
| LLM | Telegram研究摘要 | 长文本和复杂语义 |

#### 讨论热度指标

- `msg_count`：原始消息量，衡量绝对关注度
- `unique_authors`：独立用户数，减少机器人干扰
- `buzz_zscore > 2.0`：异常热度，触发警报
- `topic_freq`：相对热度，控制市场整体情绪放大

#### 恐贪指数构建

```
恐贪指数 = 0.6 × 情绪百分位排名 + 0.4 × 热度百分位排名

| 区间 | 状态 | 交易解读 |
|------|------|---------|
| 0-20 | 极度恐惧 | 反向做多候选 |
| 20-40 | 恐惧 | 观望等待企稳 |
| 40-60 | 中性 | 基本面主导 |
| 60-80 | 贪婪 | 考虑减仓 |
| 80-100 | 极度贪婪 | 反向做空候选 |
```

### 情绪因子构建

#### IC/ICIR 检验

| 指标 | 弱 | 有用 | 强 |
|------|-----|------|-----|
| |IC| | < 0.03 | 0.03-0.08 | > 0.08 |
| ICIR | < 0.3 | 0.3-0.8 | > 0.8 |
| IC正率 | < 50% | 50-60% | > 60% |

#### 跨平台情绪聚合权重

```python
PLATFORM_WEIGHTS = {
 "twitter_institutional": 0.35,
 "twitter_kol": 0.20,
 "telegram_signal": 0.15,
 "telegram_research": 0.15,
 "discord_community": 0.10,
 "reddit_wsb": 0.05,
}
```

### 散户 vs 机构情绪

- 机构情绪权重 > KOL > 散户
- 散户极端情绪有反向信号价值
- 机器人/新账号需过滤（账龄<30天且发帖>1000 → 机器人风险）

## 输出格式

```markdown
## 社交媒体情报分析 — [资产]

### 跨平台情绪概览
| 平台 | 情绪得分 | 热度 | 信号 |
|------|---------|------|------|
| Twitter(机构) | +0.35 | 正常 | 偏多 |
| Twitter(KOL) | +0.20 | 偏高 | 偏多 |
| Reddit(WSB) | +0.65 | 异常高 | 极度贪婪（反向） |

### 综合情绪: 62/100（贪婪区间）

### 关键发现
- [重要发现1]
- [重要发现2]

### 情绪因子检验
| 指标 | 值 |
|------|-----|
| IC均值 | 0.045 |
| ICIR | 0.52 |
| 结论 | 有用但非主导因子 |

### 操作建议
[基于情绪分析的建议]
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 本 SKILL.md | 社交媒体情报完整指南 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` / `us_stock_equity` — 行情数据（因子检验用）
- `report_search` — 情绪分析研报
- `open_search` — 社交媒体数据采集
- `open_search` — 信息检索

### 内置脚本依赖
```bash
pip install pandas numpy scipy vaderSentiment
# 可选: pip install transformers torch # FinBERT
```

## 注意事项

1. **有限的领先价值**：社交情绪IC通常在0.03-0.06，适合作为辅助因子
2. **操纵风险**：Telegram和Discord加密信号频道存在大量付费信号群和拉盘团伙
3. **语言偏差**：VADER和FinBERT主要针对英文，中文平台（雪球/股吧）需单独适配
4. **API成本控制**：Twitter API基础版每月50万条推文限额
5. **延迟vs质量权衡**：实时采集噪音大，日度聚合信号更干净
6. **因子衰减**：社交情绪因子有效性会随更多参与者利用而衰减，需定期重新检验IC
