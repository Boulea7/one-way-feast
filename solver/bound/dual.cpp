#include "tree.h"

int main() {
    int n, iters;
    if (!(cin >> n >> iters) || n < 2 || n > 1000000 || iters < 0 || iters > 100000)
        return 2;
    vector<P> points(n);
    for (auto &p : points)
        for (auto &v : p)
            if (!(cin >> v) || v < -R || v > R)
                return 2;
    Tree t(std::move(points));
    vector<I> pi(n), proof(n);
    I mst = t.bound(pi), best = mst;
    t.clusters(iters != 0);
    vector<I> rewards(t.cuts.size());
    if (!iters) {
        for (auto &v : pi)
            if (!(cin >> v) || v < -D || v > D)
                return 2;
        for (size_t i = 1; i < t.cuts.size(); ++i) {
            I v;
            if (!(cin >> v) || v < 0 || v > D)
                return 2;
            t.cuts[i].reward = rewards[i] = v;
        }
        I extra;
        if (cin >> extra)
            return 2;
        best = t.bound(pi);
        proof = pi;
    } else
        best = t.optimize(iters, mst, proof);
    cout << mst << ' ' << best << ' ' << t.cuts.size() - 1 << '\n';
    for (I v : proof)
        cout << v << '\n';
    for (size_t j = 1; j < t.cuts.size(); ++j)
        cout << rewards[j] << '\n';
}
