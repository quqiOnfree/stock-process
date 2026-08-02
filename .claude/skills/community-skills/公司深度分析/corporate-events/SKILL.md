---
name: corporate-events
description: 公司事件驱动分析：并购套利价差计算、大股东增减持信号、股权激励解读、定增配股影响评估、A股ST/退市预警。当用户询问并购重组、增减持、股权激励、定增、ST退市时使用此技能。
category: flow
license: Apache-2.0
---

# 公司事件驱动分析 

## 概述

通过公司层面的重大事件构建事件驱动交易策略。核心逻辑：事件公告包含增量信息，市场消化需要时间，事件前后存在系统性超额收益。

## 初始化

```
task_create(title="事件驱动分析", steps=["事件识别", "获取事件数据", "信号评估", "策略建议", "风险提示"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 大股东增减持 | `a_stock_equity(sub_domain="insider_trading", stock_code="{code}")` |
| 股东信息 | `a_stock_equity(sub_domain="shareholder", stock_code="{code}")` |
| 公司公告 | `a_stock_equity(sub_domain="announcement", stock_code="{code}")` |
| 回购信息 | `a_stock_equity(sub_domain="buyback", stock_code="{code}")` |
| 股权质押 | `a_stock_equity(sub_domain="pledge", stock_code="{code}")` |
| 分红信息 | `a_stock_equity(sub_domain="dividend", stock_code="{code}")` |
| 个股行情 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 基本信息（市值等） | `a_stock_equity(sub_domain="basic_info", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 并购重组新闻 | `open_search(query="{company} 并购重组 最新进展")` |
| 事件驱动研报 | `report_search(query="事件驱动 增减持 股权激励 A股")` |
| ST/退市预警 | `smart_screener(query="最近一季度亏损 营收下滑超30%")` |

### 三层降级路径

1. **首选**：标准工具（`a_stock_equity` 多个 sub_domain）
2. **次选**：`open_search` — 知识库检索公告/纪要
3. **兜底**：`open_search(query="...")` — 互联网搜索最新事件

### 批量数据获取

```
parallel:
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code}")
 - a_stock_equity(sub_domain="announcement", stock_code="{code}")
 - a_stock_equity(sub_domain="buyback", stock_code="{code}")
 - a_stock_equity(sub_domain="price", stock_code="{code}")
 - a_stock_equity(sub_domain="basic_info", stock_code="{code}")
```

## 核心概念

### 并购套利
A股并购类型：借壳上市、资产注入、吸收合并、要约收购。
价差计算：`并购套利价差 = (要约价 - 当前价) / 当前价`

### 大股东增减持信号
- 强增持信号：控股股东增持>总股本1% → 20日超额+8~12%
- 强减持信号：控股股东计划减持>总股本2% → 20日超额-5~10%

### 股权激励解读
关键要素：行权价折价率、解锁条件挑战性、激励对象构成、股份来源。
A股实证：激励方案公告后60日平均超额收益+6.2%。

### 定增/配股事件
交易节点：预案公告日（关注折价率）→ 发行前（正超额）→ 解禁日（卖压）。

### ST/退市预警
*ST条件：最近一年净利润为负+营收<3亿（主板）/1亿（创业板）。
退市条件：连续20个交易日收盘市值<3亿或股价<1元。

## 事件日历与交易时间窗

```
T-30至T-1（事前窗口）：增持/回购预案→逐步建仓
T（公告日）：利好→集合竞价追入；利空→开盘前挂单卖出
T+1至T+20（事后窗口）：信息逐步消化，超额收益递减
T+N（长期效应）：股权激励解锁期/定增解禁日
```

## 输出格式

```
=== 事件概况 ===
标的: 000001.SZ
事件: 控股股东增持计划公告
日期: 2026-03-25
增持规模: 10-20亿元

=== 信号评估 ===
信号强度: 强
历史参考: 同类事件20日平均超额+8.2%
确定性: 高

=== 策略建议 ===
操作: 公告次日开盘建仓
仓位: 5-8%
持有期: 20-30个交易日
止损: -5%
```

## 脚本资源

| 文件路径 | 说明 |
|---------|------|
| 无 | 本 Skill 仅包含 SKILL.md |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 增减持/公告/回购/质押/分红/行情/基本信息/财务
- `smart_screener` — ST/退市预警筛选
- `report_search` — 事件驱动研报
- `open_search` — 信息检索
- `open_search` — 互联网搜索（并购新闻等）
- `task_create` — 任务追踪

### 内置脚本依赖
- 无

## 注意事项

1. **信息时效性**：A股公告在交易所官网首发，第三方平台有延迟
2. **内幕交易风险**：事件公告前的异常量价可能是内幕交易
3. **事件聚集效应**：同一标的多个事件叠加时信号增强
4. **注册制影响**：借壳上市价值下降，壳资源套利空间收缩
5. **仓位控制**：单一事件驱动策略仓位不超过10%
