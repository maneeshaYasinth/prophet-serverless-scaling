"""
ARIMA benchmark forecaster: a short-memory stochastic model, compared with Prophet on the
same walk-forward windows (supervisor question, 2026-12-03: with only 60 minutes of history,
should the forecaster be a stochastic model rather than Prophet?).

ARIMA(p, d, q) models the next value from the last p values (AR), the last q forecast
errors (MA), after differencing d times to remove a trend. It uses only recent dependence,
no seasonality, so it suits a short window by design.

Order selection follows the auto.arima procedure (Hyndman & Khandakar, 2008), refitted in
every window so ARIMA is tuned as well as Prophet is:
  1. d: the smallest d in 0..max_d whose differenced series passes a KPSS stationarity test
  2. p, q: every pair in 0..max_p x 0..max_q, keep the lowest AICc
  d = 0 includes a constant (mean level), d = 1 a drift (linear trend), as auto.arima does.
The band is the model's own 95% prediction interval, so coverage compares with Prophet's.
Settings: forecasting.arima in configs/experiment_config.yaml.
"""

import warnings

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import ConvergenceWarning, InterpolationWarning
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import kpss


def choose_d(y: np.ndarray, max_d: int, kpss_alpha: float) -> int:
    for d in range(max_d + 1):
        x = np.diff(y, n=d)
        if np.ptp(x) == 0:  # constant series: stationary, KPSS undefined
            return d
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", InterpolationWarning)
            warnings.simplefilter("ignore", FutureWarning)  # kpss return-type notice (statsmodels 0.15)
            p_value = kpss(x, regression="c", nlags="auto")[1]
        if p_value >= kpss_alpha:
            return d
    return max_d


def fit_auto_arima(y: np.ndarray, max_p: int, max_d: int, max_q: int, kpss_alpha: float):
    """Returns the fitted model with the lowest AICc, and its (p, d, q)."""
    d = choose_d(y, max_d, kpss_alpha)
    trend = "c" if d == 0 else "t"
    best, best_order = None, None
    for p in range(max_p + 1):
        for q in range(max_q + 1):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", ConvergenceWarning)
                warnings.simplefilter("ignore", UserWarning)
                try:
                    res = ARIMA(y, order=(p, d, q), trend=trend).fit()
                except (np.linalg.LinAlgError, ValueError):
                    continue
            if np.isfinite(res.aicc) and (best is None or res.aicc < best.aicc):
                best, best_order = res, (p, d, q)
    if best is None:
        raise RuntimeError("no ARIMA order could be fitted")
    return best, best_order


def arima_forecast(train: pd.DataFrame, future_ds: pd.Series, interval_width: float,
                   max_p: int, max_d: int, max_q: int, kpss_alpha: float) -> pd.DataFrame:
    """train: ds, y at 1-minute steps, ending just before future_ds. Returns ds, yhat,
    yhat_lower, yhat_upper, order for future_ds (consecutive minutes after the window)."""
    res, order = fit_auto_arima(train.y.to_numpy(float), max_p, max_d, max_q, kpss_alpha)
    steps = int((future_ds.max() - train.ds.max()) / pd.Timedelta(minutes=1))
    fc = res.get_forecast(steps)
    ci = fc.conf_int(alpha=1 - interval_width)
    h = ((future_ds - train.ds.max()) / pd.Timedelta(minutes=1)).astype(int).to_numpy() - 1
    return pd.DataFrame({"ds": future_ds.to_numpy(), "yhat": fc.predicted_mean[h],
                         "yhat_lower": ci[h, 0], "yhat_upper": ci[h, 1], "order": [str(order)] * len(h)})
