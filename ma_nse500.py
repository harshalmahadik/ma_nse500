# ...existing code...
import streamlit as st
import pandas as pd
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import io

st.set_page_config(page_title="NSE500 SMA Scanner", layout="wide")

@st.cache_data(ttl=3600)
def get_nse500_list():
    url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
    df = pd.read_csv(url)
    return [s + ".NS" for s in df["Symbol"].to_list()]

@st.cache_data(ttl=3600)
def fetch_hist(symbol: str, period: str = "3y", interval: str = "1d"):
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        if isinstance(df, pd.DataFrame) and not df.empty:
            df = df.reset_index()
            df['Symbol'] = symbol
            return df
    except Exception:
        return None
    return None

def fetch_all(symbols, period, interval, max_workers):
    results = {}
    progress_bar = st.progress(0)
    status = st.empty()
    total = len(symbols)
    done = 0
    with ThreadPoolExecutor(max_workers=max_workers) as exe:
        futures = {exe.submit(fetch_hist, s, period, interval): s for s in symbols}
        for fut in as_completed(futures):
            sym = futures[fut]
            try:
                df = fut.result()
            except Exception:
                df = None
            if isinstance(df, pd.DataFrame) and not df.empty:
                results[sym] = df
            done += 1
            progress_bar.progress(done / total)
            status.text(f"Fetched {done}/{total}: {sym}")
    status.text("Completed fetch")
    return results

# Sidebar - inputs
with st.sidebar:
    st.title("Settings")
    period_preset = st.selectbox("History period (preset)", ["6mo", "1y", "2y", "3y", "5y"], index=3)
    custom_period = st.text_input("Custom period (optional, e.g. 18mo or 2y)", value="")
    period = custom_period.strip() if custom_period.strip() else period_preset

    interval = st.selectbox("Interval", ["1d", "1wk", "1mo"], index=0)
    threads = st.slider("Max threads", min_value=1, max_value=20, value=8)

    st.markdown("### SMA windows (enter three integers)")
    sma_1 = st.number_input("SMA A (short)", min_value=2, max_value=2000, value=14, step=1)
    sma_2 = st.number_input("SMA B (mid)", min_value=2, max_value=2000, value=50, step=1)
    sma_3 = st.number_input("SMA C (long)", min_value=2, max_value=2000, value=200, step=1)

    run = st.button("Fetch and Scan")

# Run scan
if run:
    st.session_state['scan'] = False  # reset while running
    symbols = get_nse500_list()
    st.info(f"Fetching {len(symbols)} symbols (this can take several minutes)...")
    hist_by_symbol = fetch_all(symbols, period, interval, threads)

    bad = [k for k, v in hist_by_symbol.items() if not (isinstance(v, pd.DataFrame) and not v.empty)]
    valid = {k: v for k, v in hist_by_symbol.items() if isinstance(v, pd.DataFrame) and not v.empty}

    if not valid:
        st.error("No valid symbol data was fetched.")
    else:
        df_all = pd.concat(valid.values(), ignore_index=True)
        df_all['Date'] = pd.to_datetime(df_all['Date'])
        df_all = df_all.sort_values(['Symbol', 'Date']).copy()

        sma_windows = [int(sma_1), int(sma_2), int(sma_3)]
        # compute SMAs
        for w in sma_windows:
            col = f"SMA_{w}"
            df_all[col] = df_all.groupby('Symbol')['Close'].transform(lambda x, w=w: x.rolling(w, min_periods=w).mean())

        latest = df_all.groupby('Symbol').tail(1).set_index('Symbol')

        # Build mask: SMA_A > SMA_B or SMA_A > SMA_C (if available)
        sa = f"SMA_{sma_1}"
        sb = f"SMA_{sma_2}"
        sc = f"SMA_{sma_3}"
        mask = pd.Series(False, index=latest.index)
        if sa in latest.columns and sb in latest.columns:
            mask = mask | (latest[sa] > latest[sb])
        if sa in latest.columns and sc in latest.columns:
            mask = mask | (latest[sa] > latest[sc])

        final_symbols = latest[mask].index.to_list()
        st.success(f"Found {len(final_symbols)} symbols matching criteria")

        cols = ['Date', 'Close'] + [f"SMA_{w}" for w in sma_windows]
        cols = [c for c in cols if c in latest.columns]
        result = latest.loc[final_symbols, cols].reset_index()
        st.dataframe(result)

        # persist scan results
        st.session_state['scan'] = True
        st.session_state['df_all'] = df_all
        st.session_state['result_df'] = result
        st.session_state['final_symbols'] = final_symbols
        st.session_state['sma_windows'] = sma_windows

        csv = result.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"nse500_sma_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv",
        )

        if bad:
            st.warning(f"{len(bad)} symbols returned no data. Showing up to 20:")
            st.write(bad[:20])

        # Chart selection for immediate run
        if final_symbols:
            sel = st.selectbox("Select symbol to chart", final_symbols, key="chart_select")
            if sel:
                df_sym = df_all[df_all['Symbol'] == sel].set_index('Date').sort_index()
                plot_cols = ['Close'] + [f"SMA_{w}" for w in sma_windows if f"SMA_{w}" in df_sym.columns]
                if plot_cols and not df_sym.empty:
                    st.line_chart(df_sym[plot_cols])
                    latest_row = df_sym.tail(1)
                    if not latest_row.empty:
                        vals = {c: float(latest_row[c].iloc[0]) if pd.notna(latest_row[c].iloc[0]) else None for c in plot_cols}
                        st.write("Latest values:", vals)

# Show previous scan results and charts when not pressing Run
if (not run) and st.session_state.get('scan', False):
    st.info("Showing results from previous scan")
    result = st.session_state.get('result_df')
    final_symbols = st.session_state.get('final_symbols', [])
    sma_windows = st.session_state.get('sma_windows', [])
    df_all = st.session_state.get('df_all')

    if result is not None:
        st.dataframe(result)

    if final_symbols:
        sel = st.selectbox("Select symbol to chart (previous results)", final_symbols, key="chart_select_prev")
        if sel and (df_all is not None):
            df_sym = df_all[df_all['Symbol'] == sel].set_index('Date').sort_index()
            plot_cols = ['Close'] + [f"SMA_{w}" for w in sma_windows if f"SMA_{w}" in df_sym.columns]
            if plot_cols and not df_sym.empty:
                st.line_chart(df_sym[plot_cols])
                latest_row = df_sym.tail(1)
                if not latest_row.empty:
                    vals = {c: float(latest_row[c].iloc[0]) if pd.notna(latest_row[c].iloc[0]) else None for c in plot_cols}
                    st.write("Latest values:", vals)

# Show configuration hint only when there is no scan stored and user hasn't run
if (not run) and (not st.session_state.get('scan', False)):
    st.write("Configure options in the sidebar and click 'Fetch and Scan' to run.")
