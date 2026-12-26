// Candidate finder, warm-start and certificate writer. Uses the repository solver's metric/tree.h.
#include "tree.h"
#include <map>
#include <set>
#include <tuple>
#include <queue>
#include <cstdio>
using namespace std;
using Group = vector<int>;
struct Comb {
    I q;
    vector<Group> sets;
};
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m))
        return 1;
    vector<P> pos(n);
    vector<I> p(n);
    for (auto &x : pos)
        for (I &y : x)
            cin >> y;
    I constant = 0;
    for (I &x : p)
        cin >> x;
    vector<vector<int>> incid(n);
    vector<pair<I, Group>> sets;
    for (int k = 0; k < m; ++k) {
        I q;
        int cnt;
        cin >> q >> cnt;
        constant += (3 * cnt - 2) * q;
        for (int j = 0; j < cnt; ++j) {
            int size;
            cin >> size;
            Group g(size);
            constant -= 2 * size * q;
            for (int &a : g) {
                cin >> a;
                p[a] -= q;
                incid[a].push_back(sets.size());
            }
            sets.emplace_back(2 * q, std::move(g));
        }
    }
    if (!cin)
        return 1;
    Tree t(pos);
    vector<I> tmp(n);
    vector<int> touched;
    for (int a = 0; a < n; ++a) {
        for (int j : incid[a])
            for (int b : sets[j].second)
                if (a < b) {
                    if (!tmp[b])
                        touched.push_back(b);
                    tmp[b] += sets[j].first;
                }
        sort(touched.begin(), touched.end());
        for (int b : touched) {
            t.bonus[a].emplace_back(b, tmp[b]);
            tmp[b] = 0;
        }
        touched.clear();
    }
    I value = t.bound(p) + constant;
    cout << value << '\n';
    sort(t.edges.begin(), t.edges.end(), [](Edge &a, Edge &b) { return a.weight < b.weight; });
    for (auto e : t.edges)
        cout << e.a << " " << e.b << " ";
    cout << '\n' << flush;
    if (argc == 1)
        return 0;
    int top = atoi(argv[1]);
    vector<int> root(n), parent(2 * n, -1);

    iota(root.begin(), root.end(), 0);
    vector<vector<int>> verts(n);
    for (int i = 0; i < n; ++i)
        verts[i].push_back(i);
    using Item = array<I, 5>;
    vector<priority_queue<Item>> heaps(n);
    int z = n;
    for (auto e : t.edges) {
        int a = root[e.a], b = root[e.b];
        if (verts[a].size() > verts[b].size())
            swap(a, b);
        // root index remains the largest component's original vertex

        int rx = a, ry = b;
        while (parent[rx] != -1)
            rx = parent[rx];
        while (parent[ry] != -1)
            ry = parent[ry];
        parent[rx] = parent[ry] = z;
        cout << rx << " " << ry << " " << e.weight << "\n";
        if (top > 0)
            for (int v : verts[a]) {
                for (auto j : incid[v])
                    for (int k : sets[j].second)
                        tmp[k] += sets[j].first;
                for (int w : verts[b]) {
                    I base = p[v] + p[w] - e.weight;
                    const auto &h = heaps[v], &g = heaps[w];
                    I lim = h.size() < top || g.size() < top ? INF : max(h.top()[0], g.top()[0]);
                    if (base > lim)
                        continue;
                    I d2 = dist2(pos[v], pos[w]);
                    if (lim - base < D && d2 > sq(lim - base + 4))
                        continue;
                    I d = arc(d2), alpha = d + base + tmp[w];
                    if (alpha < 0)
                        throw runtime_error("invalid tree");
                    if (alpha > lim)
                        continue;
                    Item it{alpha, min(v, w), max(v, w), d, z};
                    for (int u : {v, w}) {
                        auto &k = heaps[u];
                        if (k.size() == top && k.top() <= it)
                            continue;
                        if (k.size() == top)
                            k.pop();
                        k.push(it);
                    }
                }
                for (auto j : incid[v])
                    for (int k : sets[j].second)
                        tmp[k] -= sets[j].first;
            }
        for (int v : verts[a]) {
            root[v] = b;
            verts[b].push_back(v);
        }
        vector<int>().swap(verts[a]);
        ++z;
    }
    vector<Item> out;
    for (auto &h : heaps)
        while (!h.empty()) {
            out.push_back(h.top());
            h.pop();
        }
    sort(out.begin(), out.end());
    out.erase(unique(out.begin(), out.end()), out.end());
    for (auto &it : out)
        cout << it[1] << " " << it[2] << " " << it[3] << " " << it[4] << " " << it[0] << "\n";
}
