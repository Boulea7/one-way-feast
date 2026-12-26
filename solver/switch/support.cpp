// Full-graph penalized Boruvka. Search directions may use restricted trees,
// but every reported objective is computed on the complete graph.
#include "../bound/tree.h"

struct Dual {
    Tree tree;
    int n;
    vector<int> brand;
    vector<I> base;
    vector<array<I, 2>> low;
    vector<Edge> pool;
    I offset, penalty;

    Dual(vector<P> xyz, vector<int> labels, vector<I> initial, I fixed)
        : tree(std::move(xyz)), n(tree.n), brand(std::move(labels)), base(std::move(initial)),
          low(tree.nodes.size()), offset(fixed) {}

    void visit(int u, int id, I d2, Edge &best) {
        const auto &node = tree.nodes[id];
        if (node.color == tree.color[u])
            return;
        int c = brand[u];
        I cheapest = min(low[id][c], low[id][1 - c] + penalty);
        if (Tree::pruned(d2, best.weight - tree.price[u] - cheapest))
            return;
        if (node.left < 0) {
            for (int j = node.begin; j < node.end; ++j) {
                int v = tree.order[j];
                if (tree.color[u] == tree.color[v])
                    continue;
                I prices = tree.price[u] + tree.price[v];
                I extra = brand[v] == c ? 0 : penalty;
                I z = dist2(tree.pos[u], tree.pos[v]);
                if (Tree::pruned(z, best.weight - prices - extra))
                    continue;
                I len = arc(z) + tree.fee(u, v) + extra;
                if (prices + len < best.weight)
                    best = {prices + len, u, v, len};
            }
            return;
        }
        int a = node.left, b = node.right;
        I da = tree.nodes[a].distance2(tree.pos[u]), db = tree.nodes[b].distance2(tree.pos[u]);
        if (da > db) {
            swap(da, db);
            swap(a, b);
        }
        visit(u, a, da, best);
        visit(u, b, db, best);
    }

    I full(const vector<I> &p) {
        auto &t = tree;
        t.price = p;
        for (int id = int(t.nodes.size()) - 1; id >= 0; --id) {
            auto &node = t.nodes[id];
            low[id] = {INF, INF};
            if (node.left < 0) {
                for (int j = node.begin; j < node.end; ++j) {
                    int u = t.order[j];
                    I &x = low[id][brand[u]];
                    x = min(x, p[u]);
                }
            } else {
                for (int c : {0, 1})
                    low[id][c] = min(low[node.left][c], low[node.right][c]);
            }
        }
        I cost = offset - 2 * accumulate(p.begin(), p.end(), I(0));
        fill(t.degree.begin(), t.degree.end(), 0);
        fill(t.parent.begin(), t.parent.end(), -1);
        t.edges.swap(t.warm);
        t.edges.clear();
        while (int(t.edges.size()) < n - 1) {
            for (int u = 0; u < n; ++u) {
                t.color[u] = t.find(u);
                t.best[u] = Edge{};
            }
            t.refresh();
            for (auto e : t.warm) {
                if (t.color[e.a] == t.color[e.b])
                    continue;
                e.weight = e.len + p[e.a] + p[e.b];
                for (int root : {t.color[e.a], t.color[e.b]})
                    if (e.weight < t.best[root].weight)
                        t.best[root] = e;
            }
            for (int u : t.order)
                visit(u, 0, 0, t.best[t.color[u]]);
            size_t before = t.edges.size();
            for (auto e : t.best) {
                if (e.a < 0)
                    continue;
                int a = t.find(e.a), b = t.find(e.b);
                if (a == b)
                    continue;
                if (t.parent[a] > t.parent[b])
                    swap(a, b);
                t.parent[a] += t.parent[b];
                t.parent[b] = a;
                t.edges.push_back(e);
                cost += e.weight;
                ++t.degree[e.a];
                ++t.degree[e.b];
            }
            if (before == t.edges.size())
                throw runtime_error("incomplete tree");
        }
        auto [a, b] = t.endpoints(p);
        return cost + p[a] + p[b];
    }

    void run(int rounds, vector<I> p) {
        auto &t = tree;
        pool.clear();
        t.edges.clear(); // warm lengths depend on the penalty
        I best = full(p);
        if (rounds == 0) {
            cout << best << '\n';
            return;
        }
        vector<I> answer = p;
        vector<double> momentum(n);
        t.extend(pool);
        int next = 1;
        for (int k = 1; k <= rounds; ++k) {
            double u = double(rounds + 1 - k) / rounds;
            double step = .28 * abs(penalty) * u * u;
            for (int i = 0; i < n; ++i) {
                momentum[i] = .8 * momentum[i] + .2 * clamp(t.degree[i] - 2, -2, 2);
                I add = llround(step * momentum[i]);
                p[i] = clamp(p[i] + add, base[i] - D, base[i] + D);
            }
            if (k != next && k != rounds) {
                t.trial_degrees(pool, p);
                continue;
            }
            I value = full(p);
            if (value > best) {
                best = value;
                answer = p;
            }
            t.extend(pool);
            next += min(36, k + 1);
        }
        cout << best;
        for (int i = 0; i < n; ++i)
            cout << ' ' << answer[i] - base[i];
        cout << '\n';
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    I fixed;
    if (!(cin >> n >> m >> fixed) || n < 2 || n > 1000000 || m < 0)
        return 2;
    vector<P> xyz(n);
    vector<int> label(n);
    vector<I> base(n);
    for (int i = 0; i < n; ++i) {
        for (I &x : xyz[i])
            if (!(cin >> x) || x < -R || x > R)
                return 2;
        if (!(cin >> base[i] >> label[i]) || base[i] < -8 * D || base[i] > D ||
            label[i] < 0 || label[i] > 1)
            return 2;
    }
    Dual dual(std::move(xyz), label, base, fixed);
    for (int i = 0; i < m; ++i) {
        int a, b;
        I q;
        if (!(cin >> a >> b >> q) || a < 0 || b >= n || a >= b || q <= 0 || q > 18 * D)
            return 2;
        dual.tree.bonus[a].emplace_back(b, q);
    }
    for (auto &v : dual.tree.bonus)
        sort(v.begin(), v.end());
    int rounds;
    while (cin >> dual.penalty >> rounds) {
        if (dual.penalty < -D || dual.penalty > D || rounds < 0)
            return 2;
        auto p = base;
        for (auto &x : p) {
            I shift;
            if (!(cin >> shift) || shift < -D || shift > D)
                return 2;
            x += shift;
        }
        dual.run(rounds, p);
        cout.flush();
    }
}
