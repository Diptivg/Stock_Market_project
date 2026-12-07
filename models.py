from datetime import datetime, timezone
from extensions import db

class AnalysisRun(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(30), nullable=False, index=True)
    company_name = db.Column(db.String(120), nullable=True)
    period = db.Column(db.String(20), nullable=False, default="2y")
    source = db.Column(db.String(30), nullable=False, default="Yahoo Finance")
    model_name = db.Column(db.String(80), nullable=True)
    mae = db.Column(db.Float, nullable=True)
    rmse = db.Column(db.Float, nullable=True)
    r2 = db.Column(db.Float, nullable=True)
    last_close = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
