// Search adapter for find/price.cpp. The independent verifier is unchanged.
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type" // The renamed main is never called.
#endif
#define main original_price_main
#include "../bound/find/price.cpp"
#undef main
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

// The LP merge tree can change when a station is inserted. Keep path groups
// as explicit sets, independently of the tree used for column generation.
struct Pricing : Model {
    void read_groups() {
        read(); // positions, prices, LP merge tree and combs
        int g, cuts, start = int(sets.size());
        cin >> g >> cuts;
        for (int i = 0; i < g; ++i) {
            int size;
            cin >> size;
            sets.emplace_back(size);
            for (int &v : sets.back())
                cin >> v;
        }
        for (int l = 0; l < cuts; ++l) {
            int count;
            I q, t;
            cin >> q >> t >> count;
            map<int, I> peak;
            constant -= q * t;
            for (int j = 0; j < count; ++j) {
                int u, v;
                I w;
                cin >> u >> v >> w;
                u += start;
                v += start;
                w *= q;
                bonus(u, v, w);
                bonus(v, u, w);
                peak[u] = max(peak[u], w);
                peak[v] = max(peak[v], w);
            }
            for (auto [u, w] : peak) {
                self(u, w);
                constant += 2 * w;
            }
        }
        if (!cin)
            throw runtime_error("bad group input");
    }

    // Keep all cheap links, several links per vertex and a feasible path.
    void support() {
        I cutoff;
        int degree;
        cin >> cutoff >> degree;
        vector<int> seq(n);
        for (int i = 0; i < n; ++i) {
            int v;
            cin >> v;
            seq[v] = i;
        }
        if (!cin || degree < 1 || degree > 32)
            throw runtime_error("bad path or degree");
        for (auto [u, v, h] : merge)
            cout << u << ' ' << v << ' ' << h << '\n';
        auto order = a;
        nth_element(order.begin(), order.begin() + 1, order.end());
        for (int i = 0; i < n; ++i) {
            I slack = a[i] - order[1];
            if (slack <= 200000 || seq[i] == 0 || seq[i] == n - 1)
                cout << i << ' ' << n << " 0 -1 " << slack << '\n';
        }
        using Choice = array<I, 5>; // slack, endpoints, arc, LCA
        vector<priority_queue<Choice>> best(n);
        // Cache the per-vertex threshold in contiguous memory. Almost
        // every pair can be dismissed without touching either heap.
        vector<I> threshold(n, INF);
        vector<vector<int>> group(2 * n - 1);
        for (int i = 0; i < n; ++i)
            group[i] = {i};
        for (int j = 0; j < n - 1; ++j) {
            auto [x, y, h] = merge[j];
            if (group[x].size() > group[y].size())
                swap(x, y);
            for (int i : group[x]) {
                mark(i, 1);
                for (int u : group[y]) {
                    bool on_path = abs(seq[i] - seq[u]) == 1;
                    I target = h - a[i] - a[u] - temp[u];
                    I d2 = dist2(p[i], p[u]);
                    if (!on_path) {
                        I limit = target + max(threshold[i], threshold[u]);
                        if (limit < 0 || (limit <= D && d2 >= sq(limit + 5)))
                            continue;
                    }
                    I len = arc(d2), slack = len - target;
                    int v = min(i, u), w = max(i, u);
                    if (slack <= cutoff || on_path)
                        cout << v << ' ' << w << ' ' << len << ' ' << j + n << ' ' << slack << '\n';
                    Choice e{slack, v, w, len, j + n};
                    for (int s : {i, u}) {
                        if (best[s].size() == size_t(degree)) {
                            if (e >= best[s].top())
                                continue;
                            best[s].pop();
                        }
                        best[s].push(e);
                        if (best[s].size() == size_t(degree))
                            threshold[s] = max(cutoff, best[s].top()[0]);
                    }
                }
                mark(i, -1);
            }
            group[n + j].swap(group[y]);
            group[n + j].insert(group[n + j].end(), group[x].begin(), group[x].end());
            vector<int>().swap(group[x]);
        }
        for (auto &heap : best) {
            while (!heap.empty()) {
                auto [z, u, v, len, t] = heap.top();
                if (z > cutoff && abs(seq[u] - seq[v]) != 1)
                    cout << u << ' ' << v << ' ' << len << ' ' << t << ' ' << z << '\n';
                heap.pop();
            }
        }
    }
};

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Pricing model;
    model.read_groups();
    if (argc == 1) {
        model.pricing();
    } else {
        model.mst();
        if (string(argv[1]) == "seed")
            model.support();
    }
    return 0;
}
