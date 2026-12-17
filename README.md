# NIFTY Options Lab

Work in progress: testing option pricing models against NIFTY market prices.

## Done so far
- European call and put pricing: Black-Scholes and Monte Carlo (C++20)
- Antithetic and control variates
- Tests, including put-call parity

## Run
    g++ -std=c++20 -O2 cpp/pricer.cpp -o pricer && ./pricer
    g++ -std=c++20 -O2 tests/test_pricing.cpp -o test_pricing && ./test_pricing
