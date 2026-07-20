# stock-process

股票数据处理流水线 — A 股日线 + 财报数据拉取、清洗、入库、技术分析、可视化。

## 技术栈

Python 3.11+ · uv · baostock · PostgreSQL · psycopg 3 · pandas · matplotlib · loguru

## 快速开始

### 前置条件

- Python 3.11+
- PostgreSQL（本地或远程均可）
- [uv](https://docs.astral.sh/uv/) 包管理器

### Step 1: 安装依赖

```bash
git clone <repo-url>
cd stock-process
uv sync
```

### Step 2: 创建数据库

```bash
# 方式一：手动创建
psql -U postgres -c "CREATE DATABASE stock_db;"

# 方式二：运行脚本（需先修改 setup_db.py 中的连接信息）
uv run python setup_db.py
```

### Step 3: 配置文件

```bash
cp config_template.yaml config.yaml
```

编辑 `config.yaml`，修改数据库连接信息：

```yaml
database:
  host: "localhost"
  port: 5432
  dbname: "stock_db"
  user: "postgres"
  password: "your_password"
```

日期区间和复权类型按需调整（默认拉取 2020-2025 全部三种复权）。

### Step 4: 运行

```bash
uv run python main.py
```

流水线会自动建表、拉取数据、清洗入库。日志同时输出到终端和 `logs/pipeline.log`。支持重复运行（upsert 幂等，不会产生重复数据）。

## 项目结构

```
stock-process/
├── main.py              # 一键入口
├── config_template.yaml # 配置模板
├── stocks.py            # 股票清单（自由修改 get_stocks()）
├── setup_db.py          # 创建数据库（一次性脚本）
├── pyproject.toml       # 依赖管理
├── sql/
│   └── schema.sql       # DDL 参考（db.py 自动建表，此文件仅供查阅）
├── src/
│   ├── enums.py         # 枚举定义（AdjustFlag / TradeStatus / IsST / Frequency）
│   ├── config.py        # YAML 配置加载 + 验证
│   ├── fetcher.py       # baostock 封装（日线 3 种复权 + 6 类财报 API）
│   ├── checker.py       # 数据质量检查（缺失/重复/停牌/异常价格）
│   ├── cleaner.py       # 数据清洗（类型转换、枚举映射、去重、列名重命名）
│   ├── db.py            # PostgreSQL 操作（PG ENUM 类型、自动建表、upsert）
│   ├── pipeline.py      # 流水线编排（逐只股票 fetch → check → clean → store）
│   ├── plotter.py       # 图表模块（Chart + Panel 声明式 API，matplotlib）
│   └── processor/       # 量化分析模块
│       ├── indicators.py   # 技术指标（MA/EMA/BOLL/RSI/MACD/KDJ/WR/ATR/OBV）
│       ├── performance.py  # 绩效指标（净值/回撤/夏普/Calmar/VaR/估值）
│       └── analyzer.py     # StockAnalyzer 统一入口 + 多股票对比/排名
└── examples/            # 示例脚本（可直接运行）
    ├── 01_processor_single.py   # 单股票技术+绩效分析
    ├── 02_processor_compare.py  # 多股票对比排名
    ├── 03_plotter_technical.py  # 预设技术分析图
    ├── 04_plotter_performance.py# 预设绩效曲线图
    ├── 05_plotter_custom.py     # 自定义多面板构图
    └── 06_plotter_compare.py    # 多股票净值对比图
```

## 数据流

```
stocks.py → get_stocks() → list[StockInfo]
config.yaml → load_config() → Config

main.py → StockPipeline.run()
  ├── DB init: 创建 PG ENUM 类型 + 自动建表
  │
  └── for each stock (BaoStockFetcher session):
        ├── fetch daily K-line × 3 种复权 → check → clean → upsert daily_kline
        └── fetch financials × 24 个季度     → check → clean → upsert financial_data
```

### 三层枚举一致性

| config.yaml | Python IntEnum | PostgreSQL ENUM |
|-------------|---------------|-----------------|
| `"backward"` | `AdjustFlag.BACKWARD` | `'backward'` |
| `"forward"` | `AdjustFlag.FORWARD` | `'forward'` |
| `"unadjusted"` | `AdjustFlag.UNADJUSTED` | `'unadjusted'` |

baostock 返回的原始数值（`1` / `2` / `3`）由 `cleaner.py` 统一映射为 PG ENUM 标签后入库，数据库层面自文档化。

## 配置说明

`config.yaml` 完整字段说明：

```yaml
data:
  daily:
    start_date: "2020-01-01"     # 日线起始日期
    end_date: "2025-12-31"       # 日线结束日期
    adjust_flags: [1, 2, 3]      # 复权类型: 1=后复权, 2=前复权, 3=不复权
  financial:
    start_year: 2020             # 财报起始年份
    end_year: 2025               # 财报结束年份
    quarters: [1, 2, 3, 4]       # 季度: 1=一季报, 2=中报, 3=三季报, 4=年报

database:
  host: "localhost"              # 数据库主机
  port: 5432                     # 数据库端口
  dbname: "stock_db"             # 数据库名
  user: "postgres"               # 用户名
  password: "password"           # 密码

logging:
  level: "INFO"                  # 日志级别: DEBUG / INFO / WARNING / ERROR
```

## 示例用法

### 跑流水线

```bash
uv run python main.py
```

拉取全量数据并入库。输出示例：

```
2025-01-01 10:00:00 | INFO    | === 股票数据处理流水线 ===
2025-01-01 10:00:00 | INFO    | 共 4 只股票待处理
2025-01-01 10:00:01 | INFO    | sh.600000 浦发银行: 日线 3/3 完成
2025-01-01 10:00:02 | INFO    | sh.600000 浦发银行: 财报 24/24 完成
...
2025-01-01 10:00:10 | INFO    | === 流水线完成 ===
2025-01-01 10:00:10 | INFO    | 成功: 4, 失败: 0, 耗时: 9.2s
```

### 做分析

```bash
# 单股票全面分析（技术指标 + 绩效 + 估值 + 基本面）
uv run python examples/01_processor_single.py

# 多股票横向对比排名
uv run python examples/02_processor_compare.py
```

输出包含：总收益、年化收益、波动率、最大回撤、夏普比率、卡玛比率、VaR、PE/PB/PS 估值分位等。

### 画图

```bash
# 预设模板 — 技术分析四面板图（K线+成交量+MACD+RSI）
uv run python examples/03_plotter_technical.py

# 预设模板 — 绩效双轴图（净值曲线+回撤曲线）
uv run python examples/04_plotter_performance.py

# 自定义构图 — 自由组合子图和指标
uv run python examples/05_plotter_custom.py

# 多股票净值对比图
uv run python examples/06_plotter_compare.py
```

图片默认保存到 `logs/` 目录。使用 Agg 后端，无需 GUI。

## 扩展指南

### 换股票

编辑 `stocks.py` 的 `get_stocks()` 函数：

```python
def get_stocks() -> list[StockInfo]:
    return [
        StockInfo("sh.600000", "浦发银行"),
        StockInfo("sh.600519", "贵州茅台"),
        # 添加更多...
    ]
```

也支持从 baostock 动态获取沪深300成分股（见 `stocks.py` 中注释的示例代码）。

### 加指标

1. 在 `src/processor/indicators.py` 中添加 `add_xxx(df)` 函数：

```python
def add_my_indicator(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = df.copy()
    df["my_col"] = ...  # 计算逻辑
    return df
```

2. 在 `src/processor/analyzer.py` 的 `compute_all()` 中调用：

```python
df = add_my_indicator(df)
```

### 自定义图表

使用 Chart + Panel 声明式 API 自由组合：

```python
from src.plotter import Chart, Panel

chart = Chart(df, title="自定义图表", figsize=(16, 10))

# Panel 1: K线 + MA20/60 + 布林带，占 3 份高度
chart.add_panel(Panel.candlestick(ma=[20, 60], boll=True), height=3)

# Panel 2: 成交量 + 量均线，占 1 份高度
chart.add_panel(Panel.volume(ma=[5, 20]), height=1)

# Panel 3: 自定义折线 + 水平参考线
chart.add_panel(
    Panel.lines(["rsi_6", "rsi_24"], hlines=[30, 70],
                colors=["#E74C3C", "#3498DB"]),
    height=1,
)

chart.save("output.png")
```

Panel 工厂方法一览：

| 方法 | 说明 |
|------|------|
| `Panel.candlestick(ma=[], boll=False)` | K线图（可选均线+布林带叠加） |
| `Panel.volume(ma=[])` | 成交量柱状图（可选量均线） |
| `Panel.lines(cols, hlines=[], colors=[])` | 任意折线（可选水平参考线） |
| `Panel.bars(col, color="")` | 柱状图 |
| `Panel.fill(col1, col2, color="")` | 区间填充 |
| `Panel.macd()` | MACD 标准面板（DIF/DEA 线 + 柱） |

## 数据库表结构

### daily_kline — 日线 K 线

| 字段 | 类型 | 说明 |
|------|------|------|
| `code` | TEXT | 股票代码（如 `sh.600519`） |
| `trade_date` | DATE | 交易日期 |
| `adjustflag` | ENUM | 复权类型（`backward`/`forward`/`unadjusted`） |
| `open` / `high` / `low` / `close` | DOUBLE | OHLC 价格 |
| `volume` / `amount` | DOUBLE | 成交量 / 成交额 |
| `pct_chg` | DOUBLE | 涨跌幅 (%) |
| `turn` | DOUBLE | 换手率 (%) |
| `pe_ttm` / `pb_mrq` / `ps_ttm` | DOUBLE | 估值指标 |
| `tradestatus` | ENUM | 交易状态（`normal`/`suspended`） |
| `is_st` | ENUM | 是否 ST（`yes`/`no`） |

主键：`(code, trade_date, adjustflag)`

### financial_data — 财报数据

| 类别 | 字段 |
|------|------|
| 盈利能力 | `roe_avg`, `np_margin`, `gp_margin`, `net_profit`, `eps_ttm` |
| 营运能力 | `nr_turn_ratio`, `inv_turn_ratio`, `asset_turn_ratio` |
| 成长能力 | `yoy_equity`, `yoy_asset`, `yoy_ni`, `yoy_eps_basic` |
| 偿债能力 | `current_ratio`, `quick_ratio`, `liability_to_asset` |
| 杜邦分析 | `dupont_roe`, `dupont_asset_sto_equity`, `dupont_asset_turn` |

主键：`(code, stat_date)`。完整 DDL 见 `sql/schema.sql`。

## 注意事项

- **首次运行需网络**：baostock 需要联网登录后才能拉取数据，数据源免费无需注册
- **日志文件**：终端输出 INFO 级别，`logs/pipeline.log` 记录 DEBUG 级别详细日志，自动轮转（10 MB / 保留 7 天）
- **幂等运行**：使用 `ON CONFLICT ... DO UPDATE` upsert 策略，重复运行不会产生重复数据，适合定时更新
- **Windows 兼容**：已处理 psycopg 在中文 Windows 下的 GBK 编码问题
- **中国股市节假日**：非交易日无数据属于正常现象，checker 会标记停牌日期
- **复权说明**：baostock 的后复权(`1`)以最早日期为基准、前复权(`2`)以最新日期为基准，`config.yaml` 中可选择性拉取
