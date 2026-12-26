// Independent, complete-graph certificate replay. No candidate list,
// KD tree, Boruvka rounds, or search code are used here.
#include "metric.h"

struct Term {
    I twice;
    vector<int> set;
};

struct Vertex {
    P pos;
    I price;
    int id;
};

// Kruskal's component merges assign every unordered pair (u, v) to
// exactly one merge. Its threshold is the largest tree weight on the
// path from u to v. A cheaper edge would disprove the witness.
struct Witness {
    vector<Vertex> vertices;
    vector<Term> terms;
    vector<array<I, 3>> merges;
    vector<vector<int>> incidence;
    vector<I> correction;
    explicit Witness(int n) : vertices(n), incidence(n), correction(n) {}

    void mark(int v, int sign) {
        for (int j : incidence[v])
            for (int a : terms[j].set)
                correction[a] += sign * terms[j].twice;
    }
    bool check(I &total) {
        struct Link {
            int a, b;
            I weight;
        };
        int n = int(vertices.size());
        vector<Link> tree;
        for (int k = 1; k < n; ++k) {
            int a, b;
            if (!(cin >> a >> b) || a < 0 || b < 0 || a >= n || b >= n || a == b)
                return false;
            mark(a, 1);
            I w = arc(dist2(vertices[a].pos, vertices[b].pos)) + vertices[a].price +
                  vertices[b].price + correction[b];
            mark(a, -1);
            tree.push_back({a, b, w});
            total += w;
        }
        sort(tree.begin(), tree.end(), [](auto a, auto b) { return a.weight < b.weight; });
        vector<int> component(n);
        vector<vector<Vertex>> part(n);
        for (int i = 0; i < n; ++i) {
            component[i] = i;
            part[i].push_back(vertices[i]);
        }
        for (auto e : tree) {
            merges.push_back({e.a, e.b, e.weight});
            int x = component[e.a], y = component[e.b];
            if (x == y)
                return false;
            if (part[x].size() > part[y].size())
                swap(x, y);
            for (auto &a : part[x]) {
                mark(a.id, 1);
                for (const auto &b : part[y]) {
                    I need = e.weight - a.price - b.price;
                    if (need <= 0)
                        continue;
                    // arc(d2) >= min(D, floor(sqrt(d2)) - 4). All
                    // remaining pair-specific corrections are nonnegative.
                    I d2 = dist2(a.pos, b.pos);
                    if (need <= D && d2 >= sq(need + 4))
                        continue;
                    if (arc(d2) + correction[b.id] < need)
                        return false;
                }
                mark(a.id, -1);
                component[a.id] = y;
            }
            part[y].insert(part[y].end(), part[x].begin(), part[x].end());
            vector<Vertex>().swap(part[x]);
        }
        return true;
    }
};

#include "forest_check.h"
#include "margins.h"

int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    if (argc == 2 && string(argv[1]) == "--closure")
        return margins::closure() ? 0 : 2;
    int n, count;
    if (!(cin >> n >> count) || n < 2 || n > 1000000 || count < 0 || count > 1000000)
        return 2;
    Witness witness(n);
    auto &vertices = witness.vertices;
    for (int i = 0; i < n; ++i) {
        vertices[i].id = i;
        for (auto &x : vertices[i].pos)
            if (!(cin >> x) || x < -R || x > R)
                return 2;
    }
    I total = 0;
    for (auto &v : vertices) {
        if (!(cin >> v.price) || v.price < -D || v.price > D)
            return 2;
        total -= 2 * v.price;
    }

    auto &terms = witness.terms;
    auto &incidence = witness.incidence;
    vector<int> handle(n, -1), tooth(n, -1);
    int budget = 4000000;
    for (int j = 0; j < count; ++j) {
        I q;
        int m;
        // m includes the handle, so m-1 must be odd and >= 3.
        if (!(cin >> q >> m) || q <= 0 || q > D || m < 4 || m > 98 || m % 2)
            return 2;
        total += q * (3 * m - 2);
        for (int k = 0; k < m; ++k) {
            int size;
            if (!(cin >> size) || size < 2 || size > 2048 || (budget -= size) < 0)
                return 2;
            Term term{2 * q, {}};
            int inside = 0;
            for (int i = 0; i < size; ++i) {
                int a;
                if (!(cin >> a) || a < 0 || a >= n)
                    return 2;
                int &mark = k == 0 ? handle[a] : tooth[a];
                if (mark == j)
                    return 2; // duplicate element, or teeth are not disjoint
                mark = j;
                inside += handle[a] == j;
                term.set.push_back(a);
                incidence[a].push_back(int(terms.size()));
                vertices[a].price -= q;
                if (vertices[a].price < -8 * D)
                    return 2;
            }
            if (k > 0 && (inside == 0 || inside == size))
                return 2;
            terms.push_back(std::move(term));
        }
    }
    bool margins_mode = argc == 2 && string(argv[1]) == "--margins";
    if (argc > 1 && (argc != 2 || (!margins_mode && string(argv[1]) != "--forests") ||
                     !local_paths::read(witness, total, budget)))
        return 2;
    if (!witness.check(total))
        return 2;
    if (margins_mode && !margins::write(witness))
        return 2;
    string extra;
    if (cin >> extra)
        return 2;
    I first = INF, second = INF;
    for (const auto &v : vertices) {
        if (v.price < first) {
            second = first;
            first = v.price;
        } else if (v.price < second)
            second = v.price;
    }
    cout << total + first + second << '\n';
}
