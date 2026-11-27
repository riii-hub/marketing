from collections import Counter
import re
import pandas as pd


def analyze_reviews(df: pd.DataFrame, pos_words: list[str], neg_words: list[str]) -> dict:
    """口コミ・SNSの感情分類と頻出キーワード抽出"""
    if df.empty:
        return {
            "total_count": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "positive_ratio": 0.0,
            "negative_ratio": 0.0,
            "top_keywords": [],
            "records": [],
        }

    def classify(text: str) -> tuple[str, int]:
        pos_hits = sum(1 for w in pos_words if w in text)
        neg_hits = sum(1 for w in neg_words if w in text)
        score = pos_hits - neg_hits
        if score > 0:
            return "ポジティブ", score
        elif score < 0:
            return "ネガティブ", score
        return "ニュートラル", 0

    results = df["clean_text"].apply(classify)
    df = df.copy()
    df["sentiment"] = [r[0] for r in results]
    df["score"] = [r[1] for r in results]

    total = len(df)
    pos_cnt = int((df["sentiment"] == "ポジティブ").sum())
    neg_cnt = int((df["sentiment"] == "ネガティブ").sum())
    neu_cnt = int((df["sentiment"] == "ニュートラル").sum())

    keyword_counter = Counter()
    all_vocab = pos_words + neg_words
    for text in df["clean_text"]:
        for word in all_vocab:
            if word in text:
                keyword_counter[word] += 1
        tokens = re.findall(r"[ァ-ヴー]{2,}|[一-龥]{2,}", text)
        for tok in tokens:
            if tok not in {"商品", "購入", "店舗", "対応"}:
                keyword_counter[tok] += 1

    top_keywords = [{"word": w, "count": c} for w, c in keyword_counter.most_common(10)]

    records = []
    for _, row in df.iterrows():
        records.append({
            "date": row["date"].strftime("%Y-%m-%d") if pd.notna(row.get("date")) else "-",
            "source": str(row.get("source", "SNS")),
            "product": str(row.get("product", "-")),
            "sentiment": row["sentiment"],
            "text": row["clean_text"],
        })

    return {
        "total_count": total,
        "positive_count": pos_cnt,
        "negative_count": neg_cnt,
        "neutral_count": neu_cnt,
        "positive_ratio": round(pos_cnt / total * 100, 1) if total else 0.0,
        "negative_ratio": round(neg_cnt / total * 100, 1) if total else 0.0,
        "top_keywords": top_keywords,
        "records": records,
    }
