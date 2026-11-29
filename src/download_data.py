"""Download or refresh every public dataset used in the cost of capital work.

Run from the project folder:

    python src/download_data.py

What it saves (all in data/raw/, which is not pushed to GitHub):
  * daily prices for Novartis, market indices and 12 pharma peers (Yahoo Finance)
  * peer market cap and total debt snapshot (Yahoo Finance)
  * FX rates used to convert peer debt to USD
  * US Treasury daily par yield curve for the current year
  * FRED series: Treasury yields, ICE BofA corporate yields and spreads,
    breakeven inflation, Swiss 10-year yield
  * Damodaran datasets: industry betas, industry WACC, rating spreads,
    country risk premiums

After running it, update the values in data/sources.csv that changed
(price, yields, ERP) and rerun notebooks/03_cost_of_capital.ipynb.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
HEADERS = {"User-Agent": "Mozilla/5.0 (research data download)"}

PRICE_TICKERS = [
    "NVS",       # Novartis ADR, NYSE, USD
    "NOVN.SW",   # Novartis ordinary share, SIX Swiss Exchange, CHF
    "^GSPC",     # S&P 500 price index
    "SPY",       # S&P 500 ETF, used for total returns
    "ACWI",      # iShares MSCI ACWI ETF, global market proxy in USD
    "URTH",      # iShares MSCI World ETF, developed markets in USD
    "^SSMI",     # Swiss Market Index
]
PEERS = ["LLY", "JNJ", "MRK", "ABBV", "PFE", "BMY", "AMGN", "AZN", "GSK", "SNY", "NVO", "RHHBY"]
FX_PAIRS = ["EURUSD=X", "GBPUSD=X", "CHFUSD=X", "DKKUSD=X"]

FRED_SERIES = {
    "DGS10": "10-year Treasury constant maturity",
    "DGS20": "20-year Treasury constant maturity",
    "DGS30": "30-year Treasury constant maturity",
    "DFII10": "10-year TIPS real yield",
    "T10YIE": "10-year breakeven inflation",
    "BAMLC0A1CAAAEY": "ICE BofA AAA US Corporate effective yield",
    "BAMLC0A2CAAEY": "ICE BofA AA US Corporate effective yield",
    "BAMLC0A3CAEY": "ICE BofA A US Corporate effective yield",
    "BAMLC0A2CAA": "ICE BofA AA US Corporate option-adjusted spread",
    "IRLTLT01CHM156N": "Switzerland long-term government bond yield (OECD)",
}

DAMODARAN_FILES = ["betas", "betaGlobal", "wacc", "waccGlobal", "ratings", "ctryprem"]


def file_name(ticker: str) -> str:
    return ticker.replace("^", "").replace(".", "_")


def download_prices(end: str) -> None:
    for t in PRICE_TICKERS + PEERS:
        df = yf.download(t, start="2016-01-01", end=end, auto_adjust=False, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.to_csv(RAW / f"prices_{file_name(t)}_daily.csv")
        print(f"prices  {t:8s} {df.index.min().date()} to {df.index.max().date()}")


def download_peer_snapshot(stamp: str) -> None:
    keys = ["shortName", "marketCap", "totalDebt", "totalCash", "beta", "currency", "financialCurrency"]
    snap = {t: {k: yf.Ticker(t).info.get(k) for k in keys} for t in PEERS}
    (RAW / f"peer_yahoo_snapshot_{stamp}.json").write_text(json.dumps(snap, indent=1))
    print(f"peers   snapshot saved for {len(snap)} companies")


def download_fx(stamp: str) -> None:
    rows = []
    for pair in FX_PAIRS:
        df = yf.download(pair, period="1mo", auto_adjust=False, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        rows.append({"pair": pair.replace("=X", ""), "date": df.index[-1].date(),
                     "rate": round(float(df["Close"].iloc[-1]), 5)})
    pd.DataFrame(rows).to_csv(RAW / f"fx_rates_{stamp}.csv", index=False)
    print("fx      saved")


def download_treasury(year: int) -> None:
    url = (
        "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
        f"daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
        f"&field_tdr_date_value={year}&page&_format=csv"
    )
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    (RAW / f"treasury_par_yield_curve_{year}.csv").write_bytes(r.content)
    print(f"treasury {year} par yield curve saved")


def download_fred() -> None:
    for series in FRED_SERIES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=2021-01-01"
        r = requests.get(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        (RAW / f"fred_{series}.csv").write_bytes(r.content)
        last = r.text.strip().splitlines()[-1]
        print(f"fred    {series:16s} last: {last}")


def download_damodaran() -> None:
    folder = RAW / "damodaran"
    folder.mkdir(exist_ok=True)
    for name in DAMODARAN_FILES:
        url = f"https://pages.stern.nyu.edu/~adamodar/pc/datasets/{name}.xls"
        r = requests.get(url, headers=HEADERS, timeout=120)
        r.raise_for_status()
        (folder / f"{name}.xls").write_bytes(r.content)
        print(f"damodaran {name}.xls saved")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    today = date.today()
    # yfinance treats 'end' as exclusive, so pass tomorrow's date to include today
    end = (pd.Timestamp(today) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    stamp = today.isoformat()
    download_prices(end)
    download_peer_snapshot(stamp)
    download_fx(stamp)
    download_treasury(today.year)
    download_fred()
    download_damodaran()
    print("\nDone. Update data/sources.csv for any input that changed, then rerun notebook 03.")
