# 数据平台工具链参考

> 本文件是 `SKILL.md` 中"数据来源"章节的详细参数补充。

---

## 1. 市场自动识别规则

| 输入格式 | 识别市场 | 示例 |
|----------|----------|------|
| 6位数字 + `.SH/.SZ/.BJ` | A股 | `600519.SH`（贵州茅台）、`000001.SZ`（平安银行） |
| 数字/字母 + `.HK` | 港股 | `00700.HK`（腾讯控股） |
| 字母 + `.US` 或纯字母 | 美股 | `AAPL.US` 或 `AAPL`（苹果） |
| 仅公司名（无代码） | 依次尝试 A股→港股→美股 | `贵州茅台` → 先查 `a_stock_equity` |

**代码推断逻辑**：
- 输入纯公司名时，先通过 `a_stock_equity(symbol=公司名, sub_domain="基础档案")` 查询
- 若A股无结果，尝试 `hk_stock_equity`，再尝试 `us_stock_equity`
- 均无结果时返回 "⚠️ 未找到匹配证券代码"

---

## 2. A股工具：`a_stock_equity`

### 调用方式

```
a_stock_equity(symbol: str, sub_domain: str) -> str
```

### sub_domain 参数对照表

| sub_domain | 数据内容 | 主要用途 | 对应分析角色 |
|---|---|---|---|
| `基础档案` | 公司名称、行业、上市日期、总股本、流通股本 | 公司概况 | 基本面 |
| `日K线` | 日期、开盘、收盘、最高、最低、成交量、成交额、涨跌幅 | 价格走势分析 | 技术面 |
| `技术指标` | MA5/10/20/50/200、MACD/MACD Signal/MACD Histogram、RSI、BOLL/BOLL UB/BOLL LB、ATR、VWMA、MFI、KDJ | 技术分析 | 技术面 |
| `个股估值` | PE(TTM)、PE(动态)、PB、PS、总市值、流通市值、换手率 | 估值分析 | 技术面+基本面 |
| `个股资金流向` | 主力净流入、超大单/大单/中单/小单流入流出 | 资金动向 | 技术面+情绪面 |
| `利润表` | 营业收入、营业成本、毛利润、净利润、EPS | 盈利分析 | 基本面 |
| `资产负债表` | 总资产、总负债、净资产、流动资产、流动负债 | 资产质量 | 基本面 |
| `现金流量表` | 经营/投资/筹资现金流、自由现金流 | 现金流健康度 | 基本面 |
| `财务指标` | ROE、ROA、毛利率、净利率、资产负债率、流动比率 | 综合财务评估 | 基本面 |
| `一致预期` | 券商一致预期EPS、营收、净利润预测 | 机构观点 | 基本面 |
| `盈利预测` | 未来1-2年营收/净利润预测增速 | 盈利前景 | 基本面 |
| `十大股东` | 前十大股东名称、持股数、比例、变动 | 股权结构 | 基本面 |
| `分红送配` | 分红方案、每股股利、股利支付率、除权除息日 | 分红回报 | 基本面 |
| `同花顺热榜` | 热度排名、排名变化、上榜原因 | 市场关注度 | 情绪面 |
| `龙虎榜` | 买入/卖出席位、金额、买卖占比 | 游资动向 | 情绪面 |
| `北向资金` | 北向净买入、累计持股、持股变化 | 外资动向 | 情绪面 |
| `融资融券` | 融资余额、融券余额、融资买入/偿还额 | 杠杆情绪 | 情绪面 |
| `涨跌停` | 涨停/跌停价、封单金额、涨停原因 | 异动监测 | 情绪面 |

### 使用示例

```
# 获取贵州茅台日K线
a_stock_equity(symbol="600519.SH", sub_domain="日K线")

# 获取技术指标
a_stock_equity(symbol="600519.SH", sub_domain="技术指标")

# 获取利润表
a_stock_equity(symbol="600519.SH", sub_domain="利润表")
```

---

## 3. A股工具：`a_stock_index`

### 调用方式

```
a_stock_index(sub_domain: str, symbol: str = "") -> str
```

> 注意：部分 sub_domain 需要 symbol 参数（如指数代码），部分不需要。

### sub_domain 参数对照表

| sub_domain | symbol 参数 | 数据内容 | 主要用途 |
|---|---|---|---|
| `指数行情` | 可选，默认主要指数 | 上证/深证/创业板指数点位、涨跌幅 | 大盘判断 |
| `板块涨跌` | 无 | 行业板块涨跌排名 | 板块轮动 |
| `热门板块` | 无 | 当前热门行业板块 | 热点追踪 |
| `指数估值` | 可选 | 指数PE/PB历史分位 | 估值位置 |

---

## 4. A股工具：`a_stock_industry`

### 调用方式

```
a_stock_industry(symbol: str, sub_domain: str) -> str
```

### sub_domain 参数对照表

| sub_domain | symbol 参数 | 数据内容 | 主要用途 |
|---|---|---|---|
| `行业分类` | 股票代码 | 返回申万行业分类和 index_code | 行业归属 |
| `行业行情` | 申万 index_code | 行业涨跌幅、成交额 | 行业走势 |
| `行业估值` | 申万 index_code | 行业PE/PB均值 | 估值对比 |

### 行业估值使用流程

```
1. a_stock_industry(symbol="600519.SH", sub_domain="行业分类")
   → 返回申万行业名和 index_code（如 "801125"）

2. a_stock_industry(symbol="801125", sub_domain="行业估值")
   → 返回行业PE/PB均值，用于与个股估值对比
```

---

## 5. 港股工具：`hk_stock_equity`

### 调用方式

```
hk_stock_equity(symbol: str, sub_domain: str) -> str
```

参数和使用方式与 `a_stock_equity` 基本一致，sub_domain 支持：基础档案、日K线、技术指标、个股估值、利润表、资产负债表、现金流量表、财务指标等。

---

## 6. 美股工具：`us_stock_equity`

### 调用方式

```
us_stock_equity(symbol: str, sub_domain: str) -> str
```

参数和使用方式与 `a_stock_equity` 基本一致，sub_domain 支持：基础档案、日K线、技术指标、个股估值、利润表、资产负债表、现金流量表、财务指标等。

---

## 7. 宏观工具：`macro`

### 调用方式

```
macro(sub_domain: str) -> str
```

### sub_domain 参数对照表

| sub_domain | 数据内容 | 主要用途 |
|---|---|---|
| `GDP` | 国内生产总值及增速 | 宏观经济总量 |
| `CPI` | 居民消费价格指数 | 通胀水平 |
| `PPI` | 工业生产者出厂价格指数 | 工业通胀 |
| `PMI` | 制造业/非制造业采购经理指数 | 经济景气度 |
| `社融` | 社会融资规模 | 信用环境 |
| `M2` | 广义货币供应量 | 流动性 |
| `LPR` | 贷款市场报价利率 | 融资成本 |
| `SHIBOR` | 上海银行间同业拆放利率 | 短期流动性 |
| `外汇储备` | 外汇储备规模 | 外部均衡 |

---

## 8. 智能选股：`smart_screener`

### 调用方式

```
smart_screener(query: str) -> str
```

> 仅支持A股市场。

### 使用示例

```
# 筛选低估值高ROE股票
smart_screener(query="PE小于20且ROE大于15%的股票")

# 筛选连续涨停股票
smart_screener(query="近5日涨停次数大于3的股票")
```

---

## 9. 互联网搜索：`open_search`

### 调用方式

```
open_search(query: str) -> str
```

### 使用场景

- 工具返回空数据时的降级方案
- 获取最新新闻、舆情、研报
- 补充非结构化信息（如公司公告解读、行业趋势分析）

### 使用示例

```
# 搜索公司最新新闻
open_search(query="贵州茅台 2024年业绩")

# 搜索行业政策
open_search(query="白酒行业 监管政策")
```

---

## 10. 数据容错与降级策略

```
工具调用
    ↓
返回有效数据 ──────→ 正常使用
    ↓
返回空/异常
    ↓
调整 sub_domain 重试（最多2次）
    ↓
仍为空/异常
    ↓
使用 open_search 搜索补充
    ↓
仍无法获取
    ↓
标注 "⚠️ 数据不可获取" + 说明原因
    ↓
绝不编造数据
```

### 常见异常处理

| 异常情况 | 处理方式 |
|---|---|
| 代码格式不对 | 自动尝试添加/修改后缀（.SH/.SZ/.BJ/.HK/.US） |
| sub_domain 拼写错误 | 参照本文件参数表修正 |
| 返回数据为空 | 调整 sub_domain 重试 → open_search 降级 |
| 数据延迟 | 标注数据截止时间 |
| 港股/美股数据受限 | 使用 open_search 补充 |

---

## 11. 各分析师工具调用流程

### 技术面分析师

```
1. a_stock_equity(symbol, "日K线")          → 获取价格数据
2. a_stock_equity(symbol, "技术指标")       → 获取技术指标
3. a_stock_equity(symbol, "个股估值")       → 获取PE/PB/换手率
4. a_stock_equity(symbol, "个股资金流向")    → 获取主力资金流向
5. a_stock_index("指数行情")                → 获取大盘指数
6. a_stock_index("板块涨跌")                → 获取板块涨跌
```

### 情绪面分析师

```
1. a_stock_equity(symbol, "同花顺热榜")     → 市场热度
2. a_stock_equity(symbol, "龙虎榜")         → 游资动向
3. a_stock_equity(symbol, "北向资金")       → 外资动向
4. a_stock_equity(symbol, "融资融券")       → 杠杆情绪
5. a_stock_equity(symbol, "涨跌停")         → 异动监测
6. a_stock_index("板块涨跌")                → 板块情绪
7. a_stock_index("热门板块")                → 热点追踪
8. open_search(公司相关关键词)              → 互联网舆情
```

### 新闻面分析师

```
1. open_search("宏观经济+政策关键词")       → 宏观政策搜索
2. macro("PMI") / macro("CPI") 等           → 宏观经济数据
3. a_stock_index("指数行情")                → 大盘指数
4. open_search("公司+新闻关键词")            → 公司新闻搜索
```

### 基本面分析师

```
1.  a_stock_equity(symbol, "基础档案")       → 公司概况
2.  a_stock_equity(symbol, "利润表")         → 盈利分析
3.  a_stock_equity(symbol, "资产负债表")     → 资产质量
4.  a_stock_equity(symbol, "现金流量表")     → 现金流分析
5.  a_stock_equity(symbol, "财务指标")       → 综合财务
6.  a_stock_equity(symbol, "个股估值")       → 估值数据
7.  a_stock_equity(symbol, "一致预期")       → 机构预期
8.  a_stock_equity(symbol, "盈利预测")       → 盈利预测
9.  a_stock_equity(symbol, "十大股东")       → 股权结构
10. a_stock_equity(symbol, "分红送配")       → 分红回报
11. a_stock_industry(symbol, "行业分类")     → 获取行业归属
12. a_stock_industry(index_code, "行业估值")  → 行业估值对比
```