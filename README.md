# GBP Crypto Consensus — free starter

A mobile-friendly research dashboard for Kraken GBP spot markets.

## What it does
- Reads public Kraken market data (no API key).
- Shows a shortlist of GBP spot markets and hourly price history.
- Runs five separately labelled analysis agents for 24h and 7d horizons.
- Requires unanimous agreement in the decision logic.
- Does **not** place orders, connect to an account, or store credentials.

## Important limitations
This is an experimental starter, not a profitable trading system.
- The fundamentals and news agents deliberately vote HOLD until real, verifiable data feeds are connected.
- The risk manager is deliberately observation-only and votes HOLD.
- Therefore this version will produce NO TRADE. This is intentional: do not weaken the unanimity rule just to generate trades.
- The pair scan is bounded and may not cover every Kraken GBP pair. Kraken API availability, rate limits and pair naming can change.
- Free hosting may sleep. This is not a guaranteed hourly background service.

## Run from a browser-based Python workspace
1. Create a free account with a Python hosting service that supports Streamlit (check its current free-tier limits).
2. Upload `app.py` and `requirements.txt`.
3. Set the run command to: `streamlit run app.py --server.port 8501 --server.address 0.0.0.0`
4. Open the app URL on your iPhone and add it to your Home Screen if desired.

## Run locally
```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Safety roadmap before any real-money use
1. Add trusted, documented fundamentals and news sources.
2. Validate each agent independently against historical, out-of-sample data.
3. Add fees, spread, slippage, position sizing and explicit stop/invalidation rules.
4. Paper trade for at least 90 days and 100+ hypothetical decisions.
5. Only then consider a read-only exchange connection. Never grant withdrawal permissions.
6. Keep manual approval required for every order. No automated execution in this project.

No financial, trading or profit guarantees are made.
