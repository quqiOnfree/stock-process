# 预计算数据库设计（Phase 2）

## 设计目标

1. **解决痛点**：避免每次分析时重复计算历史周期指标
2. **提升性能**：查询响应时间从秒级降至毫秒级
3. **支持回测**：存储历史周期指标序列，支持策略回测
4. **保证一致性**：统一计算逻辑，避免不同分析之间的口径差异

---

## 数据库架构

### 整体结构

```
┌─────────────────────────────────────────────────────────┐
│ 预计算数据库 │
├─────────────────────────────────────────────────────────┤
│ 表 1: index_daily_metrics（指数日度指标表） │
│ 表 2: stock_daily_metrics（个股日度指标表） │
│ 表 3: index_constituent_metrics（成分股指标表） │
│ 表 4: calculation_log（计算日志表） │
└─────────────────────────────────────────────────────────┘
```

---

## 表结构设计

### 表 1：index_daily_metrics（指数日度指标表）

**用途**：存储各指数的日度周期指标

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| `trade_date` | DATE | 交易日期 | 2026-04-03 |
| `index_code` | VARCHAR(20) | 指数代码 | 000300.SH |
| `index_name` | VARCHAR(100) | 指数名称 | 沪深 300 |
| `close_price` | DECIMAL(12,4) | 收盘价 | 4025.12 |
| `cycle_position` | DECIMAL(5,2) | 周期位置 (0-100%) | 25.5 |
| `long_term_risk` | DECIMAL(5,4) | 长期风险水平 (0-1) | 0.3469 |
| `short_term_sentiment` | DECIMAL(5,4) | 短期风险情绪 (0-1) | 0.45 |
| `roe_cycle` | DECIMAL(6,2) | ROE 周期位置 (-100% 到 +100%) | 2.9 |
| `pe_percentile` | DECIMAL(5,2) | PE 百分位 (0-100%) | 17.6 |
| `pb_percentile` | DECIMAL(5,2) | PB 百分位 (0-100%) | 18.2 |
| `ps_percentile` | DECIMAL(5,2) | PS 百分位 (0-100%) | 22.5 |
| `dividend_yield` | DECIMAL(6,4) | 股息率 (%) | 2.8 |
| `risk_return_ratio` | DECIMAL(6,3) | 风险收益比 | 2.1 |
| `win_rate` | DECIMAL(5,2) | 长期投资胜率 (%) | 80.0 |
| `waiting_time` | INT | 等待时间 (天) | 650 |
| `waiting_time_std` | INT | 等待时间标准差 (天) | 180 |
| `stock_bond_ratio` | DECIMAL(5,4) | 股债配比 | 0.62 |
| `created_at` | TIMESTAMP | 计算时间 | 2026-04-03 18:00:00 |
| `updated_at` | TIMESTAMP | 更新时间 | 2026-04-03 18:00:00 |

**主键**：`(trade_date, index_code)`

**索引**：
- `idx_index_date`: `(index_code, trade_date)` - 按指数 + 时间查询
- `idx_date`: `(trade_date)` - 按日期批量查询
- `idx_cycle_position`: `(cycle_position)` - 筛选周期位置

---

### 表 2：stock_daily_metrics（个股日度指标表）

**用途**：存储个股的日度周期指标

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| `trade_date` | DATE | 交易日期 | 2026-04-03 |
| `stock_code` | VARCHAR(20) | 股票代码 | 601127.SH |
| `stock_name` | VARCHAR(100) | 股票名称 | 赛力斯 |
| `close_price` | DECIMAL(12,4) | 收盘价 | 86.4 |
| `stock_cycle_coef` | DECIMAL(5,4) | 公司自身周期系数 (0-1) | 0.05 |
| `market_correlation` | DECIMAL(5,4) | 与大盘相关性 (-1 到 1) | 0.12 |
| `long_term_risk` | DECIMAL(5,4) | 长线风险水平 (0-1) | 0.04 |
| `short_term_risk` | DECIMAL(5,4) | 短线风险水平 (0-1) | 0.03 |
| `win_rate` | DECIMAL(5,2) | 投资胜率 (%) | 96.0 |
| `risk_return_ratio` | DECIMAL(6,3) | 投资赔率 | 4.17 |
| `target_price` | DECIMAL(12,4) | 目标价位 | 360.48 |
| `expected_return` | DECIMAL(6,2) | 预期涨幅 (%) | 317.0 |
| `pe_ttm` | DECIMAL(10,2) | PE(TTM) | 35.2 |
| `pb_lf` | DECIMAL(10,2) | PB(LF) | 4.5 |
| `roe_ttm` | DECIMAL(6,2) | ROE(TTM) (%) | 15.8 |
| `goodwill_ratio` | DECIMAL(6,4) | 商誉/净资产 | 0.0001 |
| `debt_ratio` | DECIMAL(6,4) | 负债水平 | 0.7091 |
| `receivable_ratio` | DECIMAL(6,4) | 应收账款/营收 | 0.0001 |
| `created_at` | TIMESTAMP | 计算时间 | 2026-04-03 18:00:00 |
| `updated_at` | TIMESTAMP | 更新时间 | 2026-04-03 18:00:00 |

**主键**：`(trade_date, stock_code)`

**索引**：
- `idx_stock_date`: `(stock_code, trade_date)`
- `idx_date`: `(trade_date)`
- `idx_win_rate`: `(win_rate)` - 筛选高胜率股票

---

### 表 3：index_constituent_metrics（成分股指标表）

**用途**：存储指数成分股的周期指标（用于成分股穿透分析）

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| `trade_date` | DATE | 交易日期 | 2026-04-03 |
| `index_code` | VARCHAR(20) | 指数代码 | 000300.SH |
| `stock_code` | VARCHAR(20) | 成分股代码 | 600519.SH |
| `stock_name` | VARCHAR(100) | 成分股名称 | 贵州茅台 |
| `weight` | DECIMAL(6,4) | 权重 | 0.15 |
| `long_term_risk` | DECIMAL(5,4) | 长线风险水平 | 0.25 |
| `roe_percentile` | DECIMAL(5,4) | ROE 历史分位 | 0.62 |
| `pe_percentile` | DECIMAL(5,2) | PE 百分位 | 45.2 |
| `pb_percentile` | DECIMAL(5,2) | PB 百分位 | 38.5 |
| `created_at` | TIMESTAMP | 计算时间 | 2026-04-03 18:00:00 |

**主键**：`(trade_date, index_code, stock_code)`

**索引**：
- `idx_index_date`: `(index_code, trade_date)`
- `idx_date_stock`: `(trade_date, stock_code)`

---

### 表 4：calculation_log（计算日志表）

**用途**：记录每次计算的时间、数据源、计算结果摘要

| 字段名 | 类型 | 说明 | 示例 |
|--------|------|------|------|
| `id` | BIGINT | 自增 ID | 12345 |
| `calc_date` | DATE | 计算日期 | 2026-04-03 |
| `target_type` | VARCHAR(10) | 目标类型 | index/stock |
| `target_code` | VARCHAR(20) | 目标代码 | 000300.SH |
| `data_source` | VARCHAR(20) | 数据源 | juyuan/tushare |
| `metrics_count` | INT | 计算的指标数量 | 15 |
| `status` | VARCHAR(20) | 状态 | success/failed |
| `error_message` | TEXT | 错误信息 | （可选） |
| `duration_ms` | INT | 计算耗时 (毫秒) | 1250 |
| `created_at` | TIMESTAMP | 记录时间 | 2026-04-03 18:00:00 |

**主键**：`id`

**索引**：
- `idx_calc_date`: `(calc_date)`
- `idx_target`: `(target_type, target_code)`

---

## 计算 SOP（标准作业程序）

### 日度计算流程

```
Step 1: 数据获取（18:00 收盘后）
├── 调用 a_stock_index 获取指数行情
├── 调用 a_stock_equity 获取个股行情
├── 调用 a_stock_index 获取指数估值
├── 调用 a_stock_equity 获取财务指标
└── 调用 macro 获取国债收益率

Step 2: 指标计算
├── 周期位置计算（调用 _calculate_cycle_position 逻辑）
├── 风险水平计算（调用 _calculate_long_term_risk 逻辑）
├── ROE 周期计算（调用 _calculate_roe_cycle 逻辑）
├── 胜率赔率计算（调用 _calculate_win_rate 逻辑）
└── 股债配比计算（调用 get_stock_bond_ratio 逻辑）

Step 3: 数据入库
├── 写入 index_daily_metrics
├── 写入 stock_daily_metrics
├── 写入 index_constituent_metrics
└── 写入 calculation_log

Step 4: 质量检查
├── 检查数据完整性（是否有缺失）
├── 检查异常值（指标是否超出合理范围）
└── 检查计算耗时（是否超时）
```

### 计算频率

| 指标类型 | 计算频率 | 计算时间 |
|---------|---------|---------|
| 日度指标（价格、风险情绪） | 每日 | 交易日 18:00 |
| 估值指标（PE/PB 百分位） | 每日 | 交易日 18:00 |
| 财务指标（ROE、负债率） | 季报披露后 | T+1 日 18:00 |
| 成分股权重 | 季报披露后 | T+1 日 18:00 |

---

## 查询示例

### 查询 1：获取指数最新周期指标

```sql
SELECT 
 trade_date,
 index_name,
 close_price,
 cycle_position,
 long_term_risk,
 roe_cycle,
 win_rate,
 risk_return_ratio
FROM index_daily_metrics
WHERE index_code = '000300.SH'
ORDER BY trade_date DESC
LIMIT 1;
```

### 查询 2：获取指数历史周期走势

```sql
SELECT 
 trade_date,
 close_price,
 cycle_position,
 long_term_risk,
 win_rate
FROM index_daily_metrics
WHERE index_code = '000300.SH'
 AND trade_date >= '2021-01-01'
ORDER BY trade_date ASC;
```

### 查询 3：筛选低周期位置指数

```sql
SELECT 
 index_name,
 close_price,
 cycle_position,
 long_term_risk,
 win_rate
FROM index_daily_metrics
WHERE trade_date = '2026-04-03'
 AND cycle_position < 20
 AND long_term_risk < 0.3
ORDER BY win_rate DESC;
```

### 查询 4：获取成分股风险分析

```sql
SELECT 
 c.stock_name,
 c.weight,
 c.long_term_risk,
 c.roe_percentile
FROM index_constituent_metrics c
WHERE c.index_code = '000300.SH'
 AND c.trade_date = '2026-04-03'
ORDER BY c.weight DESC;
```

---

## 数据更新策略

### 增量更新

**触发条件**：
- 每日收盘后（18:00）
- 财报披露后（T+1 日）

**更新逻辑**：
```sql
INSERT INTO index_daily_metrics (...)
VALUES (...)
ON DUPLICATE KEY UPDATE
 close_price = VALUES(close_price),
 cycle_position = VALUES(cycle_position),
 updated_at = NOW();
```

### 全量重算

**触发条件**：
- 计算逻辑变更
- 数据源口径调整
- 每季度例行重算

**重算流程**：
1. 备份当前数据
2. 清空目标表
3. 重新计算全部历史数据
4. 数据质量检查
5. 恢复服务

---

## 性能优化

### 分区策略

**按时间分区**（适用于大数据量）：
```sql
ALTER TABLE index_daily_metrics
PARTITION BY RANGE (YEAR(trade_date)) (
 PARTITION p2020 VALUES LESS THAN (2021),
 PARTITION p2021 VALUES LESS THAN (2022),
 PARTITION p2022 VALUES LESS THAN (2023),
 PARTITION p2023 VALUES LESS THAN (2024),
 PARTITION p2024 VALUES LESS THAN (2025),
 PARTITION p2025 VALUES LESS THAN (2026),
 PARTITION p2026 VALUES LESS THAN (2027)
);
```

### 缓存策略

**Redis 缓存**：
- Key 格式：`cycle:index:{index_code}:latest`
- TTL：1 小时（盘中）/ 24 小时（盘后）
- 缓存内容：最新周期指标 JSON

---

## 监控与告警

### 监控指标

| 指标 | 阈值 | 告警级别 |
|------|------|---------|
| 计算失败率 | > 5% | 🔴 严重 |
| 计算耗时 | > 10 分钟 | 🟡 警告 |
| 数据缺失率 | > 1% | 🟡 警告 |
| 指标异常值 | 超出合理范围 | 🟡 警告 |

### 告警方式

- 邮件告警（严重级别）
- 钉钉/企业微信机器人（警告级别）
- 日志记录（所有级别）

---

## 实施计划

### Phase 2.1：数据库搭建（1-2 小时）

- [ ] 创建数据库和表结构
- [ ] 配置索引和分区
- [ ] 测试基本 CRUD 操作

### Phase 2.2：计算脚本开发（3-4 小时）

- [ ] 编写日度计算脚本（Python/Node.js）
- [ ] 集成 工具调用
- [ ] 实现数据入库逻辑
- [ ] 添加计算日志

### Phase 2.3：历史数据回补（2-3 小时）

- [ ] 回补近 5 年指数数据
- [ ] 回补近 5 年个股数据
- [ ] 数据质量检查

### Phase 2.4：查询接口开发（2-3 小时）

- [ ] 实现标准查询接口
- [ ] 添加 Redis 缓存
- [ ] 性能测试

### Phase 2.5：监控与运维（1-2 小时）

- [ ] 配置监控指标
- [ ] 设置告警规则
- [ ] 编写运维文档

**总预计工作量**：9-14 小时

---

## 与技能输出的集成

### 查询流程

```
用户请求：分析沪深 300
 ↓
技能路由：cycle-analysis
 ↓
数据查询：
 1. 先查预计算数据库（毫秒级）
 2. 若数据库无数据，调用工具实时计算
 ↓
输出生成：
 1. Markdown 表格
 2. ECharts 图表（从数据库获取历史序列）
 3. 综合结论
 ↓
返回用户
```

### 技能文档更新

在 `SKILL.md` 的「数据获取策略」章节添加：

```markdown
### 预计算数据库（Phase 2）

**优先查询预计算数据库**，若无数据则实时计算：

1. **查询指数指标**：
 - 表：index_daily_metrics
 - 条件：index_code + trade_date
 - 返回：周期位置、风险水平、胜率等

2. **查询历史序列**：
 - 表：index_daily_metrics
 - 条件：index_code + date_range
 - 返回：历史指标序列（用于 ECharts）

3. **降级策略**：
 - 数据库不可用时，调用 a_stock_* 工具实时计算
 - 实时计算结果写入数据库（缓存）
```

---

**版本**: 1.0.0
**更新日期**: 2026-04-07
**状态**: Phase 2 设计稿（待实施）
