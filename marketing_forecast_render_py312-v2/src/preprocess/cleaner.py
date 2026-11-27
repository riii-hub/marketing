import re
import pandas as pd


def clean_sales_traffic(df: pd.DataFrame) -> pd.DataFrame:
    """売上・アクセスデータのクレンジングと型変換"""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    numeric_cols = ["sales", "orders", "sessions", "conversions"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        else:
            df[col] = 0

    df["product"] = df.get("product", pd.Series(["全体"] * len(df))).fillna("未分類").astype(str)
    df["channel"] = df.get("channel", pd.Series(["全チャネル"] * len(df))).fillna("その他").astype(str)

    df = df.drop_duplicates(subset=["date", "product", "channel"])
    df = df.sort_values("date").reset_index(drop=True)
    return df


def clean_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """口コミ・SNSテキストの正規化・ノイズ除去"""
    df = df.copy()
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["text"] = df.get("text", pd.Series([""] * len(df))).fillna("").astype(str)

    def normalize_text(text: str) -> str:
        text = re.sub(r"https?://\S+", "", text)
        text = re.sub(r"[@#]\S+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    df["clean_text"] = df["text"].apply(normalize_text)
    df = df[df["clean_text"] != ""].drop_duplicates(subset=["clean_text"]).reset_index(drop=True)
    return df
