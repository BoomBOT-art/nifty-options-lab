#include <cstdio>
#include "pricing.hpp"

int main() {
    const long paths = 1000000;
    for (Type type : {Type::Call, Type::Put}) {
        Option o;
        o.type = type;
        std::printf("\n%s: Black-Scholes = %.5f\n", type == Type::Call ? "CALL" : "PUT",
                    blackScholes(o));
        const char* names[] = {"plain", "antithetic", "control"};
        double base = 0;
        for (int m = 0; m < 3; ++m) {
            Estimate e = monteCarlo(o, paths, static_cast<Method>(m), 42);
            if (m == 0) base = e.stdError;
            std::printf("%-11s price %.5f  std error %.5f  variance cut %.1fx\n", names[m],
                        e.price, e.stdError, (base / e.stdError) * (base / e.stdError));
        }
    }
}
