from datetime import datetime
from pathlib import Path
import yaml
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from src.ingest.loader import load_csv_data
from src.preprocess.cleaner import clean_reviews, clean_sales_traffic
from src.analytics.kpi import analyze_kpi
from src.analytics.sentiment import analyze_reviews
from src.analytics.forecast import forecast_demand
from src.reporting.generator import build_insights, export_excel, export_markdown

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config" / "config.yaml"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CONFIG = yaml.safe_load(f)

app = FastAPI(title=CONFIG["app"]["name"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

LATEST_REPORT: dict = {}


def run_pipeline(
    sales_bytes: bytes | None = None,
    reviews_bytes: bytes | None = None,
    forecast_days: int = 7,
) -> dict:
    raw_sales = load_csv_data(sales_bytes, str(DATA_DIR / "sample_sales_traffic.csv"))
    raw_reviews = load_csv_data(reviews_bytes, str(DATA_DIR / "sample_reviews.csv"))

    cleaned_sales = clean_sales_traffic(raw_sales)
    cleaned_reviews = clean_reviews(raw_reviews)

    kpi_res = analyze_kpi(cleaned_sales)
    pos_words = CONFIG["sentiment_dict"]["positive_words"]
    neg_words = CONFIG["sentiment_dict"]["negative_words"]
    sentiment_res = analyze_reviews(cleaned_reviews, pos_words, neg_words)
    forecast_res = forecast_demand(cleaned_sales, forecast_days=forecast_days)

    insights = build_insights(kpi_res, sentiment_res, forecast_res)

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "kpi": kpi_res,
        "sentiment": sentiment_res,
        "forecast": forecast_res,
        "insights": insights,
    }

    export_markdown(report, OUTPUT_DIR / "latest_report.md")
    export_excel(report, OUTPUT_DIR / "latest_report.xlsx")
    return report


@app.on_event("startup")
def startup_event():
    global LATEST_REPORT
    LATEST_REPORT = run_pipeline(forecast_days=CONFIG["app"]["forecast_days"])


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    global LATEST_REPORT
    if not LATEST_REPORT:
        LATEST_REPORT = run_pipeline(forecast_days=CONFIG["app"]["forecast_days"])
    return templates.TemplateResponse("index.html", {"request": request, "report": LATEST_REPORT})


@app.post("/analyze", response_class=HTMLResponse)
async def analyze(
    request: Request,
    sales_file: UploadFile | None = File(default=None),
    reviews_file: UploadFile | None = File(default=None),
    forecast_days: int = Form(default=7),
):
    global LATEST_REPORT
    sales_bytes = await sales_file.read() if sales_file and sales_file.filename else None
    reviews_bytes = await reviews_file.read() if reviews_file and reviews_file.filename else None

    LATEST_REPORT = run_pipeline(
        sales_bytes=sales_bytes,
        reviews_bytes=reviews_bytes,
        forecast_days=forecast_days,
    )
    return templates.TemplateResponse("index.html", {"request": request, "report": LATEST_REPORT})


@app.get("/download/markdown")
def download_markdown():
    md_path = OUTPUT_DIR / "latest_report.md"
    if not md_path.exists():
        run_pipeline()
    return FileResponse(md_path, media_type="text/markdown", filename="marketing_report.md")


@app.get("/download/excel")
def download_excel():
    xlsx_path = OUTPUT_DIR / "latest_report.xlsx"
    if not xlsx_path.exists():
        run_pipeline()
    return FileResponse(
        xlsx_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="marketing_report.xlsx",
    )


@app.get("/health")
def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
