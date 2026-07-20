"""图表模块 — 专业金融图表。

三层 API:
  Layer 1: 预设模板 — plot_technical() / plot_performance() 一行出图
  Layer 2: Chart + Panel 声明式构图 — 灵活控制子图和线条
  Layer 3: draw_xxx 底层函数 — 直接操作 matplotlib axes

使用:
    from src.plotter import plot_technical, Chart, Panel
"""

from dataclasses import dataclass, field

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

# ── 中文字体 ────────────────────────────────────────────

_FONT_NAMES = ["SimHei", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei"]
for _fn in _FONT_NAMES:
    try:
        matplotlib.font_manager.findfont(_fn, fallback_to_default=False)
        plt.rcParams["font.sans-serif"] = [_fn, "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False
        break
    except Exception:
        continue


# ═══════════════════════════════════════════════════════════════
# Layer 3: 底层绘图函数
# ═══════════════════════════════════════════════════════════════

# ── 默认配色 ──

DEFAULT_COLORS = [
    "#E74C3C", "#3498DB", "#2ECC71", "#F39C12", "#9B59B6",
    "#1ABC9C", "#E67E22", "#2980B9", "#27AE60", "#C0392B",
]


def _pick_colors(n: int, user: list[str] | None = None) -> list[str]:
    if user:
        return user[:n] if len(user) >= n else user + DEFAULT_COLORS[:n - len(user)]
    return DEFAULT_COLORS[:n]


# ── K 线 ──

def draw_candlestick(ax: plt.Axes, df: pd.DataFrame) -> None:
    """在 ax 上绘制 K 线（阳线红/阴线绿）。需要 open/high/low/close 列。"""
    required = ["open", "high", "low", "close"]
    if not all(c in df.columns for c in required):
        return

    x_dates = df.index  # DatetimeIndex
    if len(df) < 2:
        width = pd.Timedelta(days=0.8)
    else:
        # 根据实际时间间隔动态调整 K 线宽度
        avg_gap = (x_dates[-1] - x_dates[0]) / len(x_dates)
        width = avg_gap * 0.8

    for i, (dt, row) in enumerate(df.iterrows()):
        o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
        color = "#DC143C" if c >= o else "#228B22"

        # 影线
        ax.plot([dt, dt], [l, h], color=color, linewidth=0.8)

        # 实体
        body_h = abs(c - o)
        body_bottom = min(c, o)
        rect = Rectangle((dt - width / 2, body_bottom), width, body_h,
                          facecolor=color, edgecolor=color, linewidth=0.5)
        ax.add_patch(rect)

    ax.autoscale_view()


# ── 成交量柱 ──

def draw_volume_bars(ax: plt.Axes, df: pd.DataFrame) -> None:
    """在 ax 上绘制红绿成交量柱。需要 volume/close 列。"""
    if "volume" not in df.columns:
        return

    x_dates = df.index
    if len(df) < 2:
        width = pd.Timedelta(days=0.8)
    else:
        avg_gap = (x_dates[-1] - x_dates[0]) / len(x_dates)
        width = avg_gap * 0.8

    prev_close = None
    for dt, row in df.iterrows():
        vol = float(row["volume"])
        if "close" in df.columns and prev_close is not None:
            color = "#DC143C" if float(row["close"]) >= prev_close else "#228B22"
        else:
            color = "#7F8C8D"
        rect = Rectangle((dt - width / 2, 0), width, vol,
                          facecolor=color, edgecolor=color, linewidth=0.3, alpha=0.7)
        ax.add_patch(rect)
        prev_close = float(row["close"]) if "close" in df.columns else None

    ax.autoscale_view()


# ── 折线 ──

def draw_lines(
    ax: plt.Axes,
    df: pd.DataFrame,
    columns: list[str],
    labels: list[str] | None = None,
    colors: list[str] | None = None,
    linewidth: float = 1.0,
) -> None:
    """在 ax 上绘制多条折线。"""
    colors = _pick_colors(len(columns), colors)
    labels = labels or columns

    for col, label, color in zip(columns, labels, colors):
        if col not in df.columns:
            continue
        y = df[col].values
        mask = ~np.isnan(y)
        if not mask.any():
            continue
        ax.plot(df.index[mask], y[mask],
                color=color, linewidth=linewidth, label=label)

    if any(l != c for l, c in zip(labels, columns)):
        ax.legend(fontsize=7, loc="upper left")


# ── 柱状图（含正负分色）──

def draw_bars(
    ax: plt.Axes,
    df: pd.DataFrame,
    column: str,
    label: str | None = None,
    colors: tuple[str, str] = ("#DC143C", "#228B22"),
) -> None:
    """在 ax 上绘制柱状图。正值用 colors[0]，负值用 colors[1]。"""
    if column not in df.columns:
        return
    y = df[column].values
    mask = ~np.isnan(y)
    if not mask.any():
        return
    x_dates = df.index[mask]
    vals = y[mask]
    bar_w = pd.Timedelta(days=0.8) if len(x_dates) < 2 else (x_dates[-1] - x_dates[0]) / len(x_dates) * 0.8

    pos_mask = vals >= 0
    neg_mask = vals < 0

    ax.bar(x_dates[pos_mask], vals[pos_mask], width=bar_w, color=colors[0], label=label or column)
    ax.bar(x_dates[neg_mask], vals[neg_mask], width=bar_w, color=colors[1])


# ── 水平参考线 ──

def draw_hlines(
    ax: plt.Axes,
    values: list[float],
    colors: list[str] | None = None,
    linewidth: float = 0.8,
    linestyle: str = "--",
    alpha: float = 0.6,
) -> None:
    """在 ax 上绘制水平虚线。"""
    colors = colors or ["#95A5A6"] * len(values)
    for val, color in zip(values, colors):
        ax.axhline(y=val, color=color, linewidth=linewidth, linestyle=linestyle, alpha=alpha)


# ── 填充区域 ──

def draw_fill_between(
    ax: plt.Axes,
    df: pd.DataFrame,
    upper_col: str,
    lower_col: str,
    color: str = "#3498DB",
    alpha: float = 0.15,
) -> None:
    """在 ax 上绘制两条线之间的填充区域。"""
    if upper_col not in df.columns or lower_col not in df.columns:
        return
    ax.fill_between(df.index, df[lower_col].values, df[upper_col].values,
                    color=color, alpha=alpha)


# ═══════════════════════════════════════════════════════════════
# Layer 2: Panel + Chart 声明式构图
# ═══════════════════════════════════════════════════════════════

@dataclass
class Panel:
    """一个子图的定义。

    工厂方法:
        Panel.candlestick(ma=[20, 60], boll=True)
        Panel.volume(ma=[5, 20])
        Panel.lines(["rsi_6", "rsi_12"], hlines=[30, 70])
        Panel.bars("macd_bar")
        Panel.fill("boll_upper", "boll_lower")
    """
    kind: str = "line"          # "candlestick" | "line" | "bar" | "volume" | "fill"
    columns: list[str] = field(default_factory=list)
    labels: list[str] | None = None
    colors: list[str] | None = None
    linewidth: float = 1.0
    hlines: list[float] | None = None
    hline_colors: list[str] | None = None
    fill_between: tuple[str, str] | None = None  # (upper, lower)
    fill_color: str = "#3498DB"
    fill_alpha: float = 0.15
    bar_colors: tuple[str, str] = ("#DC143C", "#228B22")
    bar_column: str | None = None  # 叠加到折线子图的柱（如 MACD 柱）

    # ── 工厂方法 ──

    @classmethod
    def candlestick(
        cls,
        ma: list[int] | None = None,
        boll: bool = False,
    ) -> "Panel":
        """K 线子图，可选叠加均线和布林带。"""
        columns = []
        labels = []
        colors = []
        if ma:
            for w in ma:
                columns.append(f"ma_{w}")
                labels.append(f"MA{w}")
            colors += _pick_colors(len(ma))
        if boll:
            columns += ["boll_upper", "boll_mid", "boll_lower"]
            labels += [f"BOLL Upper", "BOLL Mid", "BOLL Lower"]
            colors += ["#F39C12", "#E67E22", "#F39C12"]

        return cls(
            kind="candlestick",
            columns=columns,
            labels=labels or None,
            colors=colors or None,
            fill_between=("boll_upper", "boll_lower") if boll else None,
        )

    @classmethod
    def volume(cls, ma: list[int] | None = None) -> "Panel":
        """成交量子图，可选叠加成交量均线。"""
        columns = []
        labels = []
        colors = []
        if ma:
            for w in ma:
                columns.append(f"vol_ma_{w}")
                labels.append(f"VMA{w}")
            colors += _pick_colors(len(ma))
        return cls(
            kind="volume",
            columns=columns,
            labels=labels or None,
            colors=colors or None,
        )

    @classmethod
    def lines(
        cls,
        columns: list[str],
        labels: list[str] | None = None,
        colors: list[str] | None = None,
        hlines: list[float] | None = None,
    ) -> "Panel":
        """折线子图。"""
        return cls(kind="line", columns=columns, labels=labels, colors=colors, hlines=hlines)

    @classmethod
    def bars(
        cls,
        column: str,
        label: str | None = None,
        colors: tuple[str, str] = ("#DC143C", "#228B22"),
    ) -> "Panel":
        """正负分色柱状图子图。"""
        return cls(kind="bar", columns=[column], labels=[label or column], bar_colors=colors)

    @classmethod
    def fill(
        cls,
        upper: str,
        lower: str,
        label: str = "",
        color: str = "#3498DB",
        alpha: float = 0.15,
    ) -> "Panel":
        """填充区域子图。"""
        return cls(kind="fill", fill_between=(upper, lower),
                   columns=[upper, lower], labels=[label], fill_color=color, fill_alpha=alpha)

    @classmethod
    def macd(cls) -> "Panel":
        """MACD 子图：DIF/DEA 线 + MACD 柱。"""
        return cls(
            kind="line",
            columns=["dif", "dea"],
            labels=["DIF", "DEA"],
            colors=["#FF6600", "#0099FF"],
            bar_column="macd_bar",
        )


class Chart:
    """声明式图表构建器。

    用法:
        chart = Chart(df, title="茅台", figsize=(16, 9))
        chart.add_panel(Panel.candlestick(ma=[20, 60], boll=True))
        chart.add_panel(Panel.volume())
        chart.add_panel(Panel.lines(["rsi_6"], hlines=[30, 70]))
        chart.build().save("output.png")
    """

    def __init__(
        self,
        df: pd.DataFrame,
        title: str = "",
        figsize: tuple[float, float] = (16, 10),
    ):
        # trade_date 保持为列，index 用默认 RangeIndex（0,1,2...）— 天然整数等间距
        self.dates = df["trade_date"] if "trade_date" in df.columns else pd.Series(dtype="datetime64[ns]")
        self.df = df.reset_index(drop=True)
        self.title = title
        self.figsize = figsize
        self.panels: list[Panel] = []
        self._panel_heights: list[int] = []

    def add_panel(self, panel: Panel, height: int = 1) -> "Chart":
        """追加一个子图。height 控制高度比例（默认 1）。返回 self 支持链式。"""
        self.panels.append(panel)
        self._panel_heights.append(height)
        return self

    def build(self) -> plt.Figure:
        """构建并返回 matplotlib Figure。"""
        if not self.panels:
            fig, ax = plt.subplots(figsize=self.figsize)
            fig.suptitle(self.title, fontsize=14, fontweight="bold")
            return fig

        n = len(self.panels)
        # 总高度按比例分配
        total = sum(self._panel_heights)
        height_ratios = [h / total for h in self._panel_heights]

        fig, axes = plt.subplots(
            n, 1, figsize=self.figsize,
            gridspec_kw={"height_ratios": height_ratios},
            sharex=True,
        )
        if n == 1:
            axes = [axes]

        fig.suptitle(self.title, fontsize=14, fontweight="bold", y=0.98)
        fig.subplots_adjust(hspace=0.05, top=0.95, bottom=0.06, left=0.06, right=0.98)

        for ax, panel in zip(axes, self.panels):
            self._render_panel(ax, panel)

        # 等间距整数位置 + 日期标签（无周末空缺）
        self._set_date_labels(axes[-1])

        return fig

    def _set_date_labels(self, ax: plt.Axes) -> None:
        """在底部轴设置日期刻度标签。整数位置 + trade_date 标签，无周末空缺。"""
        dates = pd.to_datetime(self.dates)
        n = len(dates)
        if n < 2:
            return
        total_days = (dates.iloc[-1] - dates.iloc[0]).days
        n_ticks = min(12, n)
        step = max(1, n // n_ticks)
        x = self.df.index  # RangeIndex: 0,1,2...

        fmt = "%Y-%m" if total_days > 365 else "%m-%d"
        labels = [d.strftime(fmt) for d in dates.iloc[::step]]

        ax.set_xticks(x[::step])
        ax.set_xticklabels(labels, rotation=0, fontsize=8)
        ax.set_xlim(x[0], x[-1])

    def _render_panel(self, ax: plt.Axes, panel: Panel) -> None:
        """渲染单个 Panel 到 ax。self.df.index 是 RangeIndex（0,1,2...），天然整数等间距。"""
        # 1. 主图形
        if panel.kind == "candlestick":
            draw_candlestick(ax, self.df)
        elif panel.kind == "volume":
            draw_volume_bars(ax, self.df)
        elif panel.kind == "bar":
            draw_bars(ax, self.df, panel.columns[0],
                      label=panel.labels[0] if panel.labels else None,
                      colors=panel.bar_colors)
        elif panel.kind == "fill":
            if panel.fill_between:
                draw_fill_between(ax, self.df, *panel.fill_between,
                                  color=panel.fill_color, alpha=panel.fill_alpha)

        # 2. 叠加折线（candlestick/volume 的均线、line 的主线）
        if panel.columns and panel.kind not in ("bar",):
            draw_lines(ax, self.df, panel.columns, panel.labels, panel.colors, panel.linewidth)

        # 2.5 叠加柱状图（如 MACD 柱与 DIF/DEA 同轴）
        if panel.bar_column:
            draw_bars(ax, self.df, panel.bar_column, colors=panel.bar_colors)

        # 3. 水平参考线
        if panel.hlines:
            draw_hlines(ax, panel.hlines, panel.hline_colors)

        # 4. 图例外框
        handles, labels = ax.get_legend_handles_labels()
        if handles:
            ax.legend(fontsize=7, loc="upper left", framealpha=0.8)

        # 5. 样式
        ax.grid(True, alpha=0.3, linewidth=0.5)
        ax.tick_params(labelsize=8)

    def show(self) -> None:
        """构建并显示图表。"""
        self.build()
        plt.show()

    def save(self, path: str, dpi: int = 150) -> None:
        """构建并保存图表。"""
        fig = self.build()
        fig.savefig(path, dpi=dpi, bbox_inches="tight")
        plt.close(fig)


# ═══════════════════════════════════════════════════════════════
# Layer 1: 预设模板
# ═══════════════════════════════════════════════════════════════

def plot_technical(
    df: pd.DataFrame,
    title: str = "",
    ma_windows: tuple[int, ...] = (20, 60, 120),
    volume: bool = True,
    macd: bool = True,
    rsi: bool = True,
    save: str | None = None,
) -> plt.Figure:
    """完整技术分析图。

    布局:
        [0] K线 + 均线 + 布林带  (height=3)
        [1] 成交量                (height=1)
        [2] MACD                  (height=1)
        [3] RSI + 超买超卖线      (height=1)
    """
    chart = Chart(df, title=title or "技术分析", figsize=(16, 10))

    chart.add_panel(
        Panel.candlestick(ma=list(ma_windows), boll=True),
        height=3,
    )

    if volume:
        chart.add_panel(Panel.volume(ma=[5, 20]), height=1)

    if macd:
        chart.add_panel(Panel.macd(), height=1)

    if rsi:
        chart.add_panel(
            Panel.lines(["rsi_6", "rsi_12", "rsi_24"], hlines=[30, 70]),
            height=1,
        )

    fig = chart.build()
    if save:
        fig.savefig(save, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def plot_performance(
    df: pd.DataFrame,
    title: str = "",
    save: str | None = None,
) -> plt.Figure:
    """绩效曲线图。

    布局:
        [0] 净值曲线      (height=2)
        [1] 回撤曲线      (height=1)
    """
    chart = Chart(df, title=title or "绩效分析", figsize=(14, 7))

    chart.add_panel(
        Panel.lines(["net_value"], labels=["净值"], colors=["#2ECC71"]),
        height=2,
    )
    chart.add_panel(
        Panel.lines(["drawdown"], labels=["回撤"], colors=["#E74C3C"]),
        height=1,
    )

    fig = chart.build()
    if save:
        fig.savefig(save, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig


def plot_compare_netvalue(
    results: list,
    title: str = "多股票净值对比",
    save: str | None = None,
) -> plt.Figure:
    """多股票净值对比图。results 是 AnalyzerResult 列表。"""
    fig, ax = plt.subplots(figsize=(14, 7))
    colors = _pick_colors(len(results))

    for r, color in zip(results, colors):
        if r is None or r.df_daily.empty:
            continue
        df = r.df_daily
        if "net_value" not in df.columns:
            continue
        x = np.arange(len(df))
        ax.plot(x, df["net_value"].values,
                color=color, linewidth=1.2, label=f"{r.code} {r.name}")

    ax.axhline(y=1.0, color="gray", linewidth=0.5, linestyle="--", alpha=0.5)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.tick_params(labelsize=9)

    # 日期标签 — 取第一只股票的 trade_date 列
    if results and results[0] and not results[0].df_daily.empty:
        df0 = results[0].df_daily
        if "trade_date" in df0.columns:
            dates = pd.to_datetime(df0["trade_date"])
            n = len(dates)
            if n >= 2:
                total_days = (dates.iloc[-1] - dates.iloc[0]).days
                n_ticks = min(12, n)
                step = max(1, n // n_ticks)
                x = np.arange(n)
                fmt = "%Y-%m" if total_days > 365 else "%m-%d"
                ax.set_xticks(x[::step])
                ax.set_xticklabels([d.strftime(fmt) for d in dates.iloc[::step]], fontsize=8)
                ax.set_xlim(x[0], x[-1])

    fig.tight_layout()
    if save:
        fig.savefig(save, dpi=150, bbox_inches="tight")
        plt.close(fig)
    return fig
