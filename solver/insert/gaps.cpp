// Exact integer minimization of the lower endpoint of added length.
// Keeps the two cheapest distinct histories; ties count twice.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <queue>
#include <set>
#include <string>
#include <vector>
using namespace std;

using Cost = __int128;
using Edge = int64_t;
constexpr int MAX_K = 12;
constexpr Cost INF = Cost(1) << 100;
using Row = array<Edge, MAX_K>;

struct State {
    Cost first = INF, second = INF;
    array<uint32_t, MAX_K> moves{};

    // All source histories receive the same increment. The different
    // sources of each relaxation describe disjoint sets of histories.
    void add(const State &source, Cost increment, int slot = -1, uint32_t move = 0) {
        if (source.first == INF)
            return;
        Cost value = source.first + increment;
        if (value < first) {
            second = min(first, source.second + increment);
            first = value;
            moves = source.moves;
            if (slot >= 0)
                moves[slot] = move;
        } else if (value < second) {
            second = value;
        }
    }
};

string number(Cost value) {
    if (value == INF)
        return "none";
    if (value < 0)
        return "-" + number(-value);
    if (value < 10)
        return string(1, char('0' + int(value)));
    return number(value / 10) + char('0' + int(value % 10));
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k) || n < 0 || n > 10000000 || k < 1 || k > MAX_K)
        return 2;
    auto read = []() -> Edge {
        Edge x;
        if (!(cin >> x) || x < 0 || x > 2100000000000000000LL)
            exit(2);
        return x;
    };
    vector<Row> inner(k), link(n + 2, Row{});
    vector<Edge> removed(n + 1);
    for (auto &row : inner)
        for (int j = 0; j < k; ++j)
            row[j] = read();
    // Gap i precedes old vertex i. Missing endpoints have zero cost.
    for (int i = 0; i < n; ++i) {
        removed[i] = read();
        for (int j = 0; j < k; ++j)
            link[i + 1][j] = read();
    }
    using Choice = pair<Edge, int>;
    set<int> gaps;
    for (int u = 0; u < k; ++u)
        for (int v = 0; v < k; ++v) {
            priority_queue<Choice> top;
            for (int i = 0; i <= n; ++i) {
                Choice item{link[i][u] + link[i + 1][v] - removed[i], i};
                if (int(top.size()) < k + 1)
                    top.push(item);
                else if (item < top.top()) {
                    top.pop();
                    top.push(item);
                }
            }
            while (!top.empty()) {
                gaps.insert(top.top().second);
                top.pop();
            }
        }

    int count = 1 << k;
    vector<State> closed(count), open(count * k);
    closed[0].first = 0;
    for (int gap : gaps) {
        auto next = closed; // skip this gap
        for (int mask = 1; mask < count; ++mask) {
            int slot = __builtin_popcount(unsigned(mask)) - 1;
            for (int bits = mask; bits; bits &= bits - 1) {
                int u = __builtin_ctz(unsigned(bits));
                int rest = mask ^ (1 << u);
                State &s = open[mask * k + u];
                s.first = s.second = INF;
                uint32_t move = uint32_t(gap) * 16 + u;
                s.add(closed[rest], link[gap][u] - removed[gap], slot, move);
                for (int other = rest; other; other &= other - 1) {
                    int v = __builtin_ctz(unsigned(other));
                    s.add(open[rest * k + v], inner[v][u], slot, move);
                }
                next[mask].add(s, link[gap + 1][u]);
            }
        }
        closed.swap(next);
    }
    const auto &best = closed.back();
    cout << number(best.first) << ' ' << number(best.second) << ' ' << gaps.size() << '\n';
    for (int j = 0; j < k; ++j)
        cout << best.moves[j] / 16 << ' ' << best.moves[j] % 16 << '\n';
}
