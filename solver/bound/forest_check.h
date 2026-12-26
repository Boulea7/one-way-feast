// Additional certificate terms for a free-end tour. Read after the v2 combs.
// A group index names a nonempty set of vertices. Groups used by the SAME
// inequality must be pairwise disjoint. Other inequalities can reuse them.
//
// Compress visits to each group into runs. Keep one run per group and discard
// the others. The retained rewarded edges lie on a path through the groups.
// Each discarded run can remove two edges of weight at most max_incident[g].
// For every valid route,
//     sum_g max_incident[g] * delta(g) - sum_ab weight[ab] * crossings(a,b)
//       >= 2 sum_g max_incident[g] - max_path_weight.
// The dummy vertex is outside every group. Unlisted pairs have weight zero.

namespace local_paths {
constexpr int LIMIT = 13;
using Weights = array<array<int, LIMIT>, LIMIT>;

int maximum(int n, const Weights &w) {
    // DP entries are bounded by 12 * 1000. The empty set is never read.
    vector<array<int, LIMIT>> f(1 << n);
    for (int s = 1; s < (1 << n); ++s) {
        for (int j = 0; j < n; ++j) {
            if (!(s >> j & 1))
                continue;
            int t = s ^ (1 << j);
            for (int k = 0; k < n; ++k)
                if (t >> k & 1)
                    f[s][j] = max(f[s][j], f[t][k] + w[k][j]);
        }
    }
    return *max_element(f.back().begin(), f.back().begin() + n);
}

bool read(Witness &wit, I &total, int &budget) {
    int n = int(wit.vertices.size()), groups, count;
    if (!(cin >> groups >> count) || groups < 0 || groups > 2 * n ||
        count < 0 || count > 100000)
        return false;
    vector<vector<int>> sets(groups);
    int storage = 4000000;
    for (auto &s : sets) {
        int m;
        if (!(cin >> m) || m < 1 || m > n || (storage -= m) < 0)
            return false;
        s.resize(m);
        int last = -1;
        for (int &v : s) {
            if (!(cin >> v) || v <= last || v >= n)
                return false;
            last = v;
        }
    }
    vector<int> used(n, -1);
    int work = 0;
    auto add = [&](int source, int target, I cost) {
        for (int v : sets[source])
            wit.incidence[v].push_back(int(wit.terms.size()));
        wit.terms.push_back({cost, sets[target]});
    };
    for (int j = 0; j < count; ++j) {
        I q;
        int mx, m;
        if (!(cin >> q >> mx >> m) || q < 1 || q > D || m < 1 ||
            m > LIMIT * (LIMIT - 1) / 2)
            return false;
        Weights w{};
        vector<int> id;
        auto index = [&](int t) {
            int k = int(find(id.begin(), id.end(), t) - id.begin());
            if (k == int(id.size()))
                id.push_back(t);
            return k;
        };
        for (int h = 0; h < m; ++h) {
            int a, b, v;
            if (!(cin >> a >> b >> v) || a < 0 || a >= groups || b < 0 || b >= groups ||
                a == b || v < 1 || v > 1000 || q * v > D)
                return false;
            int u = index(a), z = index(b);
            if (id.size() > LIMIT || w[u][z])
                return false;
            w[u][z] = w[z][u] = v;
        }
        int r = int(id.size());
        if ((work += 1 << r) > 100000000 || maximum(r, w) != mx)
            return false;
        total -= mx * q;
        for (int u = 0; u < r; ++u) {
            int a = id[u];
            if ((budget -= int(sets[a].size())) < 0)
                return false;
            I peak = q * *max_element(w[u].begin(), w[u].end());
            total += 2 * peak;
            for (int v : sets[a]) {
                if (used[v] == j || (wit.vertices[v].price -= peak) < -8 * D)
                    return false;
                used[v] = j;
            }
            add(a, a, 2 * peak);
            for (int z = 0; z < r; ++z)
                if (w[u][z]) {
                    if ((storage -= int(sets[a].size())) < 0)
                        return false;
                    add(a, id[z], q * w[u][z]);
                }
        }
    }
    return true;
}
} // namespace local_paths
