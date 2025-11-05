# NSE500 SMA Scanner

Small Streamlit app that fetches historical data for NIFTY 500 symbols (via yfinance), computes user-configurable SMAs and lets you inspect charts.

## Files
- `ma_nse500.py` — main Streamlit app (already in this folder)
- `requirements.txt` — Python dependencies for deployment

## Prerequisites
- Python 3.9+ (3.10 recommended)
- GitHub account (for Streamlit Cloud deployment)
- (Optional) Streamlit account

## Run locally
1. Create a virtual environment and activate it:
   - Windows (PowerShell)
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
   - Windows (cmd)
     python -m venv .venv
     .\.venv\Scripts\activate.bat

2. Install dependencies:
   pip install -r requirements.txt

3. Run the app:
   streamlit run ma_nse500.py

Notes:
- Fetching all 500 symbols can take several minutes. Increase `Max threads` in the sidebar to speed up (but be mindful of rate limits).
- If you want colored SMA lines or improved plotting, replace the simple line chart with an Altair chart (Altair is included in `requirements.txt`).

## Deploy on Streamlit Cloud (recommended)
1. Commit this repository to GitHub (include `ma_nse500.py`, `requirements.txt`, and `README.md`).
2. Go to https://share.streamlit.io and sign in.
3. Click "New app" → connect your GitHub repo → select the branch and the file path `ma_nse500.py` → Deploy.
4. The app will build using `requirements.txt`. After deployment you can open the live URL.

## Troubleshooting
- If yfinance fails for many tickers, try running a smaller subset or increase the interval/period to reduce requests.
- If the app times out on Streamlit Cloud while building, ensure dependencies install correctly locally first.

## License
Use as you wish; include your own license file if needed.