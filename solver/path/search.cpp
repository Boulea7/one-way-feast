// Single-threaded, open-path search on unit vectors. See solve.py for the wire format.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iterator>
#include <string>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

using namespace std;
using Vec = array<double, 3>;
using Order = vector<int>;
constexpr double eps = 1e-8; // km
constexpr double R = 6371.0088;

struct Edge {
    int v;
    double d;
};

struct Search {
    vector<Vec> points;
    vector<vector<Edge>> near;
    Order path, pos;
    vector<double> legs;
    mt19937 rng;
    bool fixed;
    int n = 0;

    double dist(int i, int j) const {
        if (i < 0 || j < 0) return 0;
        const Vec &a = points[i], &b = points[j];
        double x = a[0]-b[0], y = a[1]-b[1], z = a[2]-b[2];
        double d2 = x*x + y*y + z*z;
        if (d2 < 2) return 2*R * asin(0.5 * sqrt(d2));
        x = a[0]+b[0]; y = a[1]+b[1]; z = a[2]+b[2];
        return 2*R * acos(0.5 * sqrt(x*x + y*y + z*z));
    }

    // Held-Karp on a contiguous window with fixed exterior connections.
    // Taking the whole path gives free endpoints, unless a start was requested.
    void exact(int offset, int size) {
        const int N=1<<size;
        bool pin=fixed && offset==0;
        vector<double> dp(N*size,numeric_limits<double>::infinity());
        Order prev(N*size,-1);
        vector<double> pair(size*size);
        for (int i=0;i<size;i++) {
            if (!pin || i==0) dp[(1<<i)*size+i]=dist(at(offset-1),at(offset+i));
            for (int j=0;j<size;j++) pair[i*size+j]=dist(at(offset+i),at(offset+j));
        }
        for (int s=1;s<N;s++) {
            if (pin && !(s&1)) continue;
            for (int ends=s;ends;ends&=ends-1) {
                int i=__builtin_ctz(ends);
                for (int rem=(N-1)^s;rem;rem&=rem-1) {
                    int j=__builtin_ctz(rem), idx=(s | (1<<j))*size+j;
                    double v=dp[s*size+i]+pair[i*size+j];
                    if (v<dp[idx]) { dp[idx]=v; prev[idx]=i; }
                }
            }
        }
        int all=N-1;
        auto first=dp.begin()+all*size;
        for (int i=0;i<size;i++) first[i]+=dist(at(offset+i),at(offset+size));
        int i=int(min_element(first,dp.end())-first);
        if (size<n && first[i]+eps>=accumulate(legs.begin()+offset,legs.begin()+offset+size+1,0.)) return;
        Order result;
        while (all) {
            result.push_back(at(offset+i));
            int j=prev[all*size+i];
            all^=1<<i;
            i=j;
        }
        reverse_copy(result.begin(),result.end(),path.begin()+offset);
        refresh(offset,offset+size-1);
    }

    void windows() {
        for (int i=0;i+9<n;i+=5) exact(i,9);
        exact(n-9,9);
    }

    int at(int p) const { return p < 0 || p >= n ? -1 : path[p]; }
    double length() const { return accumulate(legs.begin(), legs.end(), 0.); }
    void refresh(int l, int r) {
        for (int i=l; i<=r; i++) pos[path[i]] = i;
        for (int i=l; i<=r+1; i++) legs[i] = dist(at(i-1), at(i));
    }
    void update() {
        pos.resize(n);
        legs.resize(n+1);
        refresh(0,n-1);
    }
    void flip(int l, int r) {
        reverse(path.begin()+l, path.begin()+r+1);
        reverse(legs.begin()+l+1, legs.begin()+r+1);
        legs[l]=dist(at(l-1),path[l]);
        legs[r+1]=dist(path[r], at(r+1));
        for (int i=l;i<=r;i++) pos[path[i]]=i;
    }

    // Densify the coarse solution. Each new point splits its cheapest nearby edge.
    void insert() {
        if (path.empty()) path.push_back(0);
        int old=int(path.size()), head=path[0];
        Order left(n,-1), right(n,-1);
        for (int i=1; i<old; i++) {
            left[path[i]]=path[i-1];
            right[path[i-1]]=path[i];
        }
        for (int i=old; i<n; i++) {
            int a=-1,b=-1;
            double best = numeric_limits<double>::infinity();
            auto check = [&](int u,int v) {
                if (u<0 && fixed) return;
                double val=dist(u,i)+dist(i,v)-dist(u,v);
                if (val<best) { best=val; a=u; b=v; }
            };
            int count=0;
            for (auto e : near[i]) {
                if (e.v>=i) continue;
                check(left[e.v],e.v);
                check(e.v,right[e.v]);
                if (++count==6) break;
            }
            if (!count) {
                check(-1,head);
                for (int j=0;j<i;j++) check(j,right[j]);
            }
            if (a<0) head=i; else right[a]=i;
            if (b>=0) left[b]=i;
            left[i]=a;
            right[i]=b;
        }
        path.clear();
        for (int i=head;i>=0;i=right[i]) path.push_back(i);
        update();
    }

    // The two exterior edges have zero length (a virtual, freely placed depot).
    bool endpoints() {
        double best=eps;
        int l=-1,r=-1;
        for (int j=1;j<n;j++) {
            if (!fixed && j>1) {
                double d = legs[j] - dist(path.front(),path[j]);
                if (d>best) { l=0; r=j-1; best=d; }
            }
            if (j<n-1) {
                double d = legs[j] - dist(path[j-1],path.back());
                if (d>best) { l=j; r=n-1; best=d; }
            }
        }
        if (l<0) return false;
        flip(l,r);
        return true;
    }

    bool two(int a) {
        int i=pos[a],l=-1,r=-1;
        double best=eps;
        for (auto [v,d]: near[a]) {
            int j=pos[v];
            if (abs(i-j)<2) continue;
            int x=min(i,j), y=max(i,j);
            double g = legs[x+1]+legs[y+1]-d;
            if (g>best && (g -= dist(at(x+1),at(y+1)))>best) {
                best=g; l=x+1; r=y;
            }
            if (x==0 && fixed) continue;
            g = legs[x]+legs[y]-d;
            if (g>best && (g -= dist(at(x-1),at(y-1)))>best) {
                best=g; l=x; r=y-1;
            }
        }
        if (l<0) return false;
        flip(l,r);
        return true;
    }

    // Relocate a run of one to three vertices intact, with either orientation.
    bool relocate(int a) {
        int i=pos[a], end=-1, target=-1;
        if (fixed && i==0) return false;
        double best=eps;
        bool rev=false;
        for (int j=i;j<min(n,i+3);j++) {
            double saving=legs[i]+legs[j+1]-dist(at(i-1),at(j+1));
            if (saving<=best) continue;
            for (auto [v,d]:near[a]) {
                int p=pos[v];
                if (p>=i && p<=j) continue;
                for (int direction=0;direction<=1;direction++) {
                    int t=p+1-direction;
                    if ((t>=i && t<=j+1) || (fixed && t==0)) continue;
                    double g=saving + legs[t]-d;
                    if (g>best && (g-=dist(path[j],at(t-direction)))>best) {
                        best=g; end=j; target=t; rev=direction;
                    }
                }
            }
        }
        if (end<0) return false;
        auto p=path.begin();
        if (rev) reverse(p+i,p+end+1);
        if (target<i) rotate(p+target,p+i,p+end+1);
        else rotate(p+i,p+end+1,p+target);
        refresh(min(i,target),max(end,target-1));
        return true;
    }

    // Break a|B...c|D...e|f. The four irreducible 3-opt reconnections
    // choose one neighbor of a and one of B. Both blocks stay contiguous.
    bool three(int a, int limit) {
        int i=pos[a]+1;
        if (i>=n-1) return false;
        int b=path[i],j0=-1,k0=-1,kind=-1;
        double best=eps;
        int count=0;
        for (auto [v,d]:near[a]) {
            if (++count>limit || d>legs[i]*2.5+eps) break;
            int p=pos[v];
            if (p<=i) continue;
            int count2=0;
            for (auto [w,h]:near[b]) {
                if (++count2>limit) break;
                int q=pos[w];
                if (q<=i || q==p) continue;
                double reconnect_cost=d+h;
                auto check=[&](int j,int k,int x,int y,int type) {
                    if (j<=i || k<=j || k>n) return;
                    double gain=legs[i]+legs[j]+legs[k]-reconnect_cost;
                    if (gain>best && (gain-=dist(at(x),at(y)))>best) {
                        best=gain; j0=j; k0=k; kind=type;
                    }
                };
                if (p<q) {
                    check(p+1,q+1,p+1,q+1,0); // reverse both blocks
                    check(p,q+1,p-1,q+1,1);   // swap blocks
                    check(p,q,p-1,q-1,2);     // swap and reverse first
                } else {
                    check(q,p+1,q-1,p+1,3);  // swap and reverse second
                }
            }
        }
        if (kind<0) return false;
        auto a0=path.begin()+i, a1=path.begin()+j0, a2=path.begin()+k0;
        if (kind==0 || kind==2) reverse(a0,a1);
        if (kind==0 || kind==3) reverse(a1,a2);
        if (kind!=0) rotate(a0,a1,a2);
        refresh(i,k0-1);
        return true;
    }

    Order cuts(int m) const {
        Order edges(n-1);
        iota(edges.begin(),edges.end(),1);
        partial_sort(edges.begin(), edges.begin()+m, edges.end(), [&](int x,int y){
            return legs[x]!=legs[y] ? legs[x]>legs[y] : x<y;
        });
        edges.resize(m);
        return edges;
    }

    // Dense cities can hide all intercity links from local candidate sets.
    bool long_edges(int m) {
        auto ranks=cuts(min(n-1,m));
        int x=-1, y=-1;
        double best=eps;
        for (int i:ranks) {
            if (legs[i]*2<=best) break;
            for (int j:ranks) {
                if (legs[i]+legs[j]<=best) break;
                if (abs(i-j)<=1) continue;
                double g=legs[i]+legs[j]-dist(at(i-1),at(j-1));
                if (g>best && (g-=dist(at(i),at(j)))>best) {
                    best=g; x=min(i,j); y=max(i,j);
                }
            }
        }
        if (x<0) return false;
        flip(x,y-1);
        return true;
    }

    // Exactly reassemble the segments delimited by a selection of long legs.
    // Each state records the set of chains and the orientation of its last chain.
    bool reconnect(int width) {
        int m=min(12,n), K=2*m, N=1<<m;
        auto bounds=cuts(min(width,n-1));
        if (width>m) shuffle(bounds.begin(),bounds.end(),rng);
        bounds.resize(m-1);
        sort(bounds.begin(),bounds.end());
        bounds.insert(bounds.begin(),0);
        bounds.push_back(n);
        Order head;
        for (int i=0;i<m;i++) {
            head.push_back(path[bounds[i]]);
            head.push_back(path[bounds[i+1]-1]);
        }
        vector<double> dp(K*N,numeric_limits<double>::infinity()), cost(K*K);
        Order prev(K*N,-1);
        for (int a=0;a<K;a++) {
            if (!fixed || a==0) dp[(1<<(a/2))*K+a]=0;
            for (int b=0;b<K;b++) cost[a*K+b]=dist(head[a^1],head[b]);
        }
        for (int s=1;s<N;s++) {
            if (fixed && !(s&1)) continue;
            for (int end=s;end;end&=end-1) {
                int i=__builtin_ctz(end)*2;
                for (int rem=(N-1)^s;rem;rem&=rem-1) {
                    int j=__builtin_ctz(rem)*2, dst=(s|(1<<(j/2)))*K;
                    for (int a=i;a<i+2;a++) for (int b=j;b<j+2;b++) {
                        double val=dp[s*K+a]+cost[a*K+b];
                        if (val<dp[dst+b]) { dp[dst+b]=val; prev[dst+b]=a; }
                    }
                }
            }
        }
        int mask=N-1;
        auto begin=dp.begin()+mask*K;
        int u=int(min_element(begin,dp.end())-begin);
        double old=0;
        for (int cut:bounds) old+=legs[cut];
        if (old<=begin[u]+eps) return false;
        Order ids, result;
        while (mask) {
            ids.push_back(u);
            int v=prev[mask*K+u];
            mask^=1<<(u/2);
            u=v;
        }
        reverse(ids.begin(),ids.end());
        for (int a:ids) {
            auto p=path.begin()+bounds[a/2], q=path.begin()+bounds[a/2+1];
            if (a&1) reverse(p,q);
            result.insert(result.end(),p,q);
        }
        path.swap(result);
        update();
        return true;
    }

    void polish(int passes, int width) {
        Order ids(n);
        iota(ids.begin(),ids.end(),0);
        vector<char> active(n,1);
        for (int pass=0;pass<passes;pass++) {
            double before=length();
            shuffle(ids.begin(),ids.end(),rng);
            for (int a:ids) {
                if (!active[a]) continue;
                int p=pos[a];
                if (two(a) || relocate(a) || three(a,width)) {
                    for (int j : {p,pos[a]})
                        for (int k=max(0,j-3);k<=min(n-1,j+3);k++) active[path[k]]=1;
                    for (auto e:near[a]) active[e.v]=1;
                } else active[a]=0;
            }
            if (endpoints()) {
                for (int a:{path.front(),path.back()})
                    for (auto e:near[a]) active[e.v]=1;
            }
            if (length()>before+1e-5) throw logic_error("A local move increased length");
            if (before-length()<=eps) break;
        }
    }

    // Perturb disjoint windows with double-bridge kicks. When a prefix visits
    // the same set and ends at the same ID, either subpath can be retained.
    void recombine(const Order &incumbent) {
        Order oldpos(n), result;
        for (int i=0;i<n;i++) oldpos[incumbent[i]]=i;
        double diff=0;
        int start=0,far=0;
        for (int i=0;i<n;i++) {
            far=max(far,oldpos[path[i]]);
            if (i) diff+=legs[i]-dist(incumbent[i-1],incumbent[i]);
            if (i==n-1 || (far==i && path[i]==incumbent[i])) {
                const auto &src=diff<0 ? path : incumbent;
                result.insert(result.end(),src.begin()+start,src.begin()+i+1);
                start=i+1;
                diff=0;
            }
        }
        path.swap(result);
        update();
    }

    // A profitable 2-opt must add at least one edge shorter than the longer
    // deleted edge. Search both endpoint balls to cover every such reversal.
    Order index;
    void partition_index(int lo,int hi,int axis) {
        if (lo>=hi) return;
        int mid=(lo+hi)/2;
        nth_element(index.begin()+lo,index.begin()+mid,index.begin()+hi,
                    [&](int i,int j){ return points[i][axis]<points[j][axis]; });
        partition_index(lo,mid,(axis+1)%3);
        partition_index(mid+1,hi,(axis+1)%3);
    }
    void ball(int lo,int hi,int axis,const Vec& center,double radius,Order& hits) const {
        if (lo>=hi) return;
        int mid=(lo+hi)/2, id=index[mid];
        const Vec& v=points[id];
        double t=center[axis]-v[axis];
        if (abs(t)<=radius) {
            double x=center[0]-v[0], y=center[1]-v[1], z=center[2]-v[2];
            if (x*x+y*y+z*z<=radius*radius) hits.push_back(id);
        }
        if (t<=radius) ball(lo,mid,(axis+1)%3,center,radius,hits);
        if (t>=-radius) ball(mid+1,hi,(axis+1)%3,center,radius,hits);
    }

    void exhaustive_two() {
        index.resize(n);
        iota(index.begin(),index.end(),0);
        partition_index(0,n,0);
        Order hits;
        while (true) {
            bool changed=endpoints();
            for (int i=1;i<n;i++) {
                double radius=2*sin(legs[i]/(2*R))+1e-13, best=eps;
                int partner=-1;
                for (int offset:{0,1}) {
                    hits.clear();
                    ball(0,n,0,points[path[i-offset]],radius,hits);
                    for (int v:hits) {
                        int j=pos[v]+offset;
                        if (j<=0 || j>=n || abs(i-j)<2 || legs[j]>legs[i]) continue;
                        double gain=legs[i]+legs[j]-dist(path[i-1],path[j-1]);
                        if (gain>best && (gain-=dist(path[i],path[j]))>best) {
                            best=gain; partner=j;
                        }
                    }
                }
                if (partner>=0) {
                    flip(min(i,partner),max(i,partner)-1);
                    changed=true;
                }
            }
            if (!changed) return;
        }
    }

    // Sequential variable-depth exchanges. The only temporary edge is a--b.
    // After adding b--c and removing c--d, recurse with a--d as the new bridge.
    bool chain(int a,int dir,double gain,int depth,array<int,16>& used) {
        int i=pos[a], t=i+dir, b=at(t);
        if (b<0) return false;
        used[depth*2]=b;
        int budget=depth==0 ? 4 : depth<3 ? 2 : 1;
        for (auto [c,cost]:near[b]) {
            if (cost+eps>=gain || budget<=0) break;
            int j=pos[c], k=j-dir, d=at(k);
            if (d<0 || c==a || d==a || d==b || abs(i-j)>400) continue;
            bool repeated=false;
            for (int r=0;r<=2*depth;r++) {
                if (used[r]==c || used[r]==d) { repeated=true; break; }
            }
            if (repeated) continue;
            double remaining=gain-cost+legs[max(j,k)];
            if (remaining<=eps) continue;
            bool same=(j-i)*dir>0;
            int l=same ? min(t,k) : min(i,j);
            int r=same ? max(t,k) : max(i,j);
            if (remaining>dist(a,d)+eps) {
                flip(l,r);
                return true;
            }
            if (depth>=6) continue;
            --budget;
            used[depth*2+1]=c;
            flip(l,r);
            if (chain(a,same ? dir : -dir,remaining,depth+1,used)) return true;
            flip(l,r);
        }
        return false;
    }

    void variable_depth(int passes) {
        Order ids(n);
        iota(ids.begin(),ids.end(),0);
        array<int,16> used{};
        for (int p=0;p<passes;p++) {
            shuffle(ids.begin(),ids.end(),rng);
            double before=length();
            for (int a:ids) {
                for (int dir:{1,-1}) {
                    int i=pos[a];
                    if (chain(a,dir,legs[i+(dir>0)],0,used)) break;
                }
            }
            if (length()>before+1e-5) throw logic_error("A chain increased length");
            if (before-length()<=eps) break;
        }
    }

    // Exchange runs whose vertex sets agree in both parents, in either direction.
    // A one-vertex buffer makes savings additive for weighted interval scheduling.
    void crossover(const Order& donor) {
        Order where(n), prev(n+2), first(n+2,-1), step(n+2);
        vector<double> cost(n), gain(n+2);
        for (int i=0;i<n;i++) {
            where[donor[i]]=i;
            if (i) cost[i]=cost[i-1]+dist(donor[i-1],donor[i]);
        }
        for (int i=0;i<=n;i++) {
            if (gain[i]>=gain[i+1]) {
                gain[i+1]=gain[i];
                prev[i+1]=i;
                first[i+1]=-1;
            }
            if (i==n || (i==0 && fixed)) continue;
            int lo=where[path[i]], hi=lo;
            bool different=false;
            double old=legs[i];
            for (int j=i+1;j<min(i+160,n);j++) {
                int k=where[path[j]];
                old+=legs[j];
                lo=min(lo,k);
                hi=max(hi,k);
                if (hi-lo>=160) break;
                if (abs(k-where[path[j-1]])!=1) different=true;
                if (hi-lo!=j-i || !different) continue;
                for (int dir:{1,-1}) {
                    int p=dir==1 ? lo : hi, q=dir==1 ? hi : lo;
                    double add=cost[hi]-cost[lo]+dist(at(i-1),donor[p])+dist(donor[q],at(j+1));
                    double saving=old+legs[j+1]-add;
                    if (saving>eps && gain[i]+saving>gain[j+2]) {
                        gain[j+2]=gain[i]+saving;
                        prev[j+2]=i;
                        first[j+2]=p;
                        step[j+2]=dir;
                    }
                }
            }
        }
        double before=length();
        for (int k=n+1;k>0;k=prev[k]) {
            if (first[k]<0) continue;
            for (int i=prev[k];i<=k-2;i++) path[i]=donor[first[k]+step[k]*(i-prev[k])];
        }
        update();
        if (abs(length()+gain[n+1]-before)>1e-4) throw logic_error("Invalid crossover");
    }

    void merge(const Order& incumbent) {
        Order trial=path;
        crossover(incumbent);
        double trial_length=length();
        Order child=path;
        path=incumbent;
        update();
        crossover(trial);
        if (trial_length<length()) {
            path.swap(child);
            update();
        }
        polish(8,18);
        variable_depth(2);
        windows();
        polish(6,24);
        exhaustive_two();
    }

    void improve(int rounds) {
        polish(24,12);
        variable_depth(2);
        for (int i=0;i<rounds;i++) {
            auto keep=path;
            int span=24 + rng()%120;
            for (int p=1+rng()%span; p+8<n; p+=span) {
                int count=min(n-p,span);
                int l=p+1+rng()%(count/4);
                int r=p+count-1-rng()%(count/4);
                int x=l+1+rng()%(r-l-2);
                int y=x+1+rng()%(r-x-1);
                auto a=path.begin();
                rotate(a+l,a+x,a+r);
                rotate(a+l,a+l+(y-x),a+l+(r-x));
            }
            update();
            polish(10,10);
            recombine(keep);
            if ((i+1)%8==0) variable_depth(1);
            reconnect(12+(i%4)*7);
            if (i%3==0) long_edges(500);
        }
        for (int i=0;i<5;i++) {
            polish(12,18);
            if (!long_edges(800) && !reconnect(12)) break;
        }
        variable_depth(3);
        polish(8,24);
    }
};

// Each segment has two distinct ports, even for a single-vertex segment.
// A tour alternates between frozen segments (inner) and mutable links (mate).
struct Refiner : Search {
    static constexpr int DEPTH=10;
    int m;
    vector<double> price;
    Order id, inner, mate, position, ranges;
    vector<double> cost;
    vector<vector<Edge>> candidates;
    vector<char> marked;
    using Trail = array<int, 2*DEPTH>;
    Trail trail{};

    // Position parity tells which end of a link comes first.
    void tour() {
        int p=0;
        for (int i=0;i<2*m;i+=2) {
            position[p]=i;
            p=mate[p];
            position[p]=i+1;
            p=inner[p];
            if (!p && i+2!=2*m) throw logic_error("subtour");
        }
        if (p!=0) throw logic_error("broken cycle");
    }

    // Sort the k deleted links by position along the tour. This identifies
    // the k chains between them. Follow the proposed new links and chains.
    bool connected(int k) {
        int rank[DEPTH], next[2*DEPTH];
        for (int i=0;i<k;i++) {
            int u=2*i + (position[trail[2*i]] & 1);
            int j=i;
            while (j && position[trail[rank[j-1]]]>position[trail[u]]) {
                rank[j]=rank[j-1];
                --j;
            }
            rank[j]=u;
        }
        for (int i=0;i<k;i++) {
            int u=rank[i]^1, v=rank[(i+1)%k];
            next[u]=v;
            next[v]=u;
        }
        int p=0;
        for (int i=0;i<k;i++) {
            p=next[p];
            p=(p&1) ? (p+1)%(2*k) : (p ? p-1 : 2*k-1);
            if (!p) return i==k-1;
        }
        return false;
    }

    // Remove x--y. Extend the alternating trail by adding y--z and
    // removing z--w. Partial trails can split the tour. Only take a
    // closure after checking both its actual gain and connectivity.
    int explore(int depth, double gain) {
        int x=trail[0], y=trail[2*depth-1];
        int budget=depth==1 ? 8 : depth==2 ? 5 : depth==3 ? 4 : depth<6 ? 2 : 1;
        for (auto [z,d]:candidates[y]) {
            if (!budget || d+price[z]+eps>=gain+price[x]) break;
            if (marked[z]) continue;
            int w=mate[z];
            if (id[y]==id[z] || inner[y]==z || id[mate[y]]==id[z] || id[w]==id[y]) continue;
            double extra=gain-d+cost[z];
            trail[2*depth]=z;
            trail[2*depth+1]=w;
            if (id[x]!=id[w] && inner[x]!=w && id[mate[x]]!=id[w] && id[z]!=id[x] &&
                extra>eps && extra>dist(id[w],id[x])+eps && connected(depth+1)) return depth+1;
            if (depth+1==DEPTH) continue;
            --budget;
            marked[z]=marked[w]=1;
            int count=explore(depth+1,extra);
            marked[z]=marked[w]=0;
            if (count) return count;
        }
        return 0;
    }

    void link(int a,int b) {
        mate[a]=b;
        mate[b]=a;
        cost[a]=cost[b]=dist(id[a],id[b]);
    }

    bool change(int x) {
        int y=mate[x];
        marked[x]=marked[y]=1;
        trail[0]=x;
        trail[1]=y;
        int count=explore(1,cost[x]);
        marked[x]=marked[y]=0;
        if (!count) return false;
        for (int i=1;i<2*count;i+=2) link(trail[i],trail[(i+1)%(2*count)]);
        tour();
        return true;
    }

    void prepare(int count, double weight) {
        ranges=cuts(min(n-1,count));
        sort(ranges.begin(),ranges.end());
        if (!fixed) ranges.insert(ranges.begin(),0);
        ranges.push_back(n);
        m=int(ranges.size());
        id.resize(2*m); inner.resize(2*m); position.resize(2*m);
        mate.resize(2*m); cost.resize(2*m); marked.assign(2*m,0);
        for (int i=0;i<m;i++) {
            int j=ranges[i], a=2*i, b=a+1, c=(b+1)%(2*m);
            id[a]=at(j-1); id[b]=at(j);
            inner[b]=c; inner[c]=b;
            mate[b]=a; mate[a]=b;
            cost[a]=cost[b]=legs[j];
        }
        tour();

        index.clear();
        vector<Order> by_vertex(n);
        for (int i=0;i<2*m;i++) if (id[i]>=0) {
            if (by_vertex[id[i]].empty()) index.push_back(id[i]);
            by_vertex[id[i]].push_back(i);
        }
        partition_index(0,int(index.size()),0);
        // Bias the order toward endpoints of expensive links. Prices are
        // fixed within this sweep and only affect which moves are tried.
        price.resize(2*m);
        for (int u=0;u<2*m;u++) price[u]=id[u]<0 ? 0 : -weight*cost[u];
        candidates.assign(2*m,{});
        for (int u=0;u<2*m;u++) {
            auto &cand=candidates[u];
            if (id[u]<0) continue;
            vector<Edge> hits;
            closest(0,int(index.size()),0,id[u],hits);
            sort(hits.begin(),hits.end(),[](Edge a,Edge b){return a.d < b.d;});
            if (count<256) {
                if (!fixed) cand.push_back({0,0.});
                cand.push_back({2*m-1,0.});
            }
            for (auto [v,d]:hits)
                for (int p:by_vertex[v]) cand.push_back({p,d});
            sort(cand.begin(),cand.end(),[&](Edge a,Edge b){
                return a.d+price[a.v] < b.d+price[b.v];
            });
        }
    }

    // Query just the exposed vertices. The arc bound also bounds the chord.
    void closest(int lo,int hi,int axis,int v,vector<Edge> &cand) {
        if (lo>=hi) return;
        int mid=(lo+hi)/2, p=index[mid];
        double diff=points[v][axis]-points[p][axis];
        auto cmp=[](Edge a,Edge b){return a.d<b.d;};
        if (v!=p) {
            double d=dist(v,p);
            if (cand.size()<14 || d<cand.front().d) {
                if (cand.size()==14) {
                    pop_heap(cand.begin(),cand.end(),cmp);
                    cand.pop_back();
                }
                cand.push_back({p,d});
                push_heap(cand.begin(),cand.end(),cmp);
            }
        }
        int a=diff>0 ? mid+1 : lo, b=diff>0 ? hi : mid;
        int c=diff>0 ? lo : mid+1, d=diff>0 ? mid : hi;
        closest(a,b,(axis+1)%3,v,cand);
        if (cand.size()<14 || fabs(diff)*R <= cand.front().d)
            closest(c,d,(axis+1)%3,v,cand);
    }

    struct Pair {
        int a=-1,b=-1;
        double value=-1e100;
    };
    // A pair of links can split the tour into two cycles. A second
    // interleaved pair then joins them, in either orientation. For each
    // current pair (i,j), query previous pairs (a,b) with a < i < b < j.
    // Each segment-tree node keeps the best splitting pair and the best
    // unrestricted pair. At least one of the two must split the tour.
    bool bridge() {
        vector<Order> at_rank(m);
        for (int i=0;i<2*m;i++) at_rank[position[i]/2].push_back(i);
        vector<array<Pair,2>> tree(2*m);
        double best=eps;
        Pair here,other;
        for (int i=0;i<m;i++) {
            vector<Pair> pending;
            for (int x:at_rank[i]) for (auto [z,d]:candidates[x]) {
                int j=position[z]/2;
                if (i+1>=j || (i==0 && j==m-1)) continue;
                int y=mate[x], w=mate[z];
                double delta=cost[x]+cost[z]-d-dist(id[y],id[w]);
                Pair trial{x,z,delta};
                bool splits=(position[x]^position[z])&1;
                auto check=[&](int node) {
                    auto prev=tree[node][splits];
                    if (prev.value+delta>best) {
                        best=prev.value+delta;
                        here=trial; other=prev;
                    }
                };
                for (int a=m+i+1,b=m+j;a<b;a/=2,b/=2) {
                    if (a&1) check(a++);
                    if (b&1) check(--b);
                }
                pending.push_back(trial);
            }
            for (auto e:pending) {
                bool splits=(position[e.a]^position[e.b])&1;
                for (int t=splits ? 0 : 1;t<2;t++) {
                    for (int k=m+position[e.b]/2;k && tree[k][t].value<e.value;k/=2)
                        tree[k][t]=e;
                }
            }
        }
        if (best<=eps) return false;
        for (Pair e:{here,other}) {
            int x=e.a,z=e.b,y=mate[x],w=mate[z];
            link(x,z);
            link(y,w);
        }
        tour();
        return true;
    }

    void sweep(int count, double weight) {
        double before=length();
        prepare(count,weight);
        Order order(2*m);
        iota(order.begin(),order.end(),0);
        for (int b=0;b<16;b++) if (!bridge()) break;
        for (int pass=0;pass<2;pass++) {
            bool moved=false;
            shuffle(order.begin(),order.end(),rng);
            for (int x:order) if (change(x)) moved=true;
            if (!moved) break;
        }
        restore(before);
    }

    void restore(double before) {
        // In cyclic order the final segment spans the depot and any fixed prefix.
        ranges.push_back(ranges.front());
        Order result;
        result.reserve(n);
        int p=2*m-1;
        for (int i=0;i<m;i++) {
            int q=inner[p];
            int low=(p&1) ? p : q;
            int start=low==2*m-1 ? 0 : ranges[low/2], end=ranges[low/2+1];
            auto a=path.begin()+start,b=path.begin()+end;
            if (p&1) result.insert(result.end(),a,b);
            else result.insert(result.end(),make_reverse_iterator(b),make_reverse_iterator(a));
            p=mate[q];
        }
        if (int(result.size())!=n || (fixed && result.front()!=0)) throw logic_error("broken permutation");
        path.swap(result);
        update();
        if (length()>before+1e-5) throw logic_error("length increased");
    }

    void refine(int rounds) {
        for (int r=0;r<rounds;r++) {
            double before=length();
            double weight=r%3==0 ? 0.42 : r%3==1 ? 0.2 : 0.67;
            for (int k=48+6*(r%8);k<n-1;k*=2) sweep(k,weight);
            if (!r) sweep(n-1,weight);
            polish(8,20);
            exhaustive_two();
            if (length()>before+1e-5) throw logic_error("Refinement increased length");
            cerr<<"refine "<<r+1<<" saved "<<before-length()<<" km\n";
        }
    }
};

#include "patch.hpp"
#ifdef FEAST_RELAY
#include "relay.hpp"
#include "braid.hpp"
#endif

template<class T> void read_array(ifstream &in, T *out, size_t size) {
    in.read(reinterpret_cast<char *>(out), sizeof(T)*size);
    if (!in) throw runtime_error("Short read");
}

int main(int argc, char **argv) {
    bool patch=argc==11 && string(argv[2])=="patch";
    if (!patch && (argc<2 || argc>4)) return 2;
    int refine=!patch && argc>2 ? stoi(argv[2]) : 0;
    bool resume=patch || argc==4;
    bool valid_mode=argc==4 && string(argv[3])=="resume";
#ifdef FEAST_RELAY
    bool braid=argc==4 && string(argv[3])=="braid";
    bool wide=argc==4 && string(argv[3])=="wide";
    valid_mode=valid_mode||braid||wide;
#endif
    if (refine<0 || refine>1000 || (argc==4 && (!refine || !valid_mode))) return 2;
    ifstream input(argv[1],ios::binary);
    int32_t h[4];
    read_array(input,h,4);
    const int total=h[0], rounds=h[1];
    if (total<1 || total>2000000 || rounds<0) return 2;
#ifdef FEAST_RELAY
    Braid s;
#else
    Patcher s;
#endif
    s.fixed=h[3]!=0;
    s.rng.seed(h[2]);
    s.points.resize(total);
    read_array(input,s.points.data(),total);
    if (total<=17) {
        s.n=total;
        s.path.resize(total);
        iota(s.path.begin(),s.path.end(),0);
        s.update();
        s.exact(0,total);
    } else {
        while (s.n<total) {
            int32_t stage[2];
            read_array(input,stage,2);
            int m=stage[0], k=stage[1];
            if (m<=s.n || m>total || k<1 || k>=m || k>256) return 2;
            s.n=m;
            s.near.assign(m,{});
            vector<int32_t> tmp(k);
            for (int i=0;i<m;i++) {
                read_array(input,tmp.data(),k);
                s.near[i].reserve(k);
                for (int j:tmp) {
                    if (j<0 || j>=m || i==j) return 2;
                    s.near[i].push_back({j,s.dist(i,j)});
                }
            }
            if (resume) {
                if (m!=total) return 2;
                s.path.resize(total);
                iota(s.path.begin(),s.path.end(),0);
                s.update();
                break;
            }
            s.insert();
            s.improve(m==total ? rounds : min(rounds,2));
            if (m==total) {
                s.windows();
                s.polish(5,18);
                s.exhaustive_two();
            }
            cerr << "positions " << m << " distance " << s.length() << " km\n";
        }
    }
    if (total>17 && input.peek()!=ifstream::traits_type::eof()) {
        Order incumbent(total), seen(total);
        read_array(input,incumbent.data(),total);
        for (int j:incumbent) if (j<0 || j>=total || seen[j]++) return 2;
        if (s.fixed && incumbent.front()!=0) return 2;
        s.merge(incumbent);
    }
    if (total>17 && refine) {
#ifdef FEAST_RELAY
        if (braid) s.braid(refine);
        else if (wide) s.wide(refine);
        else
#endif
        s.refine(refine);
    }
    if (total>17 && patch) {
        PatchSettings cfg{stoi(argv[3]),stoi(argv[4]),stoi(argv[5]),stoi(argv[6]),
                          stod(argv[7]),stoi(argv[8]),stoi(argv[9]),stoi(argv[10])!=0};
        if (cfg.width<3 || cfg.width>31 || cfg.budget<1 || cfg.first<3 ||
            cfg.stop<cfg.first || !(cfg.weight>=0 && cfg.weight<=1) ||
            cfg.cover<1 || cfg.cover>8 || cfg.spread<0 || cfg.spread>8) return 2;
        s.strengthen(cfg);
    }
    for (int j:s.path) cout << j << '\n';
}
