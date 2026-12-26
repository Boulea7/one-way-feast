#include "tree.h"
#include <map>
#include <set>

// Prices and combs are heuristics. The independent checker receives just
// these integer witnesses plus the tree from the best complete-graph pass.
using Pair = pair<int, int>;
Pair key(int a, int b) { return minmax(a, b); }
struct Comb {
    vector<vector<int>> sets;
    I q = 0;
    double momentum = 0, scale = 0;
    int r = 0;
};
struct Search {
    Tree t;
    int n;
    vector<I> p, adj, shift, local_scale;
    vector<Edge> pool;
    vector<int> r;
    vector<double> momentum;
    vector<Comb> combs;
    vector<I> best_rewards;
    vector<Edge> best_tree;
    vector<I> best_price;
    I best;
    map<Pair, int> counts;
    set<vector<vector<int>>> seen;
    static constexpr int levels = 9;
    int round_id = 0;
    int entries_left = 4000000, pairs_left = 18000000;
    map<Pair, vector<int>> usage;
    Search(vector<P> pts, vector<I> pi, I baseline)
        : t(std::move(pts)), n(t.n), p(pi), adj(n), shift(2 * n), local_scale(n), r(2 * n),
          momentum(2 * n), best_price(pi), best(baseline) {
        t.bound(vector<I>(n));
        t.clusters(true);
        for (int i = 0; i < n; i++)
            local_scale[i] = max(I(100), t.gap[i]);
    }
    // A new batch starts with just the previous positive-reward terms.
    // Recompute the baseline on the full graph before generating new cuts.
    bool start(int count) {
        for (int j = 0; j < count; ++j) {
            Comb z;
            int m;
            if (!(cin >> z.q >> m) || z.q <= 0 || z.q > D || m < 4 || m > 98 || m % 2)
                return false;
            for (int k = 0; k < m; ++k) {
                int size;
                if (!(cin >> size) || size < 2 || size > 96 || (entries_left -= size) < 0 ||
                    (pairs_left -= size * (size - 1) / 2) < 0)
                    return false;
                z.sets.emplace_back(size);
                for (int &a : z.sets.back())
                    if (!(cin >> a) || a < 0 || a >= n)
                        return false;
            }
            for (int a : z.sets[0])
                z.scale += local_scale[a];
            z.scale *= .28 / z.sets[0].size();
            seen.insert(z.sets);
            best_rewards.push_back(z.q);
            combs.push_back(std::move(z));
        }
        prepare();
        I baseline = best;
        if (full() != baseline)
            return false;
        best_tree = t.edges;
        return true;
    }
    int registered = 0;
    void prepare() {
        // Incidences shared by the two endpoints contribute twice the reward.
        // Extend the index incrementally; a comb can charge the same pair twice.
        for (int j = registered; j < int(combs.size()); j++) {
            auto &z = combs[j];
            for (auto &u : z.sets)
                for (int a : u)
                    for (int b : u)
                        if (a < b)
                            usage[{a, b}].push_back(j);
        }
        registered = combs.size();
    }
    // -q * delta(S) assigns -q to each endpoint inside S, then
    // refunds 2q on internal edges. Tree::bound subtracts 2*sum(adj),
    // so cancel the extra 2q*|S| in the returned constant.
    I prices() {
        adj = p;
        I c = 0;
        for (auto &z : combs) {
            c += (3 * I(z.sets.size()) - 2) * z.q;
            for (auto &u : z.sets) {
                for (int a : u)
                    adj[a] -= z.q;
                c -= 2 * I(u.size()) * z.q;
            }
        }
        return c;
    }
    I full() {
        I c = prices();
        if (*min_element(adj.begin(), adj.end()) < -8 * D)
            return -INF;
        for (auto &v : t.bonus)
            v.clear();
        for (auto &[e, list] : usage) {
            I q = 0;
            for (int j : list)
                q += 2 * combs[j].q;
            if (q)
                t.bonus[e.first].emplace_back(e.second, q);
        }
        I cur = t.bound(adj) + c;
        if (cur > best) {
            best = cur;
            best_rewards.clear();
            for (auto &z : combs)
                best_rewards.push_back(z.q);
            best_tree = t.edges;
            best_price = p;
        }
        t.extend(pool);
        return cur;
    }
    struct Record {
        Edge e;
        vector<int> *u;
        int sample = 0;
    };
    vector<Record> records;
    vector<int> endpoint_count;
    void update() {
        records.clear();
        for (auto e : pool) {
            auto it = usage.find({e.a, e.b});
            records.push_back({e, it == usage.end() ? nullptr : &it->second});
        }
    }
    // Search gradients only. Restricted-tree lengths are never certified.
    void sparse(bool save) {
        prices();
        for (auto &z : combs)
            z.r = 3 * int(z.sets.size()) - 2;
        for (auto &record : records) {
            auto &e = record.e;
            auto u = record.u;
            e.weight = e.len + adj[e.a] + adj[e.b];
            if (u)
                for (int j : *u)
                    e.weight += 2 * combs[j].q;
        }
        sort(records.begin(), records.end(),
             [](const Record &a, const Record &b) { return a.e.weight < b.e.weight; });
        fill(t.parent.begin(), t.parent.end(), -1);
        fill(t.degree.begin(), t.degree.end(), 0);
        int used = 0;
        for (auto &record : records) {
            auto &e = record.e;
            auto u = record.u;
            int a = t.find(e.a), b = t.find(e.b);
            if (a == b)
                continue;
            if (t.parent[a] > t.parent[b])
                swap(a, b);
            t.parent[a] += t.parent[b];
            t.parent[b] = a;
            t.degree[e.a]++;
            t.degree[e.b]++;
            if (save)
                record.sample++;
            if (u)
                for (int j : *u)
                    combs[j].r += 2;
            if (++used == n - 1)
                break;
        }
        auto [a, b] = t.endpoints(adj);
        if (save) {
            endpoint_count[a]++;
            endpoint_count[b]++;
        }
        for (auto &z : combs)
            for (auto &u : z.sets)
                for (int a : u)
                    z.r -= t.degree[a];
    }
    void ascend(double step) {
        fill(r.begin(), r.end(), 0);
        for (int i = 0; i < n; i++)
            r[i] = t.degree[i] - 2;
        for (int i = 0; i < 2 * n - 2; i++)
            r[t.up[i]] += r[i];
        for (int i = 2 * n - 3; i >= 0; --i) {
            momentum[i] = .85 * momentum[i] + .15 * clamp(r[i], -2, 2);
            shift[i] = shift[t.up[i]] + llround(step * t.gap[i] * momentum[i]);
            if (i < n)
                p[i] = clamp(p[i] + shift[i], -D / 2, D / 2);
        }
        for (auto &z : combs) {
            z.momentum = .85 * z.momentum + .15 * clamp(z.r, -2, 2);
            z.q = clamp(z.q + llround(step * z.scale * z.momentum), I(0), I(1e8));
        }
    }
    // Average edge frequencies under small joint price updates, then
    // restore the best prices before testing any new inequalities.
    void average(int iterations) {
        counts.clear();
        endpoint_count.assign(n, 0);
        update();
        auto old = p;
        vector<I> q;
        for (auto &z : combs)
            q.push_back(z.q);
        for (int i = 0; i < iterations; i++) {
            sparse(i >= iterations / 2);
            ascend(0.00006);
            if ((round_id % 32 == 0 || combs.empty()) && (i == 0 || i == 4 || i == 14 || i == 36)) {
                full();
                update();
            }
        }
        p = old;
        for (size_t j = 0; j < combs.size(); j++) {
            auto &z = combs[j];
            z.q = q[j];
            z.momentum = 0;
        }
        fill(momentum.begin(), momentum.end(), 0);
        int s = iterations / 2;
        for (auto &rec : records)
            if (rec.sample)
                counts[{rec.e.a, rec.e.b}] = rec.sample;
        for (int i = 0; i < n; ++i)
            if (endpoint_count[i])
                counts[{i, n}] = endpoint_count[i];
        findcuts(s);
        prepare();
        update();
    }
    using Set = vector<int>;
    struct Support {
        int a, b;
        double x;
        I length;
    };
    // Connected components of fractional-frequency edges propose handles.
    // Frequent outgoing edges propose teeth. Test their violation using
    // the sample frequencies; only the combinatorial shape is mandatory.
    void detect(const vector<Set> &vertices, const vector<Support> &edges, double threshold) {
        int m = vertices.size();
        vector<int> cc(m, -1);
        auto root = [&](int a) {
            while (cc[a] >= 0)
                a = cc[a];
            return a;
        };
        vector<double> degree(m);
        vector<I> exterior(m, D);
        for (auto [i, j, x, len] : edges) {
            if (x > .2) {
                exterior[i] = min(exterior[i], len);
                exterior[j] = min(exterior[j], len);
            }
            degree[i] += x;
            degree[j] += x;
            if (x > threshold && x < 1 - threshold) {
                int a = root(i), b = root(j);
                if (a == b)
                    continue;
                if (cc[a] > cc[b])
                    swap(a, b);
                cc[a] += cc[b];
                cc[b] = a;
            }
        }
        vector<vector<int>> h(m);
        vector<vector<Pair>> f(m);
        vector<double> err(m);
        for (int a = 0; a < m; a++)
            h[root(a)].push_back(a);
        for (auto [i, j, x, len] : edges) {
            int a = root(i), b = root(j);
            if (a == b)
                continue;
            for (int v : {a, b}) {
                if (x > .5) {
                    f[v].emplace_back(i, j);
                    err[v] += degree[i] + degree[j] - 2 * x - 2;
                }
                err[v] += x;
            }
        }
        for (int i = 0; i < m; i++)
            if (h[i].size() >= 3 && f[i].size() >= 3 && f[i].size() % 2 &&
                err[i] < double(f[i].size()) + .97) {
                vector<Set> sets(1);
                auto add = [](Set &to, const Set &from) {
                    to.insert(to.end(), from.begin(), from.end());
                };
                for (int a : h[i])
                    add(sets[0], vertices[a]);
                if (sets[0].size() > 96)
                    continue;
                bool ok = true;
                set<int> used;
                for (auto [a, b] : f[i]) {
                    if (!used.insert(a).second || !used.insert(b).second) {
                        ok = false;
                        break;
                    }
                    sets.emplace_back(vertices[a]);
                    add(sets.back(), vertices[b]);
                }
                if (!ok)
                    continue;
                for (auto &u : sets) {
                    sort(u.begin(), u.end());
                    if (u.back() == n)
                        ok = false;
                }
                if (!ok)
                    continue;
                sort(sets.begin() + 1, sets.end());
                int entries = 0, pairs = 0;
                for (const auto &u : sets) {
                    int m = int(u.size());
                    entries += m;
                    pairs += m * (m - 1) / 2;
                }
                if (entries > entries_left || pairs > pairs_left)
                    continue;
                if (!seen.insert(sets).second)
                    continue;
                entries_left -= entries;
                pairs_left -= pairs;
                Comb z;
                z.sets = sets;
                for (int a : sets[0])
                    z.scale += local_scale[a];
                z.scale /= sets[0].size();
                double outside = 0;
                for (int a : h[i])
                    outside += exterior[a];
                outside /= h[i].size();
                z.scale = .28 * sqrt(z.scale * max(z.scale, outside));
                combs.push_back(z);
            }
    }
    // Contract disjoint, nearly certain edges. Each contracted vertex
    // stands for real store IDs. Never contract or include the dummy (n).
    void findcuts(int s) {
        vector<Set> vertices(n + 1);
        for (int i = 0; i <= n; ++i)
            vertices[i].push_back(i);
        vector<Support> edges;
        for (auto [e, x] : counts)
            edges.push_back({e.first, e.second, double(x) / s,
                             e.second == n ? INF : arc(dist2(t.pos[e.first], t.pos[e.second]))});
        for (int k = 0; k <= levels; k++) {
            for (double thr : {.08, .02, .18, .32, .42})
                detect(vertices, edges, thr);
            if (k == levels)
                break;
            if (round_id == 0)
                sort(edges.begin(), edges.end(),
                     [](auto &a, auto &b) { return a.length < b.length; });
            else {
                vector<pair<double, int>> order;
                uint32_t rng = round_id;
                for (int i = 0; i < int(edges.size()); i++) {
                    rng = rng * 1664525u + 1013904223u;
                    order.emplace_back(edges[i].length * (0.5 + (rng % 10000u) / 10000.0), i);
                }
                sort(order.begin(), order.end());
                auto old = edges;
                for (int i = 0; i < int(edges.size()); i++)
                    edges[i] = old[order[i].second];
            }
            vector<int> joined(vertices.size(), -1);
            vector<Set> next;
            for (auto [i, j, x, len] : edges)
                if (x > (.91 + .02 * (round_id % 5)) && len < INF && joined[i] < 0 &&
                    joined[j] < 0 && vertices[i].size() + vertices[j].size() <= 32) {
                    joined[i] = joined[j] = next.size();
                    next.push_back(vertices[i]);
                    next.back().insert(next.back().end(), vertices[j].begin(), vertices[j].end());
                }
            if (next.empty())
                break;
            for (int i = 0; i < int(vertices.size()); ++i)
                if (joined[i] < 0) {
                    joined[i] = next.size();
                    next.push_back(vertices[i]);
                }
            map<Pair, Support> out;
            for (auto e : edges) {
                auto [a, b] = key(joined[e.a], joined[e.b]);
                if (a == b)
                    continue;
                auto &v = out[{a, b}];
                if (!v.x)
                    v = {a, b, 0, INF};
                v.x += e.x;
                v.length = min(v.length, e.length);
            }
            edges.clear();
            for (auto &[id, e] : out)
                edges.push_back(e);
            vertices.swap(next);
        }
    }
    void run(int iters, double start) {
        for (int k = 0; k < iters; ++k) {
            sparse(false);
            double u = double(iters - k) / iters;
            ascend(start * u * u);
            if (k == 6 || k == 21 || k == 56 || ((k + 1) % 100 == 0) || k == iters - 1) {
                full();
                update();
            }
        }
        p = best_price;
        fill(momentum.begin(), momentum.end(), 0);
        for (size_t j = 0; j < combs.size(); j++) {
            combs[j].q = j < best_rewards.size() ? best_rewards[j] : 0;
            combs[j].momentum = 0;
        }
    }
};

int main() {
    int n, rounds, offset, count;
    I baseline;
    if (!(cin >> n >> baseline >> rounds) || n < 2 || n > 1000000 || rounds < 1 || rounds > 100)
        return 2;
    vector<P> pos(n);
    vector<I> pi(n);
    for (auto &v : pos)
        for (auto &x : v)
            if (!(cin >> x) || x < -R || x > R)
                return 2;
    for (auto &x : pi)
        if (!(cin >> x) || x < -D || x > D)
            return 2;
    if (!(cin >> offset >> count) || offset < 0 || offset + I(rounds) > 100 ||
        count < 0 || count > 1000000)
        return 2;
    Search a(std::move(pos), std::move(pi), baseline);
    // Allow the later batches room for the carried-over terms as well.
    if (offset)
        a.pairs_left *= 2;
    if (!a.start(count))
        return 2;
    for (int k = offset; k < offset + rounds; k++) {
        a.round_id = k;
        a.average(160);
        a.run(300, .016 / sqrt(1 + .3 * k));
        cerr << "comb round " << k + 1 << ", bound (cm) " << a.best << ", candidates "
             << a.combs.size() << "\n";
    }
    cout << a.best << ' ' << a.n << '\n';
    for (auto x : a.best_price)
        cout << x << ' ';
    cout << '\n';
    for (auto e : a.best_tree)
        cout << e.a << ' ' << e.b << ' ';
    cout << '\n';
    for (size_t j = 0; j < a.best_rewards.size(); j++)
        if (a.best_rewards[j]) {
            auto &z = a.combs[j];
            cout << a.best_rewards[j] << ' ' << z.sets.size();
            for (auto &u : z.sets) {
                cout << ' ' << u.size();
                for (int x : u)
                    cout << ' ' << x;
            }
            cout << '\n';
        }
}
