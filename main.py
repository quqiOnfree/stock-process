"""股票数据处理流水线 — 一键入口。

用法:
    uv run python main.py

首次使用请先修改 config.yaml 中的数据库连接信息。
"""

import sys

from loguru import logger

from src.config import load_config
from src.pipeline import StockPipeline
from stocks import get_stocks


def main():
    # 加载配置
    try:
        config = load_config("config.yaml")
    except FileNotFoundError as e:
        logger.error(f"配置文件未找到: {e}")
        logger.info("请确保 config.yaml 文件存在于项目根目录")
        sys.exit(1)
    except Exception as e:
        logger.error(f"配置加载失败: {e}")
        sys.exit(1)

    # 配置日志
    logger.remove()
    logger.add(
        sys.stderr,
        level=config.logging.level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <7} | {message}",
        colorize=True,
    )
    logger.add(
        "logs/pipeline.log",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <7} | {name}:{function}:{line} | {message}",
        rotation="10 MB",
        retention="7 days",
        encoding="utf-8",
    )

    # 获取股票清单
    stocks = get_stocks()
    if not stocks:
        logger.warning("股票清单为空！请在 stocks.py 的 get_stocks() 中添加股票")
        sys.exit(0)

    # 运行流水线
    pipeline = StockPipeline(config, stocks)
    pipeline.run()


if __name__ == "__main__":
    main()
