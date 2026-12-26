// Optional open-path improvement via ruin, variable-depth repair and
// crossover of complete matchings. All random choices use Search::rng.
struct Relay : Patcher {
    static constexpr int H=17;
    int seq[2*H], limit;
    bool feasible(int k) const {
        // Follow the k chains that remain after cutting k edges.
        int rank[H], next[2*H];
        for(int i=0;i<k;i++){
            int a=2*i+(position[seq[2*i]]&1), j=i;
            while(j && position[seq[rank[j-1]]]>position[seq[a]]){rank[j]=rank[j-1];--j;}
            rank[j]=a;
        }
        for(int j=0;j<k;++j){
            int a=rank[j]^1,b=rank[(j+1)%k];
            next[a]=b;next[b]=a;
        }
        int p=0;
        for(int j=0;j<k;++j){
            p=next[p];
            p=(p&1) ? (p+1)%(2*k) : (p?p-1:2*k-1);
            if(!p) return j==k-1;
        }
        return false;
    }
    // Reweight endpoint distances by an iterative estimate of the cost
    // to pair each exposed port. Ports belonging to a singleton need
    // different neighbors. Updating prices alters search order only.
    void prices(double alpha) {
        for(double& p:price) p=0.;
        for(int it=0;it<9;it++){
            for(int i=0;i<2*m;++i){
                if(id[i]<0||candidates[i].empty())continue;
                int a=-2;
                double d=1e15,e=d,h=d;
                bool twin=id[i]==id[inner[i]];
                for(auto [j,length]:candidates[i]){
                    if(id[j]<0 || inner[i]==j) continue;
                    double v=length+price[j];
                    if(v<d){
                        if(id[j]!=a){h=e;e=d;}
                        d=v;a=id[j];
                    }else if(id[j]!=a&&v<e){h=e;e=v;}
                    else if(id[j]!=a&&v<h){h=v;}
                }
                if(e<1e14 && h<1e14) {
                    double target=0.5*(twin?e+h:d+e);
                    price[i]=0.5*(price[i]-target);
                    if(twin)price[inner[i]]=price[i];
                }
            }
        }
        for(int i=0;i<2*m;i++)price[i]=price[i]*alpha-cost[i]*(1.-alpha)*.5;
        for(auto& row:candidates)sort(row.begin(),row.end(),[&](Edge a,Edge b){
            double x=a.d+price[a.v], y=b.d+price[b.v];
            return x!=y? x<y : a.v<b.v;
        });
    }
    int extend(int depth,double gain){
        int x=seq[0],y=seq[2*depth-1];
        int width=depth<=1 ? 10 : depth<=2 ? 6 : depth<=3 ? 4 : depth<6 ? 3 : depth<9?2:1;
        if(--limit<0) return 0;
        for(auto [z,d]:candidates[y]){
            if(limit<0||!width||d+price[z]+eps>=gain+price[x])break;
            if(marked[z])continue;
            int w=mate[z];
            if(inner[y]==z||id[y]==id[z]||id[mate[y]]==id[z]||id[w]==id[y])continue;
            seq[2*depth]=z; seq[2*depth+1]=w;
            double extra=gain+cost[z]-d;
            if(extra>eps && inner[x]!=w&&id[x]!=id[w]&&id[mate[x]]!=id[w]&&id[x]!=id[z] &&
               extra-dist(id[x],id[w])>eps && feasible(depth+1))return depth+1;
            --width;
            if(depth+1==H)continue;
            marked[z]=marked[w]=1;
            int k=extend(depth+1,extra);
            marked[z]=marked[w]=0;
            if(k)return k;
        }
        return 0;
    }
    // Randomized exchange of links near one endpoint. The links not
    // selected remain fixed, as do all chains between exposed ports.
    void kick(int x, Order &hot) {
        Order cuts;
        auto add=[&](int q){
            if(position[q]&1)q=mate[q];
            if(find(cuts.begin(),cuts.end(),q)==cuts.end())cuts.push_back(q);
        };
        add(x);
        int target=4+rng()%5;
        int y=x;
        for(int attempt=0;attempt<40&&int(cuts.size())<target;attempt++){
            auto &row=candidates[y];
            if(row.empty())break;
            int v=row[rng()%row.size()].v;
            add(v);
            if(rng()%3==0)y=rng()%2?v:mate[v];
        }
        if(cuts.size()<3)return;
        sort(cuts.begin(),cuts.end(),[&](int a,int b){return position[a]<position[b];});
        vector<array<int,2>> chains;
        int k=int(cuts.size());
        for(int i=0;i<k;++i){
            int a=mate[cuts[i]],b=cuts[(i+1)%k];
            if(rng()%2)swap(a,b);
            chains.push_back({a,b});
            hot.push_back(a);hot.push_back(b);
        }
        shuffle(chains.begin(),chains.end(),rng);
        for(int i=0;i<k;++i)link(chains[i][1],chains[(i+1)%k][0]);
        tour();
    }

    void descend(Order hot,int cap,int passes,bool all) {
        vector<char> seen(2*m);
        for(int pass=0;pass<passes;pass++){
            fill(seen.begin(),seen.end(),0);
            Order order;
            auto activate=[&](int a){if(!seen[a]){order.push_back(a);seen[a]=1;}};
            if(all&&pass==0){
                order.resize(2*m); iota(order.begin(),order.end(),0);
            }else for(int a:hot){
                activate(a);activate(mate[a]);
                for(int j=0;j<min(7,int(candidates[a].size()));j++){
                    int b=candidates[a][j].v;
                    activate(b);activate(mate[b]);
                }
            }
            hot.clear();
            shuffle(order.begin(),order.end(),rng);
            for(int x:order){
                int y=mate[x];marked[x]=marked[y]=1;
                seq[0]=x;seq[1]=y;
                limit=cap;
                int k=extend(1,cost[x]);
                marked[x]=marked[y]=0;
                if(k){
                    for(int i=1;i<2*k;i+=2)link(seq[i],seq[(i+1)%(2*k)]);
                    tour();
                    hot.insert(hot.end(),seq,seq+2*k);
                }
            }
            if(hot.empty())break;
        }
    }

    // Split the difference between two matchings into disjoint
    // alternating cycles. A component may be copied from the donor
    // only if the resulting matching connects every retained chain.
    double combine(const Order& donor) {
        vector<Order> changes;
        vector<double> score;
        vector<char> seen(2*m);
        double total=0;
        for(int i=0;i<2*m;++i){
            if(seen[i]||donor[i]==mate[i])continue;
            Order cycle;
            double gain=0;
            int x=i;
            do {
                int y=donor[x];
                seen[x]=seen[y]=1;
                cycle.push_back(x);cycle.push_back(y);
                gain+=cost[y]-dist(id[x],id[y]);
                x=mate[y];
            }while(x!=i);
            score.push_back(gain);
            changes.push_back(std::move(cycle));
            total+=gain;
        }
        if(changes.empty()) return 0.;
        auto saved=mate;
        Order ranking(changes.size());
        iota(ranking.begin(),ranking.end(),0);
        sort(ranking.begin(),ranking.end(),[&](int a,int b){return score[a]>score[b];});
        auto apply=[&](int i,const Order &source){
            for(int a:changes[i])if(a<source[a])link(a,source[a]);
        };
        auto valid=[&](){
            int x=0;
            for(int k=0;k<m;k++){
                x=inner[mate[x]];
                if(!x)return k+1==m;
            }
            return false;
        };
        double gain=0;
        vector<char> used(changes.size());
        for(int i:ranking){
            if(score[i]<=eps||used[i])continue;
            apply(i,donor);
            if(!valid()){
                bool done=false;
                int attempts=12;
                for(int j:ranking){
                    if(i==j||used[j])continue;
                    if(score[i]+score[j]<=eps||!--attempts)break;
                    apply(j,donor);
                    if(valid()){
                        gain+=score[j];
                        used[j]=1;done=true;
                        break;
                    }
                    apply(j,saved);
                }
                if(!done){
                    apply(i,saved);
                    continue;
                }
            }
            used[i]=1;gain+=score[i];
        }
        if(total>gain+eps){
            for(int i:ranking)apply(i,donor);
            gain=total;
        }
        tour();
        return gain;
    }

    void evolve(int count,int rounds,double alpha,double noise){
        double old=length();
        // Only ranking and candidate prices see the jitter. All accepted
        // changes and all comparisons use exact spherical lengths.
        auto original=legs;
        if(noise>0)for(double &d:legs)d*=1.+noise*(double(rng()%10000)/5000.-1.);
        prepare(count,.3);
        legs.swap(original);
        for(int i=0;i<2*m;++i)cost[i]=legs[ranges[i/2]];
        prices(alpha);
        descend({},m<3000?1800:460,4,true);
        int improved=0;
        for(int trial=0;trial<rounds;trial++){
            if(trial&&trial%25==0)prices(.36+.62*((rng()%1000)/1000.));
            Order incumbent=mate;
            Order hot;
            int nflip=1+rng()%min(9,max(1,m/240+1));
            for(int i=0;i<nflip;i++)kick(rng()%(2*m),hot);
            descend(hot,120,6,false);
            if(m<360||trial%31==0)for(int step=0;step<2&&bridge();step++){}
            descend(hot,360,5,m<480);
            auto trial_mate=mate;
            double start=0.5*accumulate(cost.begin(),cost.end(),0.);
            // Try both directions. Accepted cycle combinations need not
            // be the same when the parents exchange roles.
            double partial=combine(incumbent);
            auto first=mate;
            for(int i=0;i<2*m;i++)if(i<incumbent[i])link(i,incumbent[i]);
            double second=combine(trial_mate);
            double delta=start-0.5*accumulate(cost.begin(),cost.end(),0.);
            if(partial>delta+eps){
                for(int i=0;i<2*m;i++)if(i<first[i])link(i,first[i]);
                tour();second+=partial-delta;
            }
            if(second>eps) ++improved;
        }
        restore(old);
        cerr<<"links "<<count<<" attempts "<<rounds<<" gains "<<improved<<" saved "<<old-length()<<" km\n";
    }

    void refine(int rounds){
        double start=length();
        for(int r=0;r<rounds;r++){
            double before=length();
            for(int k=min(n-1,86+(r*15)%35);;k+=k*4/5){
                int count=min(n-1,k);
                int tries=k<1000?185:k<3500?116:k<7000?95:k<16000?68:k<24000?47:28;
                evolve(count,n<256?min(tries,22):tries,.82,r%3==0?0:r%3==1?.34:.78);
                if(count==n-1)break;
            }
            polish(5,18);exhaustive_two();
            if (length()>before+1e-5) throw logic_error("Improvement pass increased length");
            cerr<<"relay "<<r+1<<" saved "<<before-length()<<" km, total saved "<<start-length()<<" km\n";
        }
    }
};
