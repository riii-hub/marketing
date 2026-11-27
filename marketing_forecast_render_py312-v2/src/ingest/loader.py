import io
import pandas as pd


def load_csv_data(file_bytes: bytes | None, fallback_path: str) -> pd.DataFrame:
    """アップロードされたCSVまたはデフォルトのサンプルCSVを読み込む"""
    if file_bytes:
        try:
            return pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(file_bytes), encoding="cp932")
    return pd.read_csv(fallback_path, encoding="utf-8")
