// Input: integer positions and folded prices, then nonnegative pair corrections.
// Each colour subgraph is connected on its own vertex set.
#include "../bound/metric.h"
#include <tuple>

struct Site {
    P pos;
    I price;
    int colour;
    vector<pair<int, I>> extra;
};

struct Key {
    I weight = INF;
    int parent = -1;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n) || n < 2 || n > 1000000)
        return 2;
    vector<Site> sites(n);
    vector<int> group[3];
    for (int i = 0; i < n; ++i) {
        auto &s = sites[i];
        for (I &x : s.pos)
            if (!(cin >> x) || abs(x) > R)
                return 2;
        if (!(cin >> s.price >> s.colour) || s.price < -8 * D || s.price > D ||
            s.colour < 0 || s.colour > 1)
            return 2;
        group[s.colour].push_back(i);
        group[2].push_back(i);
    }
    if (group[0].empty() || group[1].empty())
        return 2;
    int a, b;
    I delta;
    while (cin >> a >> b >> delta) {
        if (a < 0 || b >= n || a >= b || delta <= 0 || delta > 18 * D)
            return 2;
        sites[a].extra.emplace_back(b, delta);
        sites[b].extra.emplace_back(a, delta);
    }

    // arc is monotone in squared chord. Rounding d2 down lets us skip
    // most long edges without evaluating the 128-bit series per pair.
    constexpr int shift = 44;
    vector<I> lower((sq(D) >> shift) + 1);
    for (size_t i = 0; i < lower.size(); ++i)
        lower[i] = arc(I(i) << shift);

    for (int g = 0; g < 3; ++g) {
        vector<Key> key(n);
        vector<I> correction(n);
        auto &pending = group[g];
        int u = pending.back();
        pending.pop_back();
        while (!pending.empty()) {
            const auto &s = sites[u];
            for (auto [v, amount] : s.extra)
                correction[v] = amount;
            size_t best = 0;
            for (size_t j = 0; j < pending.size(); ++j) {
                int v = pending[j];
                const auto &t = sites[v];
                auto &k = key[v];
                if (g != 2 || s.colour != t.colour) {
                    // Strict improvements only. The chord minus 4 cm is a
                    // cheap lower bound (capped at D), even without extras.
                    I base = s.price + t.price;
                    I need = k.weight - base;
                    if (need > 0) {
                        I d2 = dist2(s.pos, t.pos);
                        if ((need > D || d2 < sq(need + 4)) &&
                            lower[min(d2, sq(D)) >> shift] < need) {
                            I w = arc(d2) + base + correction[v];
                            if (w < k.weight)
                                k = {w, u};
                        }
                    }
                }
                if (k.weight < key[pending[best]].weight)
                    best = j;
            }
            for (auto [v, amount] : s.extra)
                correction[v] = 0;
            u = pending[best];
            pending[best] = pending.back();
            pending.pop_back();
            if (key[u].parent < 0)
                return 2;
            cout << u << ' ' << key[u].parent << ' ' << key[u].weight << '\n';
        }
    }
}
