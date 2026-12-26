#include "metric.h"
struct Edge {
    I weight = INF;
    int a = -1, b = -1;
    I len = 0;
};
struct Node {
    P lo, hi;
    int begin, end, left = -1, right = -1, color = -1, cover = 0;
    I price = 0;
    I distance2(P p) const {
        I s = 0;
        for (int j = 0; j < 3; ++j)
            s += sq(p[j] - clamp(p[j], lo[j], hi[j]));
        return s;
    }
};
// The threshold components of a minimum spanning tree form a laminar family.
// Reward the two crossings required by a tour through the extra dummy vertex.
struct Cut {
    int parent;
    I reward = 0, prefix = 0;
};
struct Tree {
    int n;
    // A comb can only increase this residual edge cost. The KD box
    // bound may safely ignore it, but both leaf and warm edges need it.
    vector<vector<pair<int, I>>> bonus;
    I fee(int a, int b) const {
        if (a > b)
            swap(a, b);
        const auto &row = bonus[a];
        auto e = lower_bound(row.begin(), row.end(), make_pair(b, I(0)));
        return e != row.end() && e->first == b ? e->second : 0;
    }
    vector<P> pos;
    vector<I> price;
    vector<Cut> cuts{{0}};
    vector<int> group;
    int lca(int a, int b) const {
        while (a != b) {
            if (a > b)
                a = cuts[a].parent;
            else
                b = cuts[b].parent;
        }
        return a;
    }
    // The price search uses every Kruskal component, including the leaves.
    // Ancestors have larger indices. Equal-height merges contribute zero.
    vector<int> up;
    vector<I> gap;
    void clusters(bool search) {
        struct Merge {
            int a, b;
            I len;
        };
        vector<Merge> h(n, Merge{-1, -1, 0});
        sort(edges.begin(), edges.end(), [](Edge a, Edge b) { return a.len < b.len; });
        fill(parent.begin(), parent.end(), -1);
        vector<int> root(n);
        iota(root.begin(), root.end(), 0);
        for (auto e : edges) {
            int a = find(e.a), b = find(e.b);
            if (parent[a] > parent[b])
                swap(a, b);
            parent[a] += parent[b];
            parent[b] = a;
            h.push_back({root[a], root[b], e.len});
            root[a] = int(h.size()) - 1;
        }
        if (search) {
            up.resize(h.size());
            gap.resize(h.size());
        }
        vector<int> owner(h.size()), depth(h.size());
        for (int i = int(h.size()) - 1; i >= n; --i) {
            for (int child : {h[i].a, h[i].b}) {
                if (search) {
                    up[child] = i;
                    gap[child] = h[i].len - h[child].len;
                }
                owner[child] = owner[i];
                depth[child] = depth[i];
                if (child >= n && depth[i] < 48 && 5 * h[i].len > 6 * h[child].len) {
                    owner[child] = int(cuts.size());
                    ++depth[child];
                    cuts.push_back({owner[i]});
                }
            }
        }
        // Canonical numbering makes the witness portable across MST tie breaks.
        vector<int> remap(cuts.size());
        vector<Cut> ordered{{0}};
        for (int i = 0; i < n; ++i) {
            vector<int> ancestors;
            for (int j = owner[i]; j && !remap[j]; j = cuts[j].parent)
                ancestors.push_back(j);
            for (auto j = ancestors.rbegin(); j != ancestors.rend(); ++j) {
                remap[*j] = int(ordered.size());
                ordered.push_back({remap[cuts[*j].parent]});
            }
            group[i] = remap[owner[i]];
        }
        cuts.swap(ordered);
        // The new search only changes point prices. Keep the v1 reward slots
        // at zero, skipping LCA lookups. Replay still supports arbitrary cuts.
        if (search) {
            fill(group.begin(), group.end(), 0);
            return;
        }
        for (auto it = nodes.rbegin(); it != nodes.rend(); ++it) {
            if (it->left < 0) {
                it->cover = group[order[it->begin]];
                for (int k = it->begin + 1; k < it->end; ++k)
                    it->cover = lca(it->cover, group[order[k]]);
            } else
                it->cover = lca(nodes[it->left].cover, nodes[it->right].cover);
        }
    }
    I correction(int a, int other) const { return 2 * cuts[lca(group[a], other)].prefix; }
    vector<int> order, parent, color, degree;
    vector<Node> nodes;
    vector<Edge> best, edges, warm;
    Tree(vector<P> points)
        : n(int(points.size())), bonus(n), pos(std::move(points)), price(n), group(n), order(n), parent(n),
          color(n), degree(n), best(n) {
        iota(order.begin(), order.end(), 0);
        build(0, n);
    }
    int build(int s, int t) {
        int i = int(nodes.size());
        nodes.push_back({pos[order[s]], pos[order[s]], s, t});
        Node &v = nodes[i];
        int axis = 0;
        for (int j = 0; j < 3; ++j) {
            for (int k = s; k < t; ++k) {
                I x = pos[order[k]][j];
                v.lo[j] = min(v.lo[j], x);
                v.hi[j] = max(v.hi[j], x);
            }
            if (v.hi[j] - v.lo[j] > v.hi[axis] - v.lo[axis])
                axis = j;
        }
        if (t - s > 12) {
            int m = (s + t) / 2;
            nth_element(order.begin() + s, order.begin() + m, order.begin() + t, [&](int a, int b) {
                return pos[a][axis] == pos[b][axis] ? a < b : pos[a][axis] < pos[b][axis];
            });
            int l = build(s, m), r = build(m, t);
            nodes[i].left = l;
            nodes[i].right = r;
        }
        return i;
    }
    int find(int i) {
        while (parent[i] >= 0) {
            int p = parent[i];
            if (parent[p] >= 0)
                parent[i] = parent[p];
            i = p;
        }
        return i;
    }
    void refresh() {
        for (auto it = nodes.rbegin(); it != nodes.rend(); ++it) {
            Node &v = *it;
            if (v.left < 0) {
                v.color = color[order[v.begin]];
                v.price = INF;
                for (int k = v.begin; k < v.end; ++k) {
                    int j = order[k];
                    if (color[j] != v.color)
                        v.color = -1;
                    v.price = min(v.price, price[j]);
                }
            } else {
                auto &l = nodes[v.left], &r = nodes[v.right];
                v.color = l.color == r.color ? l.color : -1;
                v.price = min(l.price, r.price);
            }
        }
    }
    // If floor(sqrt(d2)) - 4 >= limit, even the chord bound suffices.
    static bool pruned(I d2, I limit) { return limit <= 0 || (limit < D && d2 >= sq(limit + 4)); }
    void visit(int a, int id, I d2, Edge &e) const {
        const Node &v = nodes[id];
        if (v.color == color[a] ||
            pruned(d2, e.weight - price[a] - v.price - correction(a, v.cover)))
            return;
        if (v.left < 0) {
            for (int k = v.begin; k < v.end; ++k) {
                int b = order[k];
                if (color[a] == color[b])
                    continue;
                I z = dist2(pos[a], pos[b]), base = price[a] + price[b] + correction(a, group[b]);
                if (pruned(z, e.weight - base))
                    continue;
                I len = arc(z);
                base += fee(a, b);
                if (len + base < e.weight)
                    e = {len + base, a, b, len};
            }
        } else {
            int l = v.left, r = v.right;
            I dl = nodes[l].distance2(pos[a]), dr = nodes[r].distance2(pos[a]);
            if (dl > dr) {
                swap(l, r);
                swap(dl, dr);
            }
            visit(a, l, dl, e);
            visit(a, r, dr, e);
        }
    }
    // For each component choose its cheapest outgoing edge. Last pass's tree
    // only seeds upper bounds. KD queries always cover the complete graph.
    I bound(const vector<I> &pi) {
        fill(parent.begin(), parent.end(), -1);
        fill(degree.begin(), degree.end(), 0);
        warm.swap(edges);
        edges.clear();
        I total = -2 * accumulate(pi.begin(), pi.end(), I(0));
        for (auto &c : cuts) {
            c.prefix = cuts[c.parent].prefix + c.reward;
            total += 2 * c.reward;
        }
        for (int i = 0; i < n; ++i)
            price[i] = pi[i] - cuts[group[i]].prefix;
        while (int(edges.size()) < n - 1) {
            for (int i = 0; i < n; ++i) {
                color[i] = find(i);
                best[i] = Edge{};
            }
            refresh();
            for (auto e : warm)
                if (color[e.a] != color[e.b]) {
                    e.weight = price[e.a] + price[e.b] + e.len + correction(e.a, group[e.b]) + fee(e.a, e.b);
                    for (int j : {color[e.a], color[e.b]})
                        if (e.weight < best[j].weight)
                            best[j] = e;
                }
            for (int i : order)
                visit(i, 0, 0, best[color[i]]);
            int before = int(edges.size());
            for (auto e : best)
                if (e.a >= 0) {
                    int a = find(e.a), b = find(e.b);
                    if (a == b)
                        continue;
                    if (parent[a] > parent[b])
                        swap(a, b);
                    parent[a] += parent[b];
                    parent[b] = a;
                    edges.push_back(e);
                    ++degree[e.a];
                    ++degree[e.b];
                    total += e.weight;
                }
            if (before == int(edges.size()))
                throw runtime_error("Boruvka made no progress");
        }
        auto [a, b] = endpoints(price);
        return total + price[a] + price[b];
    }
    pair<int, int> endpoints(const vector<I> &price) {
        int a = -1, b = -1;
        for (int i = 0; i < n; ++i) {
            if (a < 0 || price[i] < price[a]) {
                b = a;
                a = i;
            } else if (b < 0 || price[i] < price[b])
                b = i;
        }
        ++degree[a];
        ++degree[b];
        return {a, b};
    }
    // The sparse tree is only a source of search directions. It cannot
    // certify a lower bound, so this routine deliberately returns no cost.
    void trial_degrees(vector<Edge> &pool, const vector<I> &pi) {
        fill(parent.begin(), parent.end(), -1);
        fill(degree.begin(), degree.end(), 0);
        for (auto &e : pool)
            e.weight = e.len + pi[e.a] + pi[e.b];
        sort(pool.begin(), pool.end(), [](const Edge &a, const Edge &b) {
            return a.weight < b.weight;
        });
        int used = 0;
        for (const auto &e : pool) {
            int a = find(e.a), b = find(e.b);
            if (a == b)
                continue;
            if (parent[a] > parent[b])
                swap(a, b);
            parent[a] += parent[b];
            parent[b] = a;
            ++degree[e.a];
            ++degree[e.b];
            if (++used == n - 1)
                break;
        }
        endpoints(pi);
    }
    void extend(vector<Edge> &pool) const {
        if (pool.size() > size_t(6 * n))
            pool.clear(); // Always add a fresh spanning tree below.
        for (auto e : edges) {
            if (e.a > e.b)
                swap(e.a, e.b);
            pool.push_back(e);
        }
        sort(pool.begin(), pool.end(), [](const Edge &a, const Edge &b) {
            return make_pair(a.a, a.b) < make_pair(b.a, b.b);
        });
        pool.erase(unique(pool.begin(), pool.end(), [](const Edge &a, const Edge &b) {
            return a.a == b.a && a.b == b.b;
        }), pool.end());
    }
    I optimize(int iters, I best, vector<I> &proof) {
        vector<Edge> pool;
        vector<I> pi(n), shift(up.size());
        vector<double> momentum(up.size());
        vector<int> residual(up.size());
        // Rebuild frequently while learning the useful edges, then space
        // out the exact calls. The last iteration is always certified.
        int next = 1, interval = max(40, iters / 20);
        for (int k = 1; k <= iters; ++k) {
            // Sum degree errors upwards and propagate the price shifts down.
            fill(residual.begin(), residual.end(), 0);
            for (int i = 0; i < n; ++i)
                residual[i] = degree[i] - 2;
            for (int i = 0; i < 2 * n - 2; ++i)
                residual[up[i]] += residual[i];
            double u = double(iters - k + 1) / iters;
            for (int i = 2 * n - 3; i >= 0; --i) {
                momentum[i] = 0.85 * momentum[i] + 0.15 * clamp(residual[i], -2, 2);
                shift[i] = shift[up[i]] + llround(0.4 * u * u * gap[i] * momentum[i]);
                if (i < n)
                    pi[i] += shift[i];
            }
            // A common offset has no effect on the bound. Keep prices centered.
            auto [lo, hi] = minmax_element(pi.begin(), pi.end());
            I center = (*lo + *hi) / 2;
            for (auto &p : pi)
                p = clamp(p - center, -D, D);
            if (k != next && k != iters) {
                trial_degrees(pool, pi);
                continue;
            }
            next += clamp(k / 2, 1, interval);
            I cur = bound(pi); // Always on the complete graph.
            if (cur > best) {
                best = cur;
                proof = pi;
            }
            if (k != iters)
                extend(pool);
        }
        return best;
    }
};
