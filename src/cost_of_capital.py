"""Cost of capital helpers for the Novartis equity research project.

Used by notebooks/03_cost_of_capital.ipynb and app.py so that the notebook,
the dashboard and the Excel model all run on the same calculations.

All rates are decimals (0.0494 means 4.94%). All money values are USD millions.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

# Sandoz was spun off from Novartis on 4 October 2023. The NVS price series
# shows a step down that day which is a distribution to shareholders, not a
# market move, so the return period that contains it is dropped.
SPIN_OFF_DATES = {"NVS": ["2023-10-04"]}


# Data loading
def load_prices(ticker: str, column: str = "Adj Close") -> pd.Series:
    """Daily prices saved by the download step (data/raw/prices_<ticker>_daily.csv)."""
    name = ticker.replace("^", "").replace(".", "_")
    df = pd.read_csv(RAW / f"prices_{name}_daily.csv", index_col=0, parse_dates=True)
    s = pd.to_numeric(df[column], errors="coerce").dropna()
    s.name = ticker
    return s


def period_returns(prices: pd.Series, freq: str) -> pd.Series:
    """Simple returns at weekly ('W-FRI') or monthly ('ME') frequency.

    The last available price in each week or month is used, which matches how
    Bloomberg's BETA function samples prices.
    """
    p = prices.resample(freq).last().dropna()
    return p.pct_change().dropna()


def drop_event_periods(returns: pd.Series, dates: list[str], freq: str) -> pd.Series:
    """Remove the return periods that contain corporate events such as spin-offs."""
    if not dates:
        return returns
    labels = pd.Series(1, index=pd.to_datetime(dates)).resample(freq).sum().index
    return returns.drop(labels, errors="ignore")


# Beta
def regression_beta(stock: pd.Series, market: pd.Series) -> dict:
    """Ordinary least squares regression of stock returns on market returns."""
    df = pd.concat([stock, market], axis=1, join="inner").dropna()
    df.columns = ["stock", "market"]
    X = sm.add_constant(df["market"])
    fit = sm.OLS(df["stock"], X).fit()
    beta = fit.params["market"]
    se = fit.bse["market"]
    return {
        "raw_beta": beta,
        "std_error": se,
        "ci_low_95": beta - 1.96 * se,
        "ci_high_95": beta + 1.96 * se,
        "r_squared": fit.rsquared,
        "correlation": df["stock"].corr(df["market"]),
        "observations": int(fit.nobs),
        "start": df.index.min().date(),
        "end": df.index.max().date(),
    }


def blume_adjusted(raw_beta: float) -> float:
    """Blume (1971) adjustment, the default 'Adjusted Beta' shown by Bloomberg."""
    return 0.67 * raw_beta + 0.33


def estimate_beta(
    stock_ticker: str,
    market_ticker: str,
    years: int,
    freq: str,
    end: str,
    price_column: str = "Adj Close",
) -> dict:
    """Beta of one stock against one market index over a fixed look-back window."""
    # Keep exactly 52 weekly or 12 monthly returns per year, counted back from
    # the valuation date (2 years weekly = 104 returns, as on Bloomberg).
    n_periods = years * (52 if freq.startswith("W") else 12)
    end_ts = pd.Timestamp(end)
    s = load_prices(stock_ticker, price_column).loc[:end_ts]
    m = load_prices(market_ticker, price_column).loc[:end_ts]
    rs = period_returns(s, freq).iloc[-n_periods:]
    rm = period_returns(m, freq).iloc[-n_periods:]
    rs = drop_event_periods(rs, SPIN_OFF_DATES.get(stock_ticker, []), freq)
    out = regression_beta(rs, rm)
    out["adjusted_beta"] = blume_adjusted(out["raw_beta"])
    out.update(
        {
            "stock": stock_ticker,
            "market": market_ticker,
            "window_years": years,
            "frequency": "weekly" if freq.startswith("W") else "monthly",
            "price_basis": "total return" if price_column == "Adj Close" else "price only",
        }
    )
    return out


def rolling_beta(
    stock_ticker: str, market_ticker: str, window_weeks: int = 104, price_column: str = "Adj Close"
) -> pd.Series:
    """Rolling weekly beta, used to show how the estimate drifts over time."""
    rs = period_returns(load_prices(stock_ticker, price_column), "W-FRI")
    rs = drop_event_periods(rs, SPIN_OFF_DATES.get(stock_ticker, []), "W-FRI")
    rm = period_returns(load_prices(market_ticker, price_column), "W-FRI")
    df = pd.concat([rs, rm], axis=1, join="inner").dropna()
    df.columns = ["s", "m"]
    cov = df["s"].rolling(window_weeks).cov(df["m"])
    var = df["m"].rolling(window_weeks).var()
    return (cov / var).dropna().rename(f"{stock_ticker} vs {market_ticker}")


# Leverage
def unlever_beta(levered_beta: float, debt_to_equity: float, tax_rate: float) -> float:
    """Hamada: beta_u = beta_L / (1 + (1 - t) * D/E)."""
    return levered_beta / (1 + (1 - tax_rate) * debt_to_equity)


def relever_beta(unlevered: float, debt_to_equity: float, tax_rate: float) -> float:
    """Hamada: beta_L = beta_u * (1 + (1 - t) * D/E)."""
    return unlevered * (1 + (1 - tax_rate) * debt_to_equity)


# WACC
def cost_of_equity(rf: float, beta: float, erp: float, crp: float = 0.0) -> float:
    """CAPM, with an optional country risk premium scaled by beta."""
    return rf + beta * (erp + crp)


def wacc(
    equity_value: float,
    debt_value: float,
    cost_equity: float,
    pre_tax_cost_debt: float,
    tax_rate: float,
) -> dict:
    total = equity_value + debt_value
    we = equity_value / total
    wd = debt_value / total
    after_tax_kd = pre_tax_cost_debt * (1 - tax_rate)
    return {
        "weight_equity": we,
        "weight_debt": wd,
        "after_tax_cost_debt": after_tax_kd,
        "wacc": we * cost_equity + wd * after_tax_kd,
    }


def wacc_grid(
    base: dict, betas: list[float], erps: list[float]
) -> pd.DataFrame:
    """WACC for every beta and ERP pair, holding the other inputs at base values."""
    rows = {}
    for b in betas:
        rows[b] = {}
        for e in erps:
            ke = cost_of_equity(base["rf"], b, e)
            rows[b][e] = wacc(
                base["equity_value"], base["debt_value"], ke, base["kd"], base["tax_rate"]
            )["wacc"]
    grid = pd.DataFrame(rows).T
    grid.index.name = "beta"
    grid.columns.name = "erp"
    return grid


# Inputs
def load_register(path: Path | None = None) -> tuple[pd.DataFrame, dict]:
    """Read data/sources.csv and return (table, {variable: value}).

    Values with unit '%' are converted to decimals so 4.94 becomes 0.0494.
    Text values (for example the credit rating) are kept as text.
    """
    path = path or ROOT / "data" / "sources.csv"
    reg = pd.read_csv(path, dtype={"value": str})
    values = {}
    for _, r in reg.iterrows():
        try:
            v = float(r["value"])
            if str(r["unit"]).strip() == "%":
                v = v / 100
        except ValueError:
            v = r["value"]
        values[r["variable"]] = v
    return reg, values


def latest_file(pattern: str) -> Path:
    """Most recent file in data/raw matching a pattern such as 'fx_rates_*.csv'."""
    files = sorted(RAW.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No file matching {pattern} in {RAW}. Run src/download_data.py")
    return files[-1]


# Debt
def bond_yield(price_pct: float, coupon: float, years: float, freq: int = 2) -> float:
    """Yield to maturity of a plain fixed-coupon bond, quoted per year.

    price_pct is the price in % of par (99.719), coupon is a decimal (0.049).
    """
    from scipy.optimize import brentq

    n = int(round(years * freq))
    c = coupon / freq * 100

    def pv(y):
        r = y / freq
        t = np.arange(1, n + 1)
        return np.sum(c / (1 + r) ** t) + 100 / (1 + r) ** n - price_pct

    return brentq(pv, -0.05, 0.5)


# Country risk
DAMODARAN_REGION_MAP = {
    # Novartis reporting region: Damodaran regions it maps to
    "Europe": ["Western Europe"],
    "Asia/Africa/Australasia": ["Asia", "Africa", "Australia & New Zealand", "Middle East"],
    "Canada and Latin America": ["North America", "Central and South America", "Caribbean"],
}


def gdp_weighted_crp(ctryprem_path: Path) -> dict:
    """GDP-weighted Damodaran country risk premium for each Novartis sales region."""
    d = pd.read_excel(ctryprem_path, sheet_name="Regional breakdown", header=0)
    d.columns = ["country", "gdp", "rating", "cds", "default_spread", "erp", "crp", "tax", "region"]
    d = d.dropna(subset=["gdp", "crp"])
    out = {"United States": float(d.loc[d.country == "United States", "crp"].iloc[0])}
    for region, damodaran_regions in DAMODARAN_REGION_MAP.items():
        s = d[d.region.isin(damodaran_regions) & (d.country != "United States")]
        out[region] = float((s.gdp * s.crp).sum() / s.gdp.sum())
    return out
