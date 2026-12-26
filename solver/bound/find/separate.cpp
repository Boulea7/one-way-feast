// Find cuts in local path polytopes after contracting tight subsets. No supplied path.
#include <iostream>
#include <algorithm>
#include <map>
#include <vector>
#include <tuple>
#include <array>
#include <set>
#include <cmath>
#include <numeric>
#include <chrono>
using namespace std;
constexpr int K = 13, M = 32;
using A = array<double, M>;
struct Flat {
    int n, m;
    array<int, M> a, b;
    A x{}, p{}, bestvec{};
    int par[K], deg[K];
    int edge[M], nr;
    double tail[M + 1], best;
    int root(int i) {
        while (par[i] != i)
            i = par[i];
        return i;
    }
    void rec(int t, double v, A &z) {
        if (v > best + 1.e-8) {
            best = v;
            bestvec = z;
        }
        while (t < nr && v + tail[t] > best + 1.e-8) {
            int j = edge[t++];
            if (deg[a[j]] == 2 || deg[b[j]] == 2)
                continue;
            int u = root(a[j]), w = root(b[j]);
            if (u == w)
                continue;
            ++deg[a[j]];
            ++deg[b[j]];
            par[u] = w;
            z[j] = 1;
            rec(t, v + p[j], z);
            --deg[a[j]];
            --deg[b[j]];
            par[u] = u;
            z[j] = 0;
        }
    }
    void oracle() {
        nr = 0;
        for (int i = 0; i < n; ++i) {
            par[i] = i;
            deg[i] = 0;
        }
        for (int j = 0; j < m; ++j)
            if (p[j] > 1.e-9)
                edge[nr++] = j;
        sort(edge, edge + nr, [&](int i, int j) { return p[i] > p[j]; });
        tail[nr] = 0;
        for (int t = nr - 1; t >= 0; --t)
            tail[t] = tail[t + 1] + p[edge[t]];
        best = -1;
        A z{};
        rec(0, 0, z);
    }
    int calls = 0;
    // Primal: cover each edge demand x[e] by a conic sum of linear forests,
    // with minimum total weight. Revised simplex with singleton initial basis.
    double optimize(int budget) {
        A y = x, c, dir;
        A B[M];
        for (int i = 0; i < m; ++i) {
            fill_n(B[i].begin(), m, 0.0);
            B[i][i] = 1.0;
            c[i] = 1.;
        }
        while (++calls <= budget) {
            fill_n(p.begin(), m, 0.0);
            double goal = 0;
            for (int i = 0; i < m; ++i)
                if (c[i]) {
                    goal += y[i];
                    for (int j = 0; j < m; ++j)
                        p[j] += B[i][j];
                }
            if (goal <= 1. + 1.e-7)
                return 0.;
            int j = int(min_element(p.begin(), p.begin() + m) - p.begin());
            A col{};
            double cj = 1;
            if (p[j] < -1.e-8) {
                col[j] = -1.;
                cj = 0.;
            } else {
                oracle();
                if (best <= 1. + 1.e-7)
                    return goal - 1.;
                col = bestvec;
            }
            int l = -1;
            double ratio = 1.e100;
            for (int i = 0; i < m; ++i) {
                double d = 0;
                for (int j = 0; j < m; ++j)
                    d += B[i][j] * col[j];
                dir[i] = d;
                if (d > 1.e-9 && y[i] / d < ratio - 1.e-12) {
                    l = i;
                    ratio = y[i] / d;
                }
            }
            if (l == -1)
                return 0.;
            c[l] = cj;
            y[l] = ratio;
            for (int j = 0; j < m; ++j)
                B[l][j] /= dir[l];
            for (int i = 0; i < m; ++i)
                if (i != l && fabs(dir[i]) > 1.e-10) {
                    y[i] -= dir[i] * ratio;
                    for (int j = 0; j < m; ++j)
                        B[i][j] -= dir[i] * B[l][j];
                }
        }
        return 0.;
    }
};
struct Weighted {
    int a, b;
    double x;
};
struct Search {
    vector<vector<pair<int, double>>> adj;
    vector<int> size, group;
    vector<Weighted> support;
    vector<int> id;
    set<vector<int>> seen;
    set<vector<array<int, 3>>> exported;
    int budget = 330;
    int n = 0, N = 0, trycount = 0, dense = 0, viol = 0, stall = 0;
    long calls = 0;
    double total = 0, worst = 0;
    void test(vector<int> sel) {
        if (sel.size() < 5)
            return;
        sort(sel.begin(), sel.end());
        if (!seen.insert(sel).second)
            return;
        Flat tape;
        tape.m = 0;
        tape.n = int(sel.size());
        double sum = 0;
        for (int i = 0; i < tape.n; i++) {
            for (auto [v, w] : adj[sel[i]])
                if (v < sel[i]) {
                    int j = int(lower_bound(sel.begin(), sel.end(), v) - sel.begin());
                    if (sel[j] != v)
                        continue;
                    if (tape.m == M)
                        return;
                    int z = tape.m++;
                    tape.a[z] = i;
                    tape.b[z] = j;
                    tape.x[z] = w;
                    sum += w;
                }
        }
        ++trycount;
        if (tape.m < tape.n || sum < tape.n * .57)
            return;
        ++dense;
        double y = tape.optimize(budget);
        calls += tape.calls;
        if (tape.calls > budget)
            ++stall;
        if (y < 1.e-6)
            return;
        vector<array<int, 3>> cut;
        int scale = 1;
        for (; scale <= 200; ++scale) {
            bool ok = true;
            for (int j = 0; j < tape.m; ++j)
                if (fabs(tape.p[j] * scale - round(tape.p[j] * scale)) > 1.e-7)
                    ok = false;
            if (ok)
                break;
        }
        if (scale > 200)
            return;
        for (int j = 0; j < tape.m; ++j)
            if (tape.p[j] > 1.e-7)
                cut.push_back({sel[tape.a[j]], sel[tape.b[j]], int(round(tape.p[j] * scale))});
        if (!exported.insert(cut).second)
            return;
        ++viol;
        total += y * scale;
        worst = max(worst, y * scale);
        cout << scale << ' ' << cut.size();
        for (auto [a, b, x] : cut)
            cout << ' ' << a << ' ' << b << ' ' << x;
        cout << '\n';
    }
    void separate(int limit, int mode) {
        vector<int> marks(N, -1);
        vector<double> score(N, 0);
        for (int start = 0; start < N; ++start) {
            if (adj[start].size() < 3)
                continue;
            vector<int> sel{start}, touch;
            marks[start] = start;
            while (int(sel.size()) < limit) {
                for (auto [v, w] : adj[sel.back()])
                    if (marks[v] != start) {
                        if (score[v] == 0)
                            touch.push_back(v);
                        score[v] += mode % 2 ? (1. + .3 * w) : w;
                    }
                int best = -1;
                double val = 0;
                for (int v : touch)
                    if (marks[v] != start) {
                        double pri = score[v];
                        if (mode >= 2) {
                            unsigned r = (uint32_t(v) * 3723473u + uint32_t(start) * 12317u +
                                          uint32_t(mode) * 938351u) *
                                         3434027u;
                            r ^= r >> 16;
                            r *= 15511123u;
                            pri *= .5 + (r % 1000) * .001;
                        }
                        if (pri > val) {
                            best = v;
                            val = pri;
                        }
                    }
                if (best < 0)
                    break;
                marks[best] = start;
                sel.push_back(best);
            }
            for (int v : touch)
                score[v] = 0;
            test(sel);
        }
    }
    void run(int k, int reps, int maxcap, int geo) {
        budget = geo ? 330 : 120;
        int ne;
        cin >> n >> ne;
        N = 2 * n - 1;
        vector<int> left(N), right(N);
        size.assign(N, 1);
        vector<double> gap(N);
        for (int i = n; i < N; ++i) {
            cin >> left[i] >> right[i] >> gap[i];
            size[i] = size[left[i]] + size[right[i]];
        }
        support.resize(ne);
        for (auto &e : support)
            cin >> e.a >> e.b >> e.x;
        if (geo) {
            vector<array<double, 3>> lo(N), hi(N);
            for (int i = 0; i < n; ++i) {
                for (auto &v : lo[i])
                    cin >> v;
                hi[i] = lo[i];
            }
            for (int i = n; i < N; ++i) {
                double sum = 0;
                for (int j = 0; j < 3; ++j) {
                    lo[i][j] = min(lo[left[i]][j], lo[right[i]][j]);
                    hi[i][j] = max(hi[left[i]][j], hi[right[i]][j]);
                    sum += pow(hi[i][j] - lo[i][j], 2);
                }
                size[i] = int(ceil(sqrt(sum) / 10000.));
            }
        }
        for (int cap :
             {1, 2, 4, 7, 12, 20, 36, 60, 96, 160, 280, 500, 900, 1700, 3200, 6400, 12800, 26000}) {
            if (cap > maxcap)
                break;
            if (geo && cap < geo)
                continue;
            group.assign(N, -1);
            for (int i = N - 1; i >= 0; --i) {
                if (group[i] < 0 && (i < n || (size[i] <= cap && gap[i] < 1.e-7)))
                    group[i] = i;
                if (i >= n)
                    group[left[i]] = group[right[i]] = group[i];
            }
            map<pair<int, int>, double> f;
            for (auto [a, b, x] : support)
                if (a < n && b < n && group[a] != group[b])
                    f[minmax(group[a], group[b])] += x;
            adj.clear();
            adj.resize(N);
            for (auto [e, x] : f) {
                adj[e.first].emplace_back(e.second, x);
                adj[e.second].emplace_back(e.first, x);
            }
            for (int it = 0; it < reps; ++it)
                separate(k, it);
            cerr << cap << " tries " << trycount << " dense " << dense << " cuts " << viol
                 << " total " << total << " largest " << worst << " pivots " << calls << " stalls "
                 << stall << "\n";
        }
    }
};
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    if (argc > 1 && (atoi(argv[1]) < 5 || atoi(argv[1]) > K))
        return 2;
    Search a;
    a.run(argc > 1 ? atoi(argv[1]) : 8, argc > 2 ? atoi(argv[2]) : 1,
          argc > 3 ? atoi(argv[3]) : 2000, argc > 4 ? atoi(argv[4]) : 0);
}
