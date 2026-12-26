// Re-pair a small geographic selection of links, leaving the rest of the
// tour intact. One bit per exposed port, up to 31 cuts per neighborhood.
struct Matching {
    using Mask=uint64_t;
    static constexpr int cap=62;
    static constexpr double INF=1e12;
    int m, ids[cap], chain[cap], trial[cap], best[cap], rank[cap][cap], twin[cap];
    double d[cap][cap], bound;
    int left;
    bool tighten;

    static Mask bit(int i) { return Mask(1)<<i; }

    void visit(Mask mask,double spent) {
        if (left==0) return;
        --left;
        int size=__builtin_popcountll(mask);
        if (size==2) {
            int x=__builtin_ctzll(mask), y=chain[x];
            double value=spent+d[x][y];
            if (value+eps<bound) {
                bound=value;
                trial[x]=y; trial[y]=x;
                copy(trial,trial+m,best);
            }
            return;
        }

        // Each free port needs a partner. Half the sum of cheapest
        // admissible costs is a lower bound, since each pair pays once.
        double lower=spent, low[cap], correction[cap]{}, regret=-1;
        int nearest[cap], pivot=-1;
        for (Mask it=mask;it;it&=it-1) {
            int i=__builtin_ctzll(it);
            Mask allowed=mask&~bit(chain[i]); // Do not close a subtour.
            int p=0;
            while (!(allowed&bit(rank[i][p]))) ++p;
            int j=nearest[i]=rank[i][p];
            if (d[i][j]>=INF/2) return;
            low[i]=d[i][j];
            lower+=0.5*low[i];
            int u=twin[i];
            if (!tighten && u<i && (mask&bit(u))) continue;
            while (++p<m-1) {
                int z=rank[i][p];
                if ((allowed&bit(z)) && ids[z]!=ids[j]) break;
            }
            double gap=d[i][rank[i][p]]-low[i];
            // A singleton cannot send both its ports to the same vertex.
            // If their minima coincide, one must pay a second-choice premium.
            if (tighten && size>4 && u!=i && (mask&bit(u))) {
                if (u<i) {
                    double add=ids[nearest[u]]==ids[j] ? min(correction[u],gap) : 0.;
                    correction[u]=correction[i]=add;
                    lower+=0.5*add;
                    continue;
                }
                correction[i]=gap;
            }
            if (gap>regret) { regret=gap; pivot=i; }
        }
        if (lower+eps>=bound) return;
        int i=pivot, a=chain[i];
        for (int p=0;p<m;p++) {
            int j=rank[i][p], b=chain[j];
            if (!(mask&bit(j)) || i==j || a==j) continue;
            if (twin[j]<j && (mask&bit(twin[j]))) continue;
            double removed=0.5*(low[i]+low[j]+correction[i]+correction[j]);
            if (lower+d[i][j]-removed+eps>=bound) continue;
            // Join a...i and j...b. The remaining open ends are now a and b.
            chain[a]=b; chain[b]=a;
            trial[i]=j; trial[j]=i;
            visit(mask^bit(i)^bit(j),spent+d[i][j]);
            chain[a]=i; chain[b]=j;
            if (!left) break;
        }
    }

    bool run(Refiner &s,Order &ports,int budget,bool strong) {
        m=int(ports.size());
        if (m<6 || m>cap || m%2) throw logic_error("Invalid patch size");
        tighten=strong;
        sort(ports.begin(),ports.end(),[&](int a,int b) {
            return s.position[a]<s.position[b];
        });
        // The old links are (0,1),(2,3),... and the chains between are
        // (1,2),(3,4),...,(m-1,0). Two ports may represent one vertex.
        for (int i=0;i<m;i++) {
            ids[i]=s.id[ports[i]];
            chain[i]=(i&1) ? (i+1)%m : (i+m-1)%m;
        }
        for (int i=0;i<m;i++) {
            twin[i]=ids[i]==ids[chain[i]] ? chain[i] : i;
            for (int j=0;j<m;j++)
                d[i][j]=(ids[i]==ids[j] || chain[i]==j) ? INF : s.dist(ids[i],ids[j]);
        }
        // Price each end using its two cheapest distinct alternatives.
        // Subtracting fixed end prices shifts every pairing by the same sum.
        double pi[cap]{};
        for (int step=0;step<5;step++) {
            for (int i=0;i<m;i++) {
                double f=INF,g=INF;
                int first=-1;
                for (int j=0;j<m;j++) {
                    double v=d[i][j]-pi[j];
                    if (v<f) {
                        if (first<0 || ids[j]!=ids[first]) g=f;
                        f=v; first=j;
                    } else if (first>=0 && ids[j]!=ids[first]) g=min(g,v);
                }
                pi[i]=0.5*pi[i]+0.25*(f+g);
            }
        }
        bound=0;
        for (int i=0;i<m;i++) {
            for (int j=0;j<m;j++) {
                d[i][j]-=pi[i]+pi[j];
                rank[i][j]=j;
            }
            sort(rank[i],rank[i]+m,[&](int a,int b){return d[i][a]<d[i][b];});
            if (!(i&1)) bound+=d[i][i+1];
        }
        double before=bound;
        left=budget;
        visit(bit(m)-1,0.);
        if (bound+eps>=before) return false;
        for (int i=0;i<m;i++) if (i<best[i]) s.link(ports[i],ports[best[i]]);
        s.tour();
        return true;
    }
};

struct PatchSettings {
    int width,budget,first,stop;
    double weight;
    int cover,spread;
    bool tighten;
};

struct Patcher : Refiner {
    void local(int count,const PatchSettings &cfg) {
        double before=length();
        prepare(count,cfg.weight);
        Order order(2*m);
        iota(order.begin(),order.end(),0);
        shuffle(order.begin(),order.end(),rng);
        int attempts=0, wins=0, completed=0;
        vector<char> seen(2*m), used(2*m);
        Matching patch;
        for (int x:order) {
            if (id[x]<0 || seen[x]) continue;
            Order selected;
            auto add=[&](int p) {
                if (used[p]) return;
                selected.push_back(p);
                selected.push_back(mate[p]);
                used[p]=used[mate[p]]=1;
                if (int(selected.size())<=cfg.width*cfg.cover/4) seen[p]=1;
            };
            add(x);
            // Optionally draw candidates near both ends of the seed link.
            if (cfg.spread) {
                const auto &a=candidates[x], &b=candidates[mate[x]];
                size_t i=0,j=0;
                while (int(selected.size())<2*cfg.width && (i<a.size() || j<b.size())) {
                    bool take_a=i<a.size() && (j>=b.size() || i<cfg.spread*(j+1));
                    add(take_a ? a[i++].v : b[j++].v);
                }
            }
            for (int p=0;p<int(selected.size()) && int(selected.size())<2*cfg.width;p++) {
                for (auto e:candidates[selected[p]]) {
                    add(e.v);
                    if (int(selected.size())>=2*cfg.width) break;
                }
            }
            if (selected.size()>=6) {
                ++attempts;
                wins+=patch.run(*this,selected,cfg.budget,cfg.tighten);
                completed+=patch.left>0;
            }
            for (int p:selected) used[p]=0;
        }
        restore(before);
        cerr<<"links "<<count<<" saved "<<before-length()<<" km, "<<wins<<" improvements, "
            <<completed<<"/"<<attempts<<" neighborhoods completed\n";
    }

    void strengthen(const PatchSettings &cfg) {
        double before=length();
        for (int k=cfg.first;k<min(n-1,cfg.stop);k*=2) local(k,cfg);
        if (cfg.stop>=n) local(n-1,cfg);
        polish(8,20);
        exhaustive_two();
        if (length()>before+1e-5) throw logic_error("Patch increased length");
    }
};
