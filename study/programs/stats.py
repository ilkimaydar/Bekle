"""Intervals in which whole persons are drawn again."""
from __future__ import annotations
import numpy as np
from scipy.stats import t as student


def interval(parts, draws: int = 10000, seed: int = 1, units: int | None = None, level: float = .95) -> tuple[float, float, float]:
    """parts: list of (coefficient, values, persons). The statistic is the sum over the parts of coefficient x mean value. Whole persons are drawn again, the same draw for all parts.
    With few persons the plain interval is too short; both arms are stretched by the usual factor (t quantile for units - 1 against the normal one, times sqrt(units / (units - 1)))."""
    names = sorted({p for _, v, g in parts for p in np.asarray(g).tolist()}); ix = {p: i for i, p in enumerate(names)}; W = len(names); rng = np.random.default_rng(seed); C = rng.multinomial(W, np.ones(W) / W, size=draws).astype(float)
    point, D = 0.0, np.zeros(draws)
    for c, v, g in parts:
        v, i = np.asarray(v, float), np.array([ix[p] for p in np.asarray(g).tolist()]); s, n = np.bincount(i, v, W), np.bincount(i, minlength=W).astype(float); point += c * v.mean(); D += c * (C @ s) / np.maximum(C @ n, 1e-12)
    u = units or W; a = (1 - level) / 2; f = student.ppf(1 - a, u - 1) / student.ppf(1 - a, 10 ** 9) * (u / (u - 1)) ** .5; lo, hi = np.quantile(D, (a, 1 - a)); return float(point), float(point + f * (lo - point)), float(point + f * (hi - point))


def one_factor(forecast, measured) -> float:
    """mean absolute error after one common factor (least squares), in the unit of the inputs"""
    f, y = np.asarray(forecast, float), np.asarray(measured, float); return float(np.abs(f * (f @ y) / (f @ f) - y).mean())
