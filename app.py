from functools import wraps
from io import StringIO, BytesIO
import csv
import json
import os
import traceback

import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, abort
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from extensions import db
from models import AnalysisRun
from services.market_data import get_stock_data, normalize_symbol
from services.ml_pipeline import train_and_evaluate, forecast_next_days
from services.reports import build_pdf

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def save_run(symbol, period, source, analysis, last_close):
    best = analysis["best"]
    run = AnalysisRun(symbol=symbol, period=period, source=source, model_name=best["model"],
                      mae=best["mae"], rmse=best["rmse"], r2=best["r2"], last_close=last_close)
    db.session.add(run)
    db.session.commit()
    return run

def get_analysis(symbol, period):
    data, ticker, source = get_stock_data(symbol, period)
    analysis = train_and_evaluate(data)
    run = save_run(ticker, period, source, analysis, float(data["Close"].iloc[-1]))
    return data, ticker, source, analysis, run

@app.context_processor
def inject_globals():
    return {"current_year": pd.Timestamp.now().year}

@app.route("/")
def dashboard():
    symbols = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN"]
    cards = []
    for symbol in symbols:
        try:
            data, ticker, source = get_stock_data(symbol, "6mo")
            close = data["Close"].astype(float)
            change = ((close.iloc[-1] / close.iloc[-2]) - 1) * 100
            cards.append({"symbol": symbol, "price": float(close.iloc[-1]), "change": float(change), "source": source})
        except Exception:
            continue
    recent = AnalysisRun.query.order_by(AnalysisRun.created_at.desc()).limit(5).all()
    return render_template("dashboard.html", cards=cards, recent=recent)

@app.route("/analysis", methods=["GET", "POST"])
def stock_analysis():
    result = None
    if request.method == "POST":
        symbol = request.form.get("symbol", "")
        period = request.form.get("period", "2y")
        try:
            data, ticker, source = get_stock_data(symbol, period)
            close = data["Close"].astype(float)
            result = {
                "symbol": ticker, "source": source, "period": period,
                "last_close": float(close.iloc[-1]),
                "change": float((close.iloc[-1] / close.iloc[-2] - 1) * 100),
                "dates": [d.strftime("%Y-%m-%d") for d in data.index],
                "prices": [float(x) for x in close],
                "volume": [int(x) for x in data["Volume"]],
                "ma20": [None if pd.isna(x) else float(x) for x in close.rolling(20).mean()],
                "high": float(data["High"].iloc[-1]), "low": float(data["Low"].iloc[-1])
            }
        except Exception as exc:
            flash(str(exc), "danger")
    return render_template("stock_analysis.html", result=result)

@app.route("/prediction", methods=["GET", "POST"])
def prediction():
    result = None
    if request.method == "POST":
        try:
            days = min(max(int(request.form.get("days", 7)), 1), 30)
            data, ticker, source, analysis, run = get_analysis(request.form.get("symbol", ""), request.form.get("period", "2y"))
            best_name = analysis["best"]["model"]
            forecast = forecast_next_days(data, analysis["models"][best_name], days)
            result = {"symbol": ticker, "source": source, "forecast": forecast,
                      "last_close": float(data["Close"].iloc[-1]), "best": analysis["best"],
                      "run_id": run.id}
        except Exception as exc:
            flash(f"Prediction could not be generated: {exc}", "danger")
    return render_template("prediction.html", result=result)

@app.route("/comparison", methods=["GET", "POST"])
def comparison():
    result = None
    if request.method == "POST":
        try:
            symbols = [request.form.get("symbol1", ""), request.form.get("symbol2", "")]
            series = []
            for s in symbols:
                data, ticker, source = get_stock_data(s, "1y")
                close = data["Close"].astype(float)
                normalized = (close / close.iloc[0] * 100).round(2)
                series.append({"symbol": ticker, "dates": [d.strftime("%Y-%m-%d") for d in normalized.index],
                               "values": [float(v) for v in normalized], "source": source,
                               "return_pct": float((close.iloc[-1] / close.iloc[0] - 1) * 100)})
            result = series
        except Exception as exc:
            flash(f"Comparison failed: {exc}", "danger")
    return render_template("comparison.html", result=result)

@app.route("/evaluation", methods=["GET", "POST"])
def evaluation():
    result = None
    if request.method == "POST":
        try:
            data, ticker, source, analysis, run = get_analysis(request.form.get("symbol", ""), request.form.get("period", "2y"))
            result = {"symbol": ticker, "source": source, "models": analysis["results"]}
        except Exception as exc:
            flash(f"Evaluation failed: {exc}", "danger")
    return render_template("evaluation.html", result=result)

@app.route("/reports")
def reports():
    runs = AnalysisRun.query.order_by(AnalysisRun.created_at.desc()).limit(100).all()
    return render_template("reports.html", runs=runs)

@app.route("/report/<int:run_id>.pdf")
def download_report(run_id):
    run = db.session.get(AnalysisRun, run_id)
    if not run:
        abort(404)
    metrics = {"mae": run.mae or 0, "rmse": run.rmse or 0, "r2": run.r2 or 0}
    pdf = build_pdf(run.symbol, run.source, run.last_close or 0, run.model_name or "N/A", metrics)
    return send_file(pdf, as_attachment=True, download_name=f"StockVision_{run.symbol}_{run.id}.pdf", mimetype="application/pdf")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        expected_user = app.config["ADMIN_USERNAME"]
        expected_password = app.config["ADMIN_PASSWORD"]
        # Environment variable password is compared directly; never store admin credentials in SQLite.
        if username == expected_user and password == expected_password:
            session["is_admin"] = True
            flash("Welcome to the admin dashboard.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("admin_login.html")

@app.route("/admin")
@admin_required
def admin_dashboard():
    runs = AnalysisRun.query.order_by(AnalysisRun.created_at.desc()).all()
    return render_template("admin.html", runs=runs, total=len(runs))

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("dashboard"))

@app.route("/admin/export.csv")
@admin_required
def admin_export():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Symbol", "Period", "Source", "Model", "MAE", "RMSE", "R2", "Last Close", "Created At"])
    for r in AnalysisRun.query.order_by(AnalysisRun.created_at.desc()).all():
        writer.writerow([r.id, r.symbol, r.period, r.source, r.model_name, r.mae, r.rmse, r.r2, r.last_close, r.created_at])
    mem = BytesIO(output.getvalue().encode("utf-8-sig"))
    return send_file(mem, as_attachment=True, download_name="stockvision_analysis_history.csv", mimetype="text/csv")

@app.errorhandler(404)
def not_found(error):
    return render_template("base_error.html", code=404, message="The page you requested was not found."), 404

@app.errorhandler(500)
def server_error(error):
    db.session.rollback()
    app.logger.error("Server error: %s", traceback.format_exc())
    return render_template("base_error.html", code=500, message="Something went wrong. Please try again."), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG", "1") == "1")
