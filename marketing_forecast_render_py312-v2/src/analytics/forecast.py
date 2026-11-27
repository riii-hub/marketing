import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error


def forecast_demand(df: pd.DataFrame, forecast_days: int = 7) -> dict:
    """時系列特徴量＋曜日ダミーを用いた需要予測と精度評価"""
    daily = (
        df.groupby("date", as_index=False)[["sales", "sessions"]]
        .sum()
        .sort_values("date")
        .reset_index(drop=True)
    )

    if len(daily) < 3:
        return {
            "forecast_days": forecast_days,
            "mae": 0.0,
            "mape": 0.0,
            "total_predicted_sales": 0,
            "predictions": [],
            "history": [],
        }

    daily["t"] = np.arange(len(daily))
    daily["dow"] = daily["date"].dt.dayofweek

    def build_features(t_arr: np.ndarray, dow_arr: np.ndarray) -> np.ndarray:
        feats = [t_arr]
        for d in range(7):
            feats.append((dow_arr == d).astype(float))
        return np.column_stack(feats)

    X = build_features(daily["t"].values, daily["dow"].values)
    y = daily["sales"].values.astype(float)

    model = Ridge(alpha=1.0)
    model.fit(X, y)

    y_pred_hist = np.maximum(model.predict(X), 0)
    mae = round(float(mean_absolute_error(y, y_pred_hist)), 1)
    mape = round(float(mean_absolute_percentage_error(y, y_pred_hist) * 100), 2)
    residual_std = float(np.std(y - y_pred_hist)) if len(y) > 1 else 0.0

    last_date = daily["date"].max()
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=forecast_days, freq="D")
    future_t = np.arange(len(daily), len(daily) + forecast_days)
    future_dow = future_dates.dayofweek.values

    X_future = build_features(future_t, future_dow)
    y_future = np.maximum(model.predict(X_future), 0)

    predictions = []
    for dt, pred in zip(future_dates, y_future):
        lower = max(0.0, pred - 1.28 * residual_std)
        upper = pred + 1.28 * residual_std
        predictions.append({
            "date_str": dt.strftime("%Y-%m-%d"),
            "predicted_sales": int(round(pred)),
            "lower_bound": int(round(lower)),
            "upper_bound": int(round(upper)),
        })

    history = [
        {
            "date_str": row["date"].strftime("%Y-%m-%d"),
            "actual_sales": int(row["sales"]),
            "fitted_sales": int(round(fit)),
        }
        for (_, row), fit in zip(daily.iterrows(), y_pred_hist)
    ]

    return {
        "forecast_days": forecast_days,
        "mae": mae,
        "mape": mape,
        "total_predicted_sales": sum(p["predicted_sales"] for p in predictions),
        "predictions": predictions,
        "history": history,
    }
