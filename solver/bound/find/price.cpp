// Exact full pricing scan and tree refinement. This is the search, not the checker.
#include "metric.h"
#include <map>
#include <queue>
#include <tuple>
using G = vector<int>;
struct Model {
    int n, m, k;
    vector<P> p;
    vector<I> a, temp;
    vector<array<I, 3>> merge;
    vector<vector<int>> sets;
    vector<vector<pair<int, I>>> inc;
    I constant = 0;
    void bonus(int src, int dst, I w) {
        for (int i : sets[src])
            inc[i].emplace_back(dst, w);
    }
    void self(int src, I w) {
        for (int i : sets[src])
            a[i] -= w;
        bonus(src, src, 2 * w);
    }
    void mark(int i, int sign) {
        for (auto [group, w] : inc[i])
            for (int j : sets[group])
                temp[j] += sign * w;
    }
    void read() {
        cin >> n >> m >> k;
        p.resize(n);
        a.resize(n);
        inc.resize(n);
        temp.resize(n);
        for (auto &pnt : p)
            for (auto &v : pnt)
                cin >> v;
        for (I &v : a) {
            cin >> v;
            constant -= 2 * v;
        }
        merge.resize(n - 1);
        for (auto &e : merge)
            cin >> e[0] >> e[1] >> e[2];
        sets.resize(2 * n - 1);
        auto expand = [&](auto &self, int q) -> void {
            if (!sets[q].empty())
                return;
            if (q < n) {
                sets[q] = {q};
                return;
            }
            for (int u : {int(merge[q - n][0]), int(merge[q - n][1])}) {
                self(self, u);
                sets[q].insert(sets[q].end(), sets[u].begin(), sets[u].end());
            }
        };
        for (int l = 0; l < m; ++l) {
            int size;
            I q;
            cin >> q >> size;
            constant += q * (3 * size - 2);
            for (int j = 0; j < size; ++j) {
                int count;
                cin >> count;
                sets.emplace_back(count);
                for (auto &v : sets.back())
                    cin >> v;
                self(int(sets.size()) - 1, q);
            }
        }
        for (int l = 0; l < k; ++l) {
            int count;
            I q, t;
            cin >> q >> t >> count;
            map<int, I> w;
            constant -= t * q;
            for (int j = 0; j < count; ++j) {
                int u, v;
                I z;
                cin >> u >> v >> z;
                z *= q;
                expand(expand, u);
                expand(expand, v);
                bonus(u, v, z);
                bonus(v, u, z);
                w[u] = max(w[u], z);
                w[v] = max(w[v], z);
            }
            for (auto [u, z] : w) {
                self(u, z);
                constant += 2 * z;
            }
        }
        if (!cin)
            throw runtime_error("bad data");
    }
    // Enumerate all pairs below the laminar height. The current tree need
    // not be the true MST. Additional candidates may tighten its next pass.
    template <class Emit> void scan(Emit emit, I eps = 0) {
        vector<vector<int>> vs(2 * n - 1);
        for (int i = 0; i < n; ++i)
            vs[i] = {i};
        for (int j = 0; j < n - 1; ++j) {
            auto [x, y, w] = merge[j];
            if (vs[x].size() > vs[y].size())
                swap(x, y);
            for (int v : vs[x]) {
                mark(v, 1);
                auto h = w - a[v];
                for (int u : vs[y]) {
                    auto rem = h - a[u] - temp[u];
                    if (rem <= eps)
                        continue;
                    auto d2 = dist2(p[u], p[v]);
                    if (rem <= D && d2 >= sq(rem + 4))
                        continue;
                    auto len = arc(d2);
                    if (len + eps < rem)
                        emit(min(u, v), max(u, v), len, j, len - rem);
                }
                mark(v, -1);
            }
            vs[n + j].swap(vs[y]);
            vs[n + j].insert(vs[n + j].end(), vs[x].begin(), vs[x].end());
            vector<int>().swap(vs[x]);
        }
    }
    void pricing() {
        I pd;
        cin >> pd;

        auto emit = [&](int u, int v, I w, int j, I gap) {
            cout << u << ' ' << v << ' ' << w << ' ' << j + n << ' ' << gap << '\n';
        };
        for (int i = 0; i < n; ++i)
            if (a[i] < pd - 2)
                emit(i, n, 0, -1 - n, a[i] - pd);
        scan(emit, 2);
    }
    void mst() {
        int count;
        cin >> count;
        vector<pair<int, int>> edges(count);
        for (auto &[u, v] : edges)
            cin >> u >> v;
        sort(edges.begin(), edges.end());
        vector<tuple<I, int, int>> cand;
        int last = -1;
        for (auto [u, v] : edges) {
            if (u == n || v == n)
                continue;
            if (last != u) {
                if (last >= 0)
                    mark(last, -1);
                last = u;
                mark(u, 1);
            }
            cand.emplace_back(a[u] + a[v] + temp[v] + arc(dist2(p[u], p[v])), u, v);
        }
        if (last >= 0)
            mark(last, -1);
        I first = INF, second = INF;
        for (I v : a) {
            if (v < first) {
                second = first;
                first = v;
            } else if (v < second)
                second = v;
        }
        for (int loop = 0; loop < 30; ++loop) {
            vector<int> comp(2 * n - 1, -1);
            auto find = [&](int i) {
                while (comp[i] != -1) {
                    int j = comp[i];
                    if (comp[j] != -1)
                        comp[i] = comp[j];
                    i = comp[i];
                }
                return i;
            };
            I value = constant + first + second;
            sort(cand.begin(), cand.end());
            vector<int> tree;
            int t = n;
            for (auto [w, u, v] : cand) {
                int x = find(u), y = find(v);
                if (x == y)
                    continue;
                value += w;
                tree.push_back(u);
                tree.push_back(v);
                merge[t - n] = {x, y, w};
                comp[x] = comp[y] = t++;
                if (t == 2 * n - 1)
                    break;
            }
            if (t != 2 * n - 1)
                throw runtime_error("disconnected candidate graph");
            size_t pre = cand.size();
            scan([&](int u, int v, I w, int j, I gap) {
                cand.emplace_back(merge[j][2] + gap, u, v);
                if (cand.size() > 5000000)
                    throw runtime_error("candidate overflow");
            });
            cerr << "pass " << loop << " value " << value << " add " << cand.size() - pre << "\n";
            if (pre == cand.size()) {
                cout << value << '\n';
                for (int v : tree)
                    cout << v << ' ';
                cout << '\n';
                return;
            }
        }
        throw runtime_error("mst failed to converge");
    }
};
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Model m;
    m.read();
    if (argc > 1)
        m.mst();
    else
        m.pricing();
}
