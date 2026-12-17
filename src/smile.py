"""Implied volatility smile for the latest trade date in the database."""
import math
import sqlite3
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RATE = 0.055  # assumed risk-free rate; only affects discounting


def norm_cdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def black_price(F, K, T, sigma, kind):
    """Black-76: Black-Scholes written in terms of the forward price F."""
    d1 = (math.log(F / K) + 0.5 * sigma**2 * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    df = math.exp(-RATE * T)
    if kind == "CE":
        return df * (F * norm_cdf(d1) - K * norm_cdf(d2))
    return df * (K * norm_cdf(-d2) - F * norm_cdf(-d1))


def implied_vol(price, F, K, T, kind):
    """Bisection works because the option price rises with volatility."""
    lo, hi = 0.001, 3.0
    if not black_price(F, K, T, lo, kind) < price < black_price(F, K, T, hi, kind):
        return None  # no volatility in this range gives this price
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if black_price(F, K, T, mid, kind) < price:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def forward_price(quotes, T):
    """Put-call parity, at the strike where call and put prices are closest."""
    both = [k for k, t in quotes if t == "CE" and (k, "PE") in quotes]
    if not both:
        return None
    k = min(both, key=lambda s: abs(quotes[s, "CE"] - quotes[s, "PE"]))
    return k + math.exp(RATE * T) * (quotes[k, "CE"] - quotes[k, "PE"])


def main():
    con = sqlite3.connect(ROOT / "data" / "options.db")
    day = con.execute("SELECT MAX(trade_date) FROM options").fetchone()[0]
    expiries = [r[0] for r in con.execute(
        "SELECT DISTINCT expiry FROM options WHERE trade_date=? AND expiry>? "
        "ORDER BY expiry LIMIT 2", (day, day))]

    plt.figure(figsize=(9, 5))
    for expiry in expiries:
        T = (date.fromisoformat(expiry) - date.fromisoformat(day)).days / 365
        quotes = {(k, t): p for k, t, p in con.execute(
            "SELECT strike, option_type, close FROM options "
            "WHERE trade_date=? AND expiry=? AND volume>=1000", (day, expiry))}
        F = forward_price(quotes, T)
        if F is None:
            continue

        points = []
        for (k, t), price in sorted(quotes.items()):
            out_of_money = (t == "CE" and k >= F) or (t == "PE" and k < F)
            if out_of_money and abs(k / F - 1) <= 0.08:
                iv = implied_vol(price, F, k, T, t)
                if iv is not None:
                    points.append((k, 100 * iv))
        if not points:
            continue

        atm = min(points, key=lambda p: abs(p[0] - F))
        print(f"expiry {expiry}: forward {F:.1f}, {len(points)} strikes, "
              f"ATM implied vol {atm[1]:.2f}%")
        plt.plot(*zip(*points), marker="o", markersize=3, label=f"expiry {expiry}")

    plt.title(f"NIFTY implied volatility on {day}")
    plt.xlabel("Strike")
    plt.ylabel("Implied volatility (%)")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(ROOT / "smile.png", dpi=150)
    print("saved smile.png")


if __name__ == "__main__":
    main()
