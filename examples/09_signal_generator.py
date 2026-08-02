"""示例 09：调仓信号生产 — 输出本期该买什么、卖什么。

用法:
    uv run python examples/09_signal_generator.py              # 用今天日期
    uv run python examples/09_signal_generator.py 2026-07-26   # 指定日期

输出:
    控制台: 因子权重、目标持仓 Top 20、调仓清单（买入/卖出/不变）、换手率
    文件:
        logs/signal_target_YYYY-MM-DD.csv     — 目标持仓明细
        logs/signal_trades_YYYY-MM-DD.csv     — 调仓清单
        logs/current_holdings.json            — 持仓状态（跨期复用）
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from loguru import logger

from src.config import load_config
from src.db import StockDB
from src.factor import FactorCalculator

# ── 选股参数 ─────────────────────────────────────────
TOP_N = 20
INDUSTRY_CAP = 5       # 单行业最多 5 只
BUFFER_BUY_RANK = 20   # 排名 ≤ 20 强制买入
BUFFER_SELL_RANK = 30  # 排名 > 30 强制卖出
USE_IC_IR = True
ADJUSTFLAG = "backward"

HOLDINGS_FILE = Path("logs/current_holdings.json")


def _resolve_industry(scores: pd.DataFrame, code: str) -> str:
    """解析行业标签，NaN → '__unknown__'."""
    if "industry" not in scores.columns:
        return "__unknown__"
    ind = scores.loc[code, "industry"]
    if isinstance(ind, float) and pd.isna(ind):
        return "__unknown__"
    return ind


def select_portfolio(
    scores: pd.DataFrame,
    prev_holdings: dict[str, float],
    top_n: int = TOP_N,
    industry_cap: int = INDUSTRY_CAP,
    buffer_buy_rank: int = BUFFER_BUY_RANK,
    buffer_sell_rank: int = BUFFER_SELL_RANK,
) -> tuple[dict[str, float], dict[str, str]]:
    """选股 + 赋权。返回 (目标持仓 {code: weight}, 调仓动作 {code: action})。

    管线: buffer keep → 行业上限 → 逐行选股 → 等权
    """
    ranked = scores.sort_values("composite", ascending=False)
    has_ind = "industry" in scores.columns
    use_buffer = prev_holdings and buffer_sell_rank > 0

    # ── 卖出缓冲：保留排名在阈值内的旧持仓 ──
    keep: dict[str, float] = {}
    if use_buffer:
        for c, w in prev_holdings.items():
            if c not in ranked.index:
                continue  # 退市/停牌
            pos = ranked.index.get_loc(c)
            if pos < buffer_sell_rank:
                keep[c] = w

    # ── 买入缓冲：Top-N 强制买入（无视行业上限）──
    if use_buffer and buffer_buy_rank > 0:
        for code in ranked.index:
            if len(keep) >= top_n:
                break
            pos = ranked.index.get_loc(code)
            if pos < buffer_buy_rank and code not in keep:
                keep[code] = 0.0

    # ── 行业上限计数 ──
    ind_count: dict[str, int] = {}
    for c in keep:
        if has_ind and industry_cap > 0:
            ind = _resolve_industry(scores, c)
            ind_count[ind] = ind_count.get(ind, 0) + 1

    # ── 逐行选股 ──
    selected: dict[str, float] = dict(keep)
    for code in ranked.index:
        if len(selected) >= top_n:
            break
        if code in selected:
            continue
        if has_ind and industry_cap > 0:
            ind = _resolve_industry(scores, code)
            if ind_count.get(ind, 0) >= industry_cap:
                continue
            ind_count[ind] = ind_count.get(ind, 0) + 1
        selected[code] = 0.0

    # ── 强制补足 ──
    if len(selected) < top_n:
        for code in ranked.index:
            if len(selected) >= top_n:
                break
            if code not in selected:
                selected[code] = 0.0

    # ── 等权 ──
    n = len(selected)
    target = {c: 1.0 / n for c in selected}

    # ── 判断动作 ──
    actions: dict[str, str] = {}
    all_codes = set(target.keys()) | set(prev_holdings.keys())
    for code in all_codes:
        in_target = code in target
        in_prev = code in prev_holdings
        if in_target and in_prev:
            actions[code] = "hold"
        elif in_target and not in_prev:
            actions[code] = "buy"
        elif not in_target and in_prev:
            actions[code] = "sell"

    return target, actions


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else pd.Timestamp.now().strftime("%Y-%m-%d")
    config = load_config()
    db = StockDB(config.database)

    logger.info("=" * 60)
    logger.info(f"  调仓信号生产 [{date}]")
    logger.info("=" * 60)

    # ── 1. 因子计算 ──
    logger.info("运行因子计算...")
    calc = FactorCalculator(
        db, date,
        adjustflag=ADJUSTFLAG,
        use_ic_ir=USE_IC_IR,
        ic_ir_lookback=12,
        ic_ir_decay=0.82,
    )
    scores = calc.run(financials_as_of=date)
    if scores.empty:
        logger.error("因子计算无结果！请检查数据库数据。")
        db.close()
        return

    logger.info(f"  {len(scores)} 只股票完成打分")

    # ── 2. 加载当前持仓 ──
    prev_holdings: dict[str, float] = {}
    if HOLDINGS_FILE.exists():
        prev_holdings = json.loads(HOLDINGS_FILE.read_text("utf-8"))
        logger.info(f"当前持仓: {len(prev_holdings)} 只")
    else:
        logger.info("无持仓文件，视为首次建仓")

    # ── 3. 选股 ──
    target, actions = select_portfolio(scores, prev_holdings)

    # ── 4. 打印报告 ──
    # 因子权重
    print(f"\n{'='*60}")
    print(f"  因子权重 [{date}]")
    print(f"{'='*60}")
    for f, w in sorted(calc.weights.items(), key=lambda x: -x[1]):
        print(f"  {f:<12s}: {w:.1%}")

    # 目标持仓
    has_name = "name" in scores.columns
    has_ind = "industry" in scores.columns
    print(f"\n{'='*60}")
    print(f"  目标持仓 [{date}] — Top {len(target)}")
    print(f"{'='*60}")
    print(f"  {'代码':<12s} {'名称':<10s} {'行业':<10s} {'得分':>6s}  {'权重':>6s}  {'动作':>4s}")
    print(f"  {'-'*54}")
    for code, w in sorted(target.items(), key=lambda x: -x[1]):
        name = scores.loc[code, "name"] if has_name and code in scores.index else ""
        ind = scores.loc[code, "industry"] if has_ind and code in scores.index else ""
        comp = scores.loc[code, "composite"] if code in scores.index else 0
        action = actions.get(code, "?")
        action_cn = {"buy": "买入", "sell": "卖出", "hold": "持有"}.get(action, action)
        print(f"  {code:<12s} {name:<10s} {ind:<10s} {comp:>6.3f}  {w:>6.1%}  {action_cn:>4s}")

    # 调仓清单
    buys = [(c, target[c]) for c in actions if actions[c] == "buy"]
    sells = [(c, prev_holdings[c]) for c in actions if actions[c] == "sell"]
    print(f"\n  买入 {len(buys)} 只 / 卖出 {len(sells)} 只 / 持有 {len(target) - len(buys)} 只")

    # 换手率
    all_codes = set(target.keys()) | set(prev_holdings.keys())
    turnover = 0.0
    for code in all_codes:
        old_w = prev_holdings.get(code, 0.0)
        new_w = target.get(code, 0.0)
        turnover += abs(new_w - old_w)
    turnover /= 2
    print(f"  预计单边换手率: {turnover:.1%}")

    # ── 5. 保存文件 ──
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    # 目标持仓
    target_rows = []
    for code, w in target.items():
        target_rows.append({
            "code": code,
            "name": scores.loc[code, "name"] if has_name and code in scores.index else "",
            "industry": scores.loc[code, "industry"] if has_ind and code in scores.index else "",
            "composite": float(scores.loc[code, "composite"]) if code in scores.index else 0,
            "rank": int(scores.loc[code, "rank"]) if code in scores.index else 0,
            "weight": w,
        })
    pd.DataFrame(target_rows).to_csv(
        logs_dir / f"signal_target_{date}.csv",
        index=False, float_format="%.4f", encoding="utf-8-sig",
    )
    logger.info(f"目标持仓已保存: logs/signal_target_{date}.csv")

    # 调仓清单
    trade_rows = []
    for code in actions:
        if actions[code] == "hold":
            continue
        trade_rows.append({
            "code": code,
            "name": scores.loc[code, "name"] if has_name and code in scores.index else "",
            "action": actions[code],
            "old_weight": prev_holdings.get(code, 0.0),
            "new_weight": target.get(code, 0.0),
            "weight_change": target.get(code, 0.0) - prev_holdings.get(code, 0.0),
        })
    if trade_rows:
        pd.DataFrame(trade_rows).to_csv(
            logs_dir / f"signal_trades_{date}.csv",
            index=False, float_format="%.4f", encoding="utf-8-sig",
        )
        logger.info(f"调仓清单已保存: logs/signal_trades_{date}.csv")

    # 更新持仓状态
    HOLDINGS_FILE.write_text(json.dumps(target, ensure_ascii=False, indent=2), "utf-8")
    logger.info(f"持仓状态已更新: {HOLDINGS_FILE}")

    db.close()
    print("\nDone!")


if __name__ == "__main__":
    main()
