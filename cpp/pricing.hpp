// European option pricing: exact (Black-Scholes) and Monte Carlo.
#pragma once
#include <algorithm>
#include <cmath>
#include <random>

enum class Type { Call, Put };
enum class Method { Plain, Antithetic, Control };

struct Option {
    double S0 = 100.0, K = 105.0, r = 0.05, sigma = 0.20, T = 1.0;
    Type type = Type::Call;
};

struct Estimate { double price, stdError; };

inline double normCdf(double x) { return 0.5 * std::erfc(-x / std::sqrt(2.0)); }

inline double blackScholes(const Option& o) {
    double d1 = (std::log(o.S0 / o.K) + (o.r + 0.5 * o.sigma * o.sigma) * o.T)
                / (o.sigma * std::sqrt(o.T));
    double d2 = d1 - o.sigma * std::sqrt(o.T);
    double df = std::exp(-o.r * o.T);
    if (o.type == Type::Call) return o.S0 * normCdf(d1) - o.K * df * normCdf(d2);
    return o.K * df * normCdf(-d2) - o.S0 * normCdf(-d1);
}

// `paths` = number of simulated end prices, so all methods get the same budget.
inline Estimate monteCarlo(const Option& o, long paths, Method method, unsigned seed) {
    std::mt19937_64 rng(seed);
    std::normal_distribution<double> normal(0.0, 1.0);
    const double drift = (o.r - 0.5 * o.sigma * o.sigma) * o.T;
    const double vol = o.sigma * std::sqrt(o.T);
    const double df = std::exp(-o.r * o.T);

    auto price = [&](double z) { return o.S0 * std::exp(drift + vol * z); };
    auto payoff = [&](double ST) {
        double v = o.type == Type::Call ? ST - o.K : o.K - ST;
        return df * std::max(v, 0.0);
    };

    // Antithetic uses one sample per (Z, -Z) pair.
    const long n = method == Method::Antithetic ? paths / 2 : paths;

    // Running means and co-moments (Welford's method). y = payoff, x = control.
    double meanY = 0, meanX = 0, syy = 0, sxx = 0, sxy = 0;
    for (long i = 1; i <= n; ++i) {
        double z = normal(rng);
        double ST = price(z);
        double y = payoff(ST);
        if (method == Method::Antithetic) y = 0.5 * (y + payoff(price(-z)));
        double x = df * ST;  // its true mean is exactly S0

        double dy = y - meanY, dx = x - meanX;
        meanY += dy / i;
        meanX += dx / i;
        syy += dy * (y - meanY);
        sxx += dx * (x - meanX);
        sxy += dx * (y - meanY);
    }

    double estimate = meanY, residual = syy;
    if (method == Method::Control && sxx > 0) {
        double beta = sxy / sxx;
        estimate = meanY - beta * (meanX - o.S0);
        residual = syy - beta * sxy;
    }
    return {estimate, std::sqrt(residual / (n - 1) / n)};
}
