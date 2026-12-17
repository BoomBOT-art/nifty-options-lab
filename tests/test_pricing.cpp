#include <cstdio>
#include "../cpp/pricing.hpp"

int failures = 0;
void check(bool ok, const char* name) {
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name);
    if (!ok) ++failures;
}

int main() {
    Option call, put;
    put.type = Type::Put;

    check(std::fabs(blackScholes(call) - 8.02135) < 1e-5, "Black-Scholes call value");

    // Put-call parity: C - P = S0 - K * exp(-rT)
    double parity = call.S0 - call.K * std::exp(-call.r * call.T);
    check(std::fabs(blackScholes(call) - blackScholes(put) - parity) < 1e-9, "put-call parity");

    for (const Option& o : {call, put}) {
        for (Method m : {Method::Plain, Method::Antithetic, Method::Control}) {
            Estimate e = monteCarlo(o, 1000000, m, 7);
            check(std::fabs(e.price - blackScholes(o)) < 3 * e.stdError,
                  "Monte Carlo within 3 standard errors");
        }
    }
    return failures != 0;
}
