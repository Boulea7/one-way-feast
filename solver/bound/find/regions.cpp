// Candidate generator only. None of these floating point choices
// are used in certificate replay. Mode 0 suggests subtours by greedy
// contractions. Mode 1 suggests odd cuts with cheap crossing penalties.
#include <iostream>
#include <stdexcept>
#include <random>
#include <algorithm>
#include <vector>
#include <queue>
#include <tuple>
#include <map>
#include <numeric>
#include <cmath>
#include <set>
using namespace std;
constexpr double EPS = 1e-8;
struct Arc {
    int v, rev;
    double c;
};
struct Flow {
    int n;
    vector<vector<Arc>> g;
    vector<int> level, next, queue;
    vector<tuple<int, int, double>> restore;
    Flow(int n) : n(n), g(n), level(n), next(n), queue(n) {}
    void add(int u, int v, double c) {
        int a = g[u].size(), b = g[v].size();
        g[u].push_back({v, b, c});
        g[v].push_back({u, a, c});
    }
    bool bfs(int s, int t) {
        fill(level.begin(), level.end(), -1);
        int h = 0, l = 0;
        queue[h++] = s;
        level[s] = 0;
        while (l < h) {
            int u = queue[l++];
            for (auto e : g[u])
                if (e.c > EPS && level[e.v] < 0) {
                    level[e.v] = level[u] + 1;
                    if (e.v == t)
                        return true;
                    queue[h++] = e.v;
                }
        }
        return false;
    }
    double send(int u, int t, double v) {
        if (u == t)
            return v;
        double cur = 0;
        for (int &k = next[u]; k < (int)g[u].size(); ++k) {
            Arc &e = g[u][k];
            if (e.c <= EPS || level[e.v] != 1 + level[u])
                continue;
            double z = send(e.v, t, min(e.c, v - cur));
            if (z > EPS) {
                e.c -= z;
                g[e.v][e.rev].c += z;
                restore.emplace_back(u, k, z);
                cur += z;
                if (cur + EPS >= v)
                    return cur;
            }
        }
        return cur;
    }
    double run(int s, int t, double bound) {
        double val = 0;
        while (val + EPS < bound && bfs(s, t)) {
            fill(next.begin(), next.end(), 0);
            val += send(s, t, bound - val);
        }
        for (auto [u, k, z] : restore) {
            auto &e = g[u][k];
            e.c += z;
            g[e.v][e.rev].c -= z;
        }
        restore.clear();
        return val;
    }
};

struct Candidate {
    int n, m;
    vector<int> a, b;
    vector<double> x;
    vector<map<int, double>> g;
    vector<vector<int>> bag;
    vector<double> deg;
    vector<int> odd;
    queue<pair<int, int>> todo;
    set<vector<int>> emitted;
    int mode = 0;
    void read() {
        if (!(cin >> n >> m) || n < 1 || n > 1000001 || m < 0 || m > 20000000)
            throw runtime_error("bad graph size");
        a.resize(m);
        b.resize(m);
        x.resize(m);
        odd.assign(n, 0);
        g.resize(n);
        bag.resize(n);
        deg.resize(n);
        for (int i = 0; i < n; ++i)
            bag[i].push_back(i);
        for (int i = 0; i < m; ++i) {
            if (!(cin >> a[i] >> b[i] >> x[i]) || a[i] < 0 || a[i] >= n || b[i] < 0 || b[i] >= n ||
                a[i] == b[i] || !isfinite(x[i]))
                throw runtime_error("bad edge");
            int u = a[i], v = b[i];
            double y = x[i];
            if (mode && y > .5) {
                y = 1 - y;
                odd[u] ^= 1;
                odd[v] ^= 1;
            }
            if (y > EPS)
                add(u, v, y);
        }
    }
    void add(int u, int v, double c) {
        deg[u] += c;
        deg[v] += c;
        g[v][u] = (g[u][v] += c);
        if (g[u][v] + EPS >= 1)
            todo.push({u, v});
    }
    void emit(vector<int> part, double val) {
        if (part.empty() || part.size() == (size_t)n)
            return;
        if (part.size() > size_t(n / 2)) {
            vector<int> seen(n);
            for (int x : part)
                seen[x] = 1;
            part.clear();
            for (int i = 0; i < n; ++i)
                if (!seen[i])
                    part.push_back(i);
        }
        sort(part.begin(), part.end());
        if (!emitted.insert(part).second)
            return;
        cout << val << " " << part.size();
        for (int x : part)
            cout << " " << x;
        cout << "\n";
    }
    void compress() {
        while (!todo.empty()) {
            auto [u, v] = todo.front();
            todo.pop();
            if (!g[u].count(v))
                continue;
            if (mode == 0 && deg[u] + deg[v] - 2 * g[u][v] > 2 + EPS)
                continue;
            merge(u, v, false);
        }
    }

    void merge(int u, int v, bool report = true) {
        if (bag[u].size() < bag[v].size())
            swap(u, v);
        deg[u] -= g[u][v];
        g[u].erase(v);
        g[v].erase(u);
        for (auto [w, z] : g[v]) {
            g[w].erase(v);
            deg[w] -= z;
            add(u, w, z);
        }
        g[v].clear();
        bag[u].insert(bag[u].end(), bag[v].begin(), bag[v].end());
        bag[v].clear();
        odd[u] ^= odd[v];
        if (!mode && deg[u] < 2 - 1.e-6)
            emit(bag[u], deg[u]);
        if (report && mode && odd[u] && deg[u] < 1 - 1.e-6)
            emit(bag[u], deg[u]);
    }
    bool heavy() {
        bool changed = false;
        for (int u = 0; u < n; ++u) {
            if (g[u].empty())
                continue;
            int v = -1;
            for (auto [w, z] : g[u]) {
                if (z + 1.e-7 >= (mode ? 1. : 2.) ||
                    ((!mode || !odd[u]) && 2 * z + 1.e-7 >= deg[u])) {
                    v = w;
                    break;
                }
            }
            if (v >= 0) {
                merge(u, v);
                changed = true;
            }
        }
        return changed;
    }
    // Try further contractions in maximum-adjacency order.
    bool mao() {
        vector<double> current(n, 0.);
        priority_queue<pair<double, int>> todo;
        vector<int> label(n);
        iota(label.begin(), label.end(), 0);
        for (int i = 0; i < n; ++i)
            if (!g[i].empty())
                todo.push({0., i});
        vector<pair<int, int>> selected;
        while (!todo.empty()) {
            auto [w, u] = todo.top();
            todo.pop();
            if (current[u] < 0.)
                continue;
            current[u] = -1.;
            for (auto [v, z] : g[u]) {
                if (current[v] < 0.)
                    continue;
                if ((current[v] += z) >= (mode ? 1. : 2.) - 1.e-7)
                    selected.emplace_back(u, v);
                todo.push({current[v], v});
            }
        }
        auto find = [&](int u) {
            while (label[u] != u) {
                label[u] = label[label[u]];
                u = label[u];
            }
            return u;
        };
        for (auto [u, v] : selected) {
            int x = find(u), y = find(v);
            if (x == y)
                continue;
            if (bag[x].size() < bag[y].size())
                swap(x, y);
            merge(x, y);
            label[y] = x;
        }
        return !selected.empty();
    }
    void reduce() {
        for (int step = 0; step < 200; ++step) {
            while (heavy()) {
            }
            if (!mao())
                break;
        }
    }

    void greedy(unsigned seed) {
        std::mt19937 rng(seed);
        using Scored = tuple<double, int, int, int, int>;
        priority_queue<Scored> jobs;
        vector<int> stamp(n);
        auto push = [&](int u, int v, double c) {
            double noise = .9 + .2 * double(rng()) / rng.max();
            if (seed % 4 == 0)
                noise = 1.;
            double score = c;
            if (seed % 4 == 1)
                score /= max(.01, min(deg[u], deg[v]));
            else if (seed % 4 == 2)
                score /= max(.01, deg[u] + deg[v]);
            else if (seed % 4 == 3)
                score /= 1 + .01 * min(bag[u].size(), bag[v].size());
            jobs.emplace(score * noise, u, v, stamp[u], stamp[v]);
        };
        for (int u = 0; u < n; ++u)
            for (auto [v, c] : g[u])
                if (v > u)
                    push(u, v, c);
        while (!jobs.empty()) {
            auto [score, u, v, tu, tv] = jobs.top();
            jobs.pop();
            if (stamp[u] != tu || stamp[v] != tv)
                continue;
            if (bag[u].size() < bag[v].size())
                swap(u, v);
            merge(u, v);
            ++stamp[u];
            ++stamp[v];
            for (auto [w, c] : g[u])
                push(u, w, c);
        }
    }
    // Partial Gomory-Hu search. Stop flows as soon as the
    // violation threshold is out of reach.
    void gh() {
        vector<int> ids;
        for (int i = 0; i < n; ++i)
            if (!g[i].empty())
                ids.push_back(i);
        sort(ids.begin(), ids.end(), [&](int u, int v) { return g[u].size() > g[v].size(); });
        int N = ids.size();
        cerr << "N " << N << " pre " << emitted.size() << "\n";
        if (!N || N > 12000)
            return;
        vector<int> rev(n, -1), parent(N);
        Flow flow(N);
        for (int i = 0; i < N; ++i)
            rev[ids[i]] = i;
        for (int i : ids)
            for (auto [j, w] : g[i])
                if (i < j)
                    flow.add(rev[i], rev[j], w);
        double lim = mode ? 1. : 2.;
        for (int s = 1; s < N; ++s) {
            int t = parent[s];
            double f = flow.run(s, t, lim);
            if (f >= lim - 1.e-7)
                continue;
            vector<int> part;
            int parity = 0;
            for (int i = 0; i < N; ++i)
                if (flow.level[i] >= 0) {
                    if (i > s && parent[i] == t)
                        parent[i] = s;
                    int u = ids[i];
                    part.insert(part.end(), bag[u].begin(), bag[u].end());
                    parity ^= odd[u];
                }
            if (!mode || parity)
                emit(part, f);
        }
        cerr << "found " << emitted.size() << "\n";
    }
};
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Candidate c;
    if (argc != 2)
        return 2;
    c.mode = atoi(argv[1]);
    c.read();
    c.compress();
    if (c.mode)
        c.reduce();
    else {
        for (unsigned rep = 0; rep < 8; ++rep) {
            Candidate r = c;
            r.greedy(rep);
            c.emitted.swap(r.emitted);
        }
        return 0;
    }
    c.gh();
}
