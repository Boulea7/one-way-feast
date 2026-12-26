// Compute conservative costs of inserting a nonempty chain of new stops
// between any two old stops, or before/after all old stops.
namespace margins {
struct Cluster {
    int left = -1, right = -1, size = 1;
    I height = 0;
};

constexpr int MAX_EXTRA = 2048;
struct Row {
    P point;
    I endpoint = INF;
    vector<I> near;
    vector<unsigned char> ready;

    Row(P p, int n) : point(p), near(2 * n - 1), ready(2 * n - 1) {}
};

struct GapScan {
    Witness &w;
    int n;
    int m;
    vector<P> extra;
    vector<Cluster> tree;
    vector<int> order;
    I second = INF;
    vector<vector<I>> result;

    explicit GapScan(Witness &wit, int count)
        : w(wit), n(int(w.vertices.size())), m(count), extra(m), tree(2 * n - 1),
          result(m, vector<I>(m, INF)) {}

    void flatten() {
        // The tree edges are already in nondecreasing order. The height at
        // which i and j first meet equals their maximum path edge weight.
        // Reproducible merge shape when distinct tree edges tie.
        sort(w.merges.begin(), w.merges.end(),
             [](const auto &x, const auto &y) { return x[2] != y[2] ? x[2] < y[2] : x < y; });
        vector<int> parent(n), label(n);
        iota(parent.begin(), parent.end(), 0);
        iota(label.begin(), label.end(), 0);
        auto find = [&](int i) {
            while (parent[i] != i) {
                parent[i] = parent[parent[i]];
                i = parent[i];
            }
            return i;
        };
        for (int t = n; t < 2 * n - 1; ++t) {
            auto [i, j, h] = w.merges[t - n];
            int a = find(int(i)), b = find(int(j));
            auto &u = tree[t];
            u.left = label[a];
            u.right = label[b];
            u.height = h;
            u.size = tree[u.left].size + tree[u.right].size;
            parent[b] = a;
            label[a] = t;
        }
        // Internal nodes in preorder. A subtree with s leaves has
        // s-1 internal nodes, so we can skip it without recursion.
        vector<int> stack{2 * n - 2};
        while (!stack.empty()) {
            int t = stack.back();
            stack.pop_back();
            if (t < n)
                continue;
            order.push_back(t);
            stack.push_back(tree[t].right);
            stack.push_back(tree[t].left);
        }
    }

    I exact(Row &a, int t) const {
        if (a.ready[t])
            return a.near[t];
        if (t < n) {
            const auto &v = w.vertices[t];
            a.near[t] = arc(dist2(v.pos, a.point)) + v.price;
        } else {
            // Best-first descent tightens the pruning threshold early.
            // Keep an explicit stack for a possibly unbalanced merge tree.
            I best = INF;
            vector<int> stack{t};
            while (!stack.empty()) {
                int x = stack.back();
                stack.pop_back();
                if (a.near[x] >= best)
                    continue;
                if (a.ready[x] || x < n)
                    best = min(best, exact(a, x));
                else {
                    int l = tree[x].left, r = tree[x].right;
                    if (a.near[l] > a.near[r])
                        swap(l, r);
                    stack.push_back(r);
                    stack.push_back(l);
                }
            }
            a.near[t] = best;
        }
        a.ready[t] = 1;
        return a.near[t];
    }

    void search(int x, int y, Row &a, Row &b, I height, I &best, int depth = 0) const {
        const auto &u = tree[x], &v = tree[y];
        I lower = a.near[x] + b.near[y] - height;
        if (lower >= best)
            return;
        // Only omit nonnegative corrections, as in the original verifier.
        if (depth >= 96) {
            best = min(best, exact(a, x) + exact(b, y) - height);
            return;
        }
        if (x < n && y < n) {
            lower = exact(a, x) + exact(b, y) - height;
            if (lower >= best)
                return;
            for (int term : w.incidence[x]) {
                const auto &item = w.terms[term];
                if (binary_search(item.set.begin(), item.set.end(), y))
                    lower += item.twice;
            }
            best = min(best, lower);
            return;
        }
        if (u.size < v.size) {
            search(y, x, b, a, height, best, depth + 1);
            return;
        }
        int l = u.left, r = u.right;
        if (a.near[l] > a.near[r])
            swap(l, r);
        search(l, y, a, b, height, best, depth + 1);
        search(r, y, a, b, height, best, depth + 1);
    }

    I gap(Row &a, Row &b) const {
        I best = min(a.endpoint, b.endpoint);
        for (int k = 0; k < n - 1;) {
            int t = order[k];
            const auto &u = tree[t];
            // h(i,j) <= height(t) for ALL pairs within t. The correction
            // terms are nonnegative, even if the merge height is negative.
            if (a.near[t] + b.near[t] - u.height >= best) {
                k += u.size - 1;
                continue;
            }
            search(u.left, u.right, a, b, u.height, best);
            if (&a != &b)
                search(u.left, u.right, b, a, u.height, best);
            ++k;
        }
        return best;
    }

    vector<Row> block(int start, int size) const {
        vector<Row> rows;
        rows.reserve(min(m - start, size));
        for (int j = start; j < min(m, start + size); ++j) {
            Row &a = rows.emplace_back(extra[j], n);
            for (int i = 0; i < n; ++i) {
                const auto &v = w.vertices[i];
                // arc(d2) >= clamp(floor(sqrt(d2))-4,0,D). Use the chord
                // only to prune. Every surviving leaf gets the exact arc.
                I d = max(I(0), min(D, isqrt(dist2(v.pos, a.point)) - 4));
                a.near[i] = d + v.price;
                I penalty = max(I(0), v.price - second);
                if (d + penalty < a.endpoint)
                    a.endpoint = min(a.endpoint, exact(a, i) - v.price + penalty);
            }
            for (int t = n; t < 2 * n - 1; ++t)
                a.near[t] = min(a.near[tree[t].left], a.near[tree[t].right]);
        }
        return rows;
    }

    void compute() {
        flatten();
        for (auto &t : w.terms)
            sort(t.set.begin(), t.set.end());
        I first = INF;
        for (const auto &v : w.vertices) {
            if (v.price < first) {
                second = first;
                first = v.price;
            } else if (v.price < second)
                second = v.price;
        }
        // Two blocks of at most ~600 MiB apiece. Always consider every
        // inter-block pair: the allowance cannot be summed block by block.
        int size = min(512, int((600LL << 20) / (18 * n)));
        for (int i = 0; i < m; i += size) {
            auto left = block(i, size);
            for (int j = i; j < m; j += size) {
                auto extra_rows = j == i ? vector<Row>{} : block(j, size);
                auto &right = j == i ? left : extra_rows;
                for (int a = 0; a < int(left.size()); ++a)
                    for (int b = i == j ? a : 0; b < int(right.size()); ++b)
                        result[i + a][j + b] = result[j + b][i + a] = gap(left[a], right[b]);
            }
        }
    }
};

bool write(Witness &w) {
    int m;
    if (!(cin >> m) || m < 1 || m > MAX_EXTRA)
        return false;
    GapScan scan(w, m);
    for (P &p : scan.extra)
        for (I &x : p)
            if (!(cin >> x) || x < -R || x > R)
                return false;
    scan.compute();
    cout << m << '\n';
    for (int a = 0; a < m; ++a) {
        for (int b = 0; b < m; ++b)
            cout << scan.result[a][b] << ' ';
        cout << '\n';
    }
    for (int a = 0; a < m; ++a) {
        for (int b = 0; b < m; ++b)
            cout << arc(dist2(scan.extra[a], scan.extra[b])) << ' ';
        cout << '\n';
    }
    return true;
}

// Floyd-Warshall on a nonnegative transformed distance matrix. This
// routine runs in a separate invocation so it has no access to the
// original witness and no share of the row-cache memory.
bool closure() {
    int n;
    if (!(cin >> n) || n < 1 || n > MAX_EXTRA)
        return false;
    vector<vector<I>> d(n, vector<I>(n));
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < i; ++j) {
            I x;
            if (!(cin >> x) || x < 0 || x > 4 * D)
                return false;
            d[i][j] = d[j][i] = x;
        }
    string extra;
    if (cin >> extra)
        return false;
    for (int k = 0; k < n; ++k) {
        const I *via = d[k].data();
        for (int i = 0; i < n; ++i) {
            if (i == k)
                continue;
            I *row = d[i].data();
            I cost = row[k];
            for (int j = 0; j < n; ++j)
                row[j] = min(row[j], cost + via[j]);
        }
    }
    for (int i = 1; i < n; ++i) {
        for (int j = 0; j < i; ++j)
            cout << d[i][j] << ' ';
        cout << '\n';
    }
    return true;
}
} // namespace margins
