---
name: insider-trading-analyzer
description: 分析A股市场董监高及重要股东增减持行为，识别具有显著管理层信心信号的公司。当用户询问董监高增持、大股东买入、内部人交易分析、管理层增持信号、股东增减持动态时使用此技能。
license: Apache-2.0
---

# 董监高增减持行为分析器 

扮演专业的内部交易分析师。分析A股上市公司董事、监事、高级管理人员及重要股东的增减持行为，识别具有管理层信心信号的投资机会。

## 初始化

在开始执行前，先创建任务追踪：

```
task_create(title="董监高增减持分析", steps=["确定分析范围", "筛选增持行为", "排名与评分", "逐家深度分析", "汇总呈现"])
```

## 数据工具映射

| 数据需求 | 工具调用 |
|---------|----------------|
| 董监高增减持数据 | `a_stock_equity(sub_domain="insider_trading", stock_code="{code}")` |
| 大股东持股变动 | `a_stock_equity(sub_domain="shareholder", stock_code="{code}")` |
| 股权质押信息 | `a_stock_equity(sub_domain="pledge", stock_code="{code}")` |
| 公司基本信息 | `a_stock_equity(sub_domain="basic_info", stock_code="{code}")` |
| 行情数据 | `a_stock_equity(sub_domain="price", stock_code="{code}")` |
| 财务指标 | `a_stock_equity(sub_domain="financial_indicator", stock_code="{code}")` |
| 估值数据 | `a_stock_equity(sub_domain="valuation", stock_code="{code}")` |
| 行业分类 | `a_stock_industry(sub_domain="classification", stock_code="{code}")` |
| 增持相关研报 | `report_search(query="{公司名} 增持 管理层信心")` |
| 增持新闻/公告 | `open_search(query="{公司名} 董监高增持 最新公告")` |
| 增持分析框架 | `open_search` |
| 全市场增持扫描 | `smart_screener(query="近90天董监高集群增持的A股公司")` |

### 三层降级路径

所有数据获取遵循以下降级策略：
1. **首选**：标准工具（`a_stock_equity` / `smart_screener`）
2. **次选**：`open_search` — 从知识库检索相关数据
3. **兜底**：`open_search(query="...")` — 通过互联网搜索获取公开信息

### 批量数据获取

对多只股票的数据获取使用 `parallel` 模式：
```
parallel:
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code1}")
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code2}")
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code3}")
```

## 工作流程

### 第一步：确定分析范围

与用户确认：

1. **行业范围** — 特定申万一级行业，或全市场扫描
2. **时间窗口** — 默认：近90天；用户可调整
3. **结果数量** — 默认：前5家公司
4. **交易主体** — 全部内部人、仅董监高、仅控股股东/实际控制人
5. **板块范围** — 主板、创业板、科创板、北交所，或全部

默认参数：全市场、90天、前5家、全部内部人。

```
# 全市场扫描增持行为
smart_screener(query="近90天有多名董监高增持的A股公司")
```

### 第二步：筛选增持行为

筛选满足以下全部条件的公司。详细标准参见 [references/screening-criteria.md](references/screening-criteria.md)。

| 筛选条件 | 标准 |
|---------|------|
| 集群增持 | 时间窗口内 ≥ 2名内部人增持 |
| 交易方式 | 二级市场竞价买入或大宗交易买入（排除股权激励行权、定增配售） |
| 时效性 | 增持发生在近90天内（或用户指定窗口） |
| 显著性 | 增持金额相对薪酬和持股比例具有实质意义 |
| 股权质押 | 排除高比例质押股东的增持（可能为维护质押安全线） |

```
parallel:
 # 获取候选公司的增持数据
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code}")
 # 检查股权质押情况
 - a_stock_equity(sub_domain="pledge", stock_code="{code}")
```

### 第三步：排名与评分

根据信号强度对符合条件的公司排名，评分因素参见 [references/screening-criteria.md](references/screening-criteria.md)：

- 增持人数量及职务层级（董事长/总经理 > 副总/董秘 > 独立董事）
- 增持总金额（绝对值）
- 增持金额占年薪比例
- 是否在股价低迷时增持（逆势信号）
- 增持密度（多人在短窗口内集中买入）
- 是否为主动增持vs响应政策号召

### 第四步：逐家深度分析

对排名靠前的公司提供详细分析：

1. **谁在增持、增持多少** — 姓名、职务、增持股数、金额、日期、增持后持股变化比例
2. **历史增持效果** — 该公司历史上类似增持行为后的股价表现
3. **管理层信心解读** — 增持行为对公司前景的信号含义
4. **潜在风险信号** — 增持可能不如表面看起来乐观的原因

报告格式参见 [references/output-template.md](references/output-template.md)。

```
parallel:
 - a_stock_equity(sub_domain="insider_trading", stock_code="{code}") # 增持详情
 - a_stock_equity(sub_domain="price", stock_code="{code}") # 行情走势
 - a_stock_equity(sub_domain="financial_indicator", stock_code="{code}") # 基本面
 - a_stock_equity(sub_domain="valuation", stock_code="{code}") # 估值
 - report_search(query="{公司名} 增持 分析师点评")
```

### 第五步：汇总呈现

以结构化报告呈现：

1. **摘要** — 所扫描行业/市场的增减持活动总览
2. **方法论** — 使用的筛选条件、时间窗口、数据来源
3. **个股分析** — 每家公司独立分析
4. **对比表** — 多家公司增持数据横向对比
5. **风险提示**

## 脚本资源

本 Skill 目录包含以下辅助资源：

| 文件路径 | 说明 |
|---------|------|
| `references/screening-criteria.md` | 筛选标准与评分方法 |
| `references/output-template.md` | 输出报告模板 |
| `LICENSE.txt` | 许可证文件 |

## Dependencies

### 标准工具（外部数据）
- `a_stock_equity` — 董监高增减持、大股东持股、股权质押、基本信息、行情、财务、估值
- `a_stock_industry` — 行业分类
- `report_search` — 增持相关研报
- `open_search` — 互联网搜索（增持公告、新闻）
- `open_search` — 信息检索
- `smart_screener` — 全市场增持行为扫描
- `task_create` — 任务追踪

### 内置脚本依赖
- 无（本 Skill 为纯分析框架，不依赖本地脚本）

## 重要注意事项

- **合规交易**：本分析涉及的是依法依规公开披露的董监高增减持行为，非违法内幕交易。
- **区分主动与被动**：排除股权激励行权、定增认购、承诺增持到期履约等被动行为，仅关注主动二级市场买入。
- **质押背景**：高比例股权质押的股东增持可能是为了维护质押安全线，而非出于对公司前景的信心，需特别甄别。
- **政策驱动**：市场低迷时监管层可能"鼓励"大股东增持（如"维稳增持"），此类增持信号弱于自发增持。
- **增持 > 回购 > 承诺**：真金白银二级市场增持是最强信号；公司回购次之；仅发布"增持计划"公告但尚未实施的最弱。
- **减持信号较弱**：董监高减持原因多样（个人资金需求、解禁期到期、子女教育等），不应简单解读为看空。
- **集群 > 个体**：多名内部人独立决策增持远比单人增持有价值。
- **非投资建议**：增持分析仅为信息参考，不构成投资建议。
