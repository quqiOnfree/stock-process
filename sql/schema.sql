-- ============================================================
-- 股票数据处理流水线 — 数据库 DDL（参考用）
-- db.py 启动时会自动建表，此文件仅供手动查阅
-- ============================================================

-- 枚举类型（幂等）
DO $$ BEGIN
    CREATE TYPE adjustflag_enum AS ENUM ('backward', 'forward', 'unadjusted');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tradestatus_enum AS ENUM ('suspended', 'normal');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE isst_enum AS ENUM ('no', 'yes');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- 日线 K 线数据
CREATE TABLE IF NOT EXISTS daily_kline (
    code            TEXT NOT NULL,
    trade_date      DATE NOT NULL,
    open            DOUBLE PRECISION,
    high            DOUBLE PRECISION,
    low             DOUBLE PRECISION,
    close           DOUBLE PRECISION,
    preclose        DOUBLE PRECISION,
    volume          DOUBLE PRECISION,
    amount          DOUBLE PRECISION,
    adjustflag      adjustflag_enum NOT NULL,   -- 'backward' | 'forward' | 'unadjusted'
    turn            DOUBLE PRECISION,           -- 换手率(%), 停牌时为 NULL
    tradestatus     tradestatus_enum,           -- 'suspended' | 'normal'
    pct_chg         DOUBLE PRECISION,           -- 涨跌幅(%)
    pe_ttm          DOUBLE PRECISION,           -- 市盈率(TTM)
    pb_mrq          DOUBLE PRECISION,           -- 市净率(MRQ)
    ps_ttm          DOUBLE PRECISION,           -- 市销率(TTM)
    pcf_ncf_ttm     DOUBLE PRECISION,           -- 市现率(TTM)
    is_st           isst_enum,                  -- 'no' | 'yes'
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_daily_kline PRIMARY KEY (code, trade_date, adjustflag)
);

CREATE INDEX IF NOT EXISTS idx_daily_code_date
    ON daily_kline (code, trade_date);

-- 财报数据
CREATE TABLE IF NOT EXISTS financial_data (
    code                        TEXT NOT NULL,
    pub_date                    DATE,       -- 公告日期
    stat_date                   DATE NOT NULL,  -- 财报截止日期
    -- 盈利能力
    roe_avg             DOUBLE PRECISION,
    np_margin           DOUBLE PRECISION,
    gp_margin           DOUBLE PRECISION,
    net_profit          DOUBLE PRECISION,
    eps_ttm             DOUBLE PRECISION,
    mb_revenue          DOUBLE PRECISION,
    total_share         DOUBLE PRECISION,
    liqa_share          DOUBLE PRECISION,
    -- 营运能力
    nr_turn_ratio       DOUBLE PRECISION,
    nr_turn_days        DOUBLE PRECISION,
    inv_turn_ratio      DOUBLE PRECISION,
    inv_turn_days       DOUBLE PRECISION,
    ca_turn_ratio       DOUBLE PRECISION,
    asset_turn_ratio    DOUBLE PRECISION,
    -- 成长能力
    yoy_equity          DOUBLE PRECISION,
    yoy_asset           DOUBLE PRECISION,
    yoy_ni              DOUBLE PRECISION,
    yoy_eps_basic       DOUBLE PRECISION,
    yoy_pni             DOUBLE PRECISION,
    -- 偿债能力
    current_ratio       DOUBLE PRECISION,
    quick_ratio         DOUBLE PRECISION,
    cash_ratio          DOUBLE PRECISION,
    yoy_liability       DOUBLE PRECISION,
    liability_to_asset  DOUBLE PRECISION,
    asset_to_equity     DOUBLE PRECISION,
    -- 现金流量
    ca_to_asset                 DOUBLE PRECISION,
    nca_to_asset                DOUBLE PRECISION,
    tangible_asset_to_asset     DOUBLE PRECISION,
    ebit_to_interest            DOUBLE PRECISION,
    cfo_to_or                   DOUBLE PRECISION,
    cfo_to_np                   DOUBLE PRECISION,
    cfo_to_gr                   DOUBLE PRECISION,
    -- 杜邦分析
    dupont_roe          DOUBLE PRECISION,
    dupont_asset_sto_equity     DOUBLE PRECISION,
    dupont_asset_turn   DOUBLE PRECISION,
    dupont_pnitoni      DOUBLE PRECISION,
    dupont_nitogr       DOUBLE PRECISION,
    dupont_tax_burden   DOUBLE PRECISION,
    dupont_int_burden   DOUBLE PRECISION,
    dupont_ebittogr     DOUBLE PRECISION,
    --
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_financial_data PRIMARY KEY (code, stat_date)
);

CREATE INDEX IF NOT EXISTS idx_financial_code
    ON financial_data (code, stat_date);

-- 行业分类（申万标准，截面参考数据）
CREATE TABLE IF NOT EXISTS stock_industry (
    code                    TEXT NOT NULL,
    name                    TEXT,
    industry                TEXT,
    industry_classification TEXT,
    update_date             DATE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT pk_stock_industry PRIMARY KEY (code)
);
