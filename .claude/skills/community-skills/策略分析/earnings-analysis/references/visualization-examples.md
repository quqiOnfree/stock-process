# ECharts 可视化示例模板

> 本文档提供盈利分析报告中常用的 ECharts 图表 JSON 模板。Agent 可直接复制并替换数据。
> 路由条件：当用户提到"图表"、"可视化"、"ECharts"时加载，或默认随 core-guide.md 一起加载。

## 目录

1. [示例1：季度收入/净利润趋势（柱线混合）](#示例1)
2. [示例2：EPS 实际 vs 预期对比（分组柱状图）](#示例2)
3. [示例3：利润率趋势（多折线图）](#示例3)
4. [示例4：收入结构堆叠柱状图](#示例4)
5. [示例5：PE 估值历史区间图](#示例5)

---

## 示例1：季度收入/净利润趋势 {#示例1}

适用场景：每篇盈利报告必含，展示收入和利润的趋势变化。

```echarts
{
 "title": { "text": "XX公司 季度收入与净利润趋势", "left": "center" },
 "tooltip": { "trigger": "axis", "axisPointer": { "type": "cross" } },
 "legend": { "data": ["营业收入", "归母净利润"], "bottom": 0 },
 "color": ["#5470c6", "#ee6666"],
 "xAxis": {
 "type": "category",
 "data": ["2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4"],
 "axisLabel": { "rotate": 45 }
 },
 "yAxis": [
 { "type": "value", "name": "营业收入（亿元）", "position": "left" },
 { "type": "value", "name": "归母净利润（亿元）", "position": "right" }
 ],
 "series": [
 {
 "name": "营业收入",
 "type": "bar",
 "data": [320, 345, 360, 410, 350, 380, 395, 450],
 "label": { "show": true, "position": "top", "fontSize": 10 }
 },
 {
 "name": "归母净利润",
 "type": "line",
 "yAxisIndex": 1,
 "smooth": true,
 "data": [85, 92, 98, 120, 90, 100, 108, 135],
 "label": { "show": true, "position": "top", "fontSize": 10 }
 }
 ]
}
```

## 示例2：EPS 实际 vs 预期对比 {#示例2}

适用场景：Beat/Miss 分析核心图表，直观展示超预期/低于预期幅度。

```echarts
{
 "title": { "text": "XX公司 EPS 实际 vs 一致预期", "left": "center" },
 "tooltip": { "trigger": "axis" },
 "legend": { "data": ["一致预期EPS", "实际EPS"], "bottom": 0 },
 "color": ["#c0c0c0", "#5470c6"],
 "xAxis": {
 "type": "category",
 "data": ["2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4"],
 "axisLabel": { "rotate": 45 }
 },
 "yAxis": { "type": "value", "name": "EPS（元）" },
 "series": [
 {
 "name": "一致预期EPS",
 "type": "bar",
 "barGap": "0%",
 "data": [1.20, 1.35, 1.42, 1.68, 1.30, 1.45, 1.55, 1.80]
 },
 {
 "name": "实际EPS",
 "type": "bar",
 "data": [1.25, 1.38, 1.51, 1.72, 1.28, 1.50, 1.62, 1.88],
 "label": { "show": true, "position": "top", "fontSize": 10 },
 "itemStyle": {
 "color": {
 "__comment": "动态配色：超预期绿色#91cc75，低于预期红色#ee6666，实际使用时按数据手动设置"
 }
 }
 }
 ]
}
```

> **配色技巧**：当实际 EPS > 预期 EPS 时，该柱使用 `#91cc75`（绿色）；反之使用 `#ee6666`（红色）。可通过 `itemStyle.color` 的回调函数或逐项设置 `data: [{value: 1.25, itemStyle: {color: '#91cc75'}}, ...]`。

## 示例3：利润率趋势（多折线图）{#示例3}

适用场景：盈利能力诊断，展示毛利率/营业利润率/净利率的趋势变化。

```echarts
{
 "title": { "text": "XX公司 利润率趋势", "left": "center" },
 "tooltip": { "trigger": "axis", "valueFormatter": "(v) => v.toFixed(1) + '%'" },
 "legend": { "data": ["毛利率", "营业利润率", "净利率"], "bottom": 0 },
 "color": ["#5470c6", "#91cc75", "#fac858"],
 "xAxis": {
 "type": "category",
 "data": ["2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4"],
 "axisLabel": { "rotate": 45 }
 },
 "yAxis": {
 "type": "value",
 "name": "%",
 "axisLabel": { "formatter": "{value}%" },
 "min": 0,
 "max": 60
 },
 "series": [
 {
 "name": "毛利率",
 "type": "line",
 "smooth": true,
 "data": [45.2, 44.8, 46.1, 47.3, 45.5, 46.0, 47.5, 48.2],
 "markPoint": {
 "data": [
 { "type": "max", "name": "最高" },
 { "type": "min", "name": "最低" }
 ]
 }
 },
 {
 "name": "营业利润率",
 "type": "line",
 "smooth": true,
 "data": [22.1, 21.5, 23.0, 24.5, 22.8, 23.5, 25.0, 26.2]
 },
 {
 "name": "净利率",
 "type": "line",
 "smooth": true,
 "data": [18.5, 17.8, 19.2, 20.8, 18.9, 19.5, 21.0, 22.5]
 }
 ]
}
```

## 示例4：收入结构堆叠柱状图 {#示例4}

适用场景：展示收入按业务/产品/地区的结构演变。

```echarts
{
 "title": { "text": "XX公司 收入结构演变", "left": "center" },
 "tooltip": { "trigger": "axis", "axisPointer": { "type": "shadow" } },
 "legend": { "data": ["业务A", "业务B", "业务C", "其他"], "bottom": 0 },
 "color": ["#5470c6", "#91cc75", "#fac858", "#73c0de"],
 "xAxis": {
 "type": "category",
 "data": ["2022", "2023", "2024", "2025E"]
 },
 "yAxis": {
 "type": "value",
 "name": "收入（亿元）"
 },
 "series": [
 { "name": "业务A", "type": "bar", "stack": "total", "data": [200, 220, 250, 280] },
 { "name": "业务B", "type": "bar", "stack": "total", "data": [150, 180, 210, 250] },
 { "name": "业务C", "type": "bar", "stack": "total", "data": [80, 100, 130, 160] },
 { "name": "其他", "type": "bar", "stack": "total", "data": [30, 35, 40, 45] }
 ]
}
```

## 示例5：PE 估值历史区间图 {#示例5}

适用场景：估值修正模块，展示当前 PE 在历史区间中的位置。

```echarts
{
 "title": { "text": "XX公司 PE(TTM) 历史区间", "left": "center" },
 "tooltip": { "trigger": "axis" },
 "legend": { "data": ["PE(TTM)", "均值", "+1σ", "-1σ"], "bottom": 0 },
 "color": ["#5470c6", "#ee6666", "#fac858", "#fac858"],
 "xAxis": {
 "type": "category",
 "data": ["2020", "2021", "2022", "2023", "2024", "2025"],
 "axisLabel": { "rotate": 0 }
 },
 "yAxis": { "type": "value", "name": "PE (倍)" },
 "series": [
 {
 "name": "PE(TTM)",
 "type": "line",
 "smooth": true,
 "data": [28, 35, 22, 18, 25, 23],
 "lineStyle": { "width": 3 },
 "markPoint": {
 "data": [{ "name": "当前", "coord": ["2025", 23], "symbol": "pin", "symbolSize": 40 }]
 }
 },
 {
 "name": "均值",
 "type": "line",
 "data": [25.2, 25.2, 25.2, 25.2, 25.2, 25.2],
 "lineStyle": { "type": "dashed", "width": 2 },
 "symbol": "none"
 },
 {
 "name": "+1σ",
 "type": "line",
 "data": [32, 32, 32, 32, 32, 32],
 "lineStyle": { "type": "dotted", "width": 1 },
 "symbol": "none",
 "areaStyle": { "opacity": 0 }
 },
 {
 "name": "-1σ",
 "type": "line",
 "data": [18.4, 18.4, 18.4, 18.4, 18.4, 18.4],
 "lineStyle": { "type": "dotted", "width": 1 },
 "symbol": "none"
 }
 ]
}
```

## 使用规范

1. **替换数据**：将示例中的数字替换为实际数据，保持 JSON 结构不变
2. **替换标题**：`"text": "XX公司..."` 改为实际公司名
3. **颜色系统**：统一使用 `['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de']`
4. **每篇报告**：必选图表1+图表2，按需选图表3/4/5（总计 2-4 张）
5. **环比改善型（🟣）**：额外在图表1中标注环比拐点（使用 `markPoint`）
