# StockVision AI Web-based application — Indian Stock Market Research Platform

A Flask + SQLite research application for Indian equities (NSE symbols use `.NS`, BSE symbols use `.BO`). It includes market dashboard, historical stock analysis, ML forecasting, stock comparison, model evaluation, CSV/PDF reports and a protected admin panel.

## Important
- This is an educational/research tool, **not investment advice**.
- Forecasts are estimates from historical data and are not guaranteed.
- Live market data is fetched from Yahoo Finance through `yfinance`. Internet access is required. Data availability, delay and symbol coverage depend on the upstream provider.
- If live data cannot be downloaded, the app creates clearly labelled synthetic sample data so you can test the application. Synthetic data must not be presented as actual market data in a research submission.

## Requirements
- Windows 10/11
- Python 3.11 or 3.12 recommended (check with `py --list`)
- Internet connection for live stock data

## Run in VS Code (Windows)
1. Extract `StockVision_AI_VSCode.zip`.
2. Open VS Code → **File → Open Folder** → select `StockVision_AI`.
3. Open Terminal → New Terminal.
4. Check Python: `py --version`
5. Create environment: `py -m venv .venv`
6. Activate PowerShell environment:
   ` .\.venv\Scripts\Activate.ps1 `
   If PowerShell blocks activation, use Command Prompt terminal and run:
   `.venv\Scripts\activate.bat`
   Or skip activation and run `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
7. Install packages: `python -m pip install --upgrade pip` then `pip install -r requirements.txt`.
8. Copy `.env.example` to `.env`. Change `SECRET_KEY` and `ADMIN_PASSWORD`.
9. Start: `python app.py`
10. Open `http://127.0.0.1:5000`

You can also double-click `run.bat` on Windows. It creates the environment, installs dependencies and starts the app.

## Example NSE symbols
`RELIANCE`, `TCS`, `INFY`, `HDFCBANK`, `ICICIBANK`, `SBIN`, `ITC`, `TATAMOTORS`, `LT`, `WIPRO`.
The application adds `.NS` automatically when no exchange suffix is supplied.

## Research workflow / pipeline
1. **Data ingestion:** download daily OHLCV data using yfinance.
2. **Validation:** normalize columns, remove missing rows, validate required fields.
3. **Feature engineering:** create lagged close prices, moving averages, daily return, rolling volatility and volume features.
4. **Chronological split:** train on earlier observations and test on later observations (no random shuffling).
5. **Model training:** Linear Regression, Random Forest and Gradient Boosting regressors.
6. **Evaluation:** MAE, RMSE and R² on the held-out period.
7. **Forecast:** recursively estimate future closing prices.
8. **Storage/reporting:** store analysis runs in SQLite and export CSV/PDF summaries.

## Project structure
```
StockVision_AI/
├── app.py
├── config.py
├── extensions.py
├── models.py
├── requirements.txt
├── .env.example
├── run.bat
├── README.md
├── services/
│   ├── __init__.py
│   ├── market_data.py
│   ├── ml_pipeline.py
│   └── reports.py
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── stock_analysis.html
│   ├── prediction.html
│   ├── comparison.html
│   ├── evaluation.html
│   ├── reports.html
│   ├── admin_login.html
│   └── admin.html
└── static/
    └── style.css
```

## Admin panel
Open `/admin/login`. Credentials are read from `.env` (`ADMIN_USERNAME`, `ADMIN_PASSWORD`). Change the default password before using the app. Admin can view saved analysis runs and download the run history as CSV.

## Troubleshooting
- **`No suitable Python runtime found`:** install Python 3.11/3.12 from python.org, enable the Python Launcher, restart VS Code, then check `py --list`.
- **PowerShell activation error:** use `.\.venv\Scripts\Activate.ps1` including the leading `.` and `\`, or use Command Prompt activation as shown above.
- **Package install fails:** use Python 3.11/3.12 and run `python -m pip install --upgrade pip`; install requirements again.
- **No stock data:** check internet access and try another NSE symbol. The app will show when sample data is being used.
- **Port 5000 busy:** change `app.run(port=5001)` at the bottom of `app.py`, then open port 5001.


If you found StockVision AI Web-based application useful or insightful, please consider giving this repository a ⭐ Star on GitHub!
