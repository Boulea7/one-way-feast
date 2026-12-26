// Complete-graph Lagrangian bound for a free-end Hamiltonian path.
// Coordinates, arc underestimates, prices and every pruning decision are integral.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <utility>
#include <vector>
using namespace std;
using I = int64_t;
using P = array<I, 3>;
constexpr I R = 637100880, D = R * 2, INF = (I(1) << 60);
I sq(I x) {
    return x * x;
}
I dist2(P a, P b) {
    return sq(a[0] - b[0]) + sq(a[1] - b[1]) + sq(a[2] - b[2]);
}
I isqrt(I x) {
    I y = I(sqrt(double(x)));
    while (sq(y) > x)
        --y;
    while (sq(y + 1) <= x)
        ++y;
    return y;
}
// True chord >= rounded chord - 2*sqrt(3) cm. Positive terms of
// D*asin(x/D) give a monotone tightening, still below the actual arc.
I series(I x) {
    I sum = x, term = x;
    for (I k = 1; k <= 24 && term; ++k) {
        term = I(__int128(term) * sq(x) * sq(2 * k - 1) / (__int128(sq(D)) * 2 * k * (2 * k + 1)));
        sum += term;
    }
    return sum;
}
I arc(I d2) {
    I x = min(D, max(I(0), isqrt(d2) - 4)), result = series(x);
    // Halve the angle on transoceanic legs to accelerate convergence near antipodes.
    if (x > R) {
        I z = sq(D) - sq(x);
        I c = isqrt(z);
        if (sq(c) < z)
            ++c;
        I half = isqrt(D * (D - c) / 2);
        result = max(result, 2 * series(half));
    }
    return result;
}
