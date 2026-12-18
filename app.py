import time
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st

BASE = "https://api.kraken.com/0/public"
HEADERS = {"User-Agent": "GBP-Crypto-Consensus-Starter/1.0"}

st.set_page_config(page_title="GBP Crypto Consensus", page_icon="📊", layout="wide")
st.title("GBP Crypto Consensus")
st.caption("Research and paper-trading dashboard · no orders are ever placed")

@st.cache_data(ttl=300)
def get_json(endpoint, params=None):
    r = requests.get(f"{BASE}/{endpoint}", params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    data = r.json()
    if data.get("error"):
        raise RuntimeError("; ".join(data["error"]))
    return data["result"]

@st.cache_data(ttl=900)
def get_gbp_pairs():
    pairs = get_json("AssetPairs")
    found = {}
    for key, meta in pairs.items():
        wsname = meta.get("wsname", "")
        altname = meta.get("altname", "")
        if wsname.endswith("/GBP") and meta.get("status") == "online":
            found[altname] = wsname
    return found

@st.cache_data(ttl=60)
def get_tickers(pair_csv):
    return get_json("Ticker", {"pair": pair_csv})

@st.cache_data(ttl=60)
def get_ohlc(pair, interval=60):
    result = get_json("OHLC", {"pair": pair, "interval": interval})
    key = next(k for k in result.keys() if k != "last")
    rows = result[key]
    df = pd.DataFrame(rows, columns=[
        "time", "open", "high", "low", "close", "vwap", "volume", "count"
    ])
    for c in ["open", "high", "low", "close", "vwap", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    return df

def ema(s, span):
    return s.ewm(span=span, adjust=False).mean()

def rsi(s, period=14):
    delta = s.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    return 100 - (100 / (1 + rs))

def technical_agent(df, horizon):
    close = df["close"]
    if len(close) < 50:
        return "HOLD", "Not enough hourly candles."
    fast, slow = ema(close, 12), ema(close, 36)
    current_rsi = rsi(close).iloc[-1]
    trend_up = fast.iloc[-1] > slow.iloc[-1] and close.iloc[-1] > slow.iloc[-1]
    trend_down = fast.iloc[-1] < slow.iloc[-1] and close.iloc[-1] < slow.iloc[-1]
    if trend_up and 42 <= current_rsi <= 70:
        return "BUY", f"EMA trend is positive; RSI {current_rsi:.0f}."
    if trend_down and current_rsi < 58:
        return "SELL", f"EMA trend is negative; RSI {current_rsi:.0f}."
    return "HOLD", f"Trend/RSI do not give a clear signal (RSI {current_rsi:.0f})."

def momentum_agent(df, horizon):
    close = df["close"]
    bars = 24 if horizon == "24h" else 168
    if len(close) <= bars:
        return "HOLD", f"Not enough candles for {horizon} momentum."
    change = (close.iloc[-1] / close.iloc[-1-bars] - 1) * 100
    recent = (close.iloc[-1] / close.iloc[-7] - 1) * 100
    if change > 2 and recent > 0:
        return "BUY", f"{horizon} return {change:.2f}%; latest 6h {recent:.2f}%."
    if change < -2 and recent < 0:
        return "SELL", f"{horizon} return {change:.2f}%; latest 6h {recent:.2f}%."
    return "HOLD", f"Momentum is mixed/weak: {horizon} {change:.2f}%, latest 6h {recent:.2f}%."

def fundamentals_agent(_df, _horizon):
    # No verified fundamentals feed is connected in this free starter.
    return "HOLD", "Fundamentals data source not connected; refusing to guess."

def news_agent(_df, _horizon):
    # No verified news/sentiment feed is connected in this free starter.
    return "HOLD", "News/sentiment feed not connected; refusing to guess."

def risk_agent(df, ticker, _horizon):
    close = df["close"]
    if len(close) < 50:
        return "HOLD", "Risk check failed: insufficient history."
    bid = float(ticker["b"][0])
    ask = float(ticker["a"][0])
    spread_pct = ((ask - bid) / ((ask + bid) / 2)) * 100 if bid > 0 else 999
    volume_24h = float(ticker["v"][1])
    if spread_pct > 1.0:
        return "HOLD", f"Risk veto: spread {spread_pct:.2f}% exceeds 1%."
    if volume_24h < 1:
        return "HOLD", "Risk veto: reported 24h base volume is too low."
    returns = close.pct_change().dropna()
    hourly_vol = returns.tail(168).std() * 100
    if pd.isna(hourly_vol) or hourly_vol > 3:
        return "HOLD", f"Risk veto: unusually high hourly volatility ({hourly_vol:.2f}%)."
    return "HOLD", f"Risk agent is observation-only in starter mode (spread {spread_pct:.2f}%)."

AGENTS = [
    ("Technical analyst", technical_agent),
    ("Momentum analyst", momentum_agent),
    ("Fundamentals analyst", fundamentals_agent),
    ("News & sentiment analyst", news_agent),
    ("Risk manager", risk_agent),
]

def run_analysis(pair, ticker, df, horizon):
    votes = []
    for name, fn in AGENTS:
        if name == "Risk manager":
            vote, reason = fn(df, ticker, horizon)
        else:
            vote, reason = fn(df, horizon)
        votes.append({"Agent": name, "Vote": vote, "Reason": reason})
    decision = votes[0]["Vote"] if all(v["Vote"] == votes[0]["Vote"] for v in votes) else "NO TRADE"
    if decision not in ("BUY", "SELL"):
        decision = "NO TRADE"
    return decision, votes

st.warning(
    "Starter safety mode: this app only analyses public data. It cannot place trades. "
    "The fundamentals, news and risk agents intentionally HOLD until suitable data/risk "
    "rules are configured, so unanimous BUY/SELL signals are currently blocked."
)

with st.sidebar:
    st.header("Settings")
    max_pairs = st.slider("GBP pairs to scan (top by reported volume)", 5, 40, 15)
    st.caption("Hourly candles; refresh manually. Free hosting may sleep and is not guaranteed to run hourly.")
    if st.button("Refresh market data"):
        st.cache_data.clear()
        st.rerun()

try:
    pairs = get_gbp_pairs()
    if not pairs:
        st.error("Kraken did not return any online GBP spot pairs.")
        st.stop()

    # Kraken Ticker accepts a comma-separated list. Querying all available pairs may be
    # large, so scan a bounded set alphabetically in this starter.
    all_pair_names = list(pairs.keys())
    candidate_names = all_pair_names[:max_pairs]
    tickers = get_tickers(",".join(candidate_names))

    ranked = []
    for key, t in tickers.items():
        vol = float(t["v"][1])
        ranked.append((key, vol, t))
    ranked.sort(key=lambda x: x[1], reverse=True)
    selected = ranked[:max_pairs]

    rows = []
    details = {}
    progress = st.progress(0)
    status = st.empty()
    for i, (pair, volume, ticker) in enumerate(selected):
        status.write(f"Loading {pairs.get(pair, pair)} ({i+1}/{len(selected)})…")
        try:
            df = get_ohlc(pair, 60)
            if len(df) < 170:
                continue
            details[pair] = (ticker, df)
            rows.append({
                "Pair": pairs.get(pair, pair),
                "Last price (GBP)": float(ticker["c"][0]),
                "24h base volume": volume,
            })
        except Exception:
            pass
        progress.progress((i + 1) / max(1, len(selected)))
    progress.empty()
    status.empty()

    st.caption(f"Last data refresh: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    if not rows:
        st.error("Could not load enough market history. Try refreshing shortly.")
        st.stop()

    table = pd.DataFrame(rows).sort_values("24h base volume", ascending=False)
    st.subheader("GBP spot markets")
    st.dataframe(table, use_container_width=True, hide_index=True)

    options = {pairs[p]: p for p in details}
    chosen_label = st.selectbox("Inspect a market", list(options.keys()))
    chosen = options[chosen_label]
    ticker, df = details[chosen]

    st.subheader(f"Agent consensus: {chosen_label}")
    for horizon in ["24h", "7d"]:
        decision, votes = run_analysis(chosen, ticker, df, horizon)
        st.markdown(f"**{horizon} outlook: {decision}**")
        st.dataframe(pd.DataFrame(votes), use_container_width=True, hide_index=True)

    st.line_chart(df.set_index("time")["close"].tail(168))
    st.caption("Price history is not a guaranteed forecast. Signals are experimental and may be wrong.")

except Exception as e:
    st.error(f"Could not load Kraken public data: {e}")
    st.info("Check your internet connection and try again. Kraken public endpoints may occasionally be unavailable.")
