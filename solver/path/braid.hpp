// Search for two or three edge exchanges which repair each other's subtours.
struct Braid : Relay {
    static constexpr int W=7;
    struct Move {
        double gain;
        int k;
        int ends[2*W];
    };
    vector<Move> saved, options;
    vector<Order> incident;
    Order priority, atRank;
    int high, picks, quota;
    static bool better(const Move& a, const Move& b) {
        if(a.gain!=b.gain)return a.gain>b.gain;
        if(a.k!=b.k)return a.k<b.k;
        return lexicographical_compare(a.ends,a.ends+2*a.k,b.ends,b.ends+2*b.k);
    }
    // Retain a bounded number of promising moves per oriented root.
    // Store the first removed pair in ascending port order.
    void propose(int k,double gain) {
        Move mv{gain,k,{}};
        if(seq[0]<seq[1])copy(seq,seq+2*k,mv.ends);
        else {
            mv.ends[0]=seq[1];mv.ends[1]=seq[0];
            for(int j=2;j<2*k;j++)mv.ends[j]=seq[2*k+1-j];
        }
        if(int(options.size())<picks)options.push_back(mv);
        else if(better(mv,options.front())){
            pop_heap(options.begin(),options.end(),better);
            options.back()=mv;
        }else return;
        push_heap(options.begin(),options.end(),better);
    }
    // Assign each root exclusive priority over lower-priority cuts.
    // The floor permits some losing moves: a different positive move
    // may need one of them to reconnect the tour.
    void list(int depth,double gain,double floor){
        if(--quota<0)return;
        int x=seq[0],y=seq[2*depth-1];
        int width=depth==1?14:depth==2?7:depth==3?4:depth==4?3:2;
        for(auto [z,d]:candidates[y]){
            if(!width||quota<0||d+price[z]>gain+price[x]+floor)break;
            if(marked[z]||priority[z]<priority[x])continue;
            int w=mate[z];
            if(inner[y]==z||id[y]==id[z]||id[mate[y]]==id[z]||id[w]==id[y])continue;
            --width;
            seq[2*depth]=z;seq[2*depth+1]=w;
            double extra=gain-d+cost[z];
            double minimum=int(options.size())==picks?options.front().gain:-floor;
            if(extra>minimum&&inner[x]!=w&&id[x]!=id[w]&&id[mate[x]]!=id[w]&&id[x]!=id[z]){
                double close=extra-dist(id[x],id[w]);
                if(close>minimum)propose(depth+1,close);
            }
            if(depth+1==high)continue;
            marked[z]=marked[w]=1;
            list(depth+1,extra,floor);
            marked[z]=marked[w]=0;
        }
    }
    // Compress unchanged parts of the path to single chains. Each chain
    // joins consecutive cuts in path order. New links run between cuts in
    // each proposed move. Follow both kinds alternately to count cycles.
    int components(const Move& a,const Move* b,const Move* c,Order* small)const{
        static constexpr int cap=3*W;
        int k=0,rank[cap],chain[2*cap],via[2*cap],pos[2*cap],color[2*cap]{};
        for(const Move* e:{&a,b,c}){
            if(!e)continue;
            int start=2*k;
            for(int j=0;j<2*e->k;j++)pos[start+j]=position[e->ends[j]];
            for(int j=0;j<e->k;j++,k++){
                int u=2*k+1,v=j+1==e->k?start:u+1;
                via[u]=v;via[v]=u;
                int p=2*k+(pos[2*k]&1),q=k;
                while(q&&pos[rank[q-1]]>pos[p]){rank[q]=rank[q-1];--q;}
                rank[q]=p;
            }
        }
        for(int i=0;i<k;i++){
            int p=rank[i]^1,q=rank[(i+1)%k];
            chain[p]=q;chain[q]=p;
        }
        int count=0;
        for(int i=0;i<2*k;++i){
            if(color[i])continue;
            ++count;
            if(!small&&count>1)return 2;
            int x=i;
            do {
                int y=chain[x];
                color[x]=color[y]=count;
                x=via[y];
            }while(x!=i);
        }
        if(small&&count>1){
            int sizes[cap+1]{};
            for(int i=0;i<k;++i){
                int u=rank[i]^1,v=chain[u];
                sizes[color[u]]+=(pos[v]/2-pos[u]/2+m-1)%m;
            }
            int t=int(min_element(sizes+1,sizes+count+1)-sizes);
            for(int i=0;i<k;++i){
                int u=rank[i]^1,v=chain[u];
                if(color[u]!=t)continue;
                for(int j=(pos[u]/2+1)%m;j!=pos[v]/2;j=(j+1)%m)small->push_back(atRank[j]);
            }
        }
        return count;
    }
    void install(const Move& a){
        for(int j=1;j<2*a.k;j+=2)link(a.ends[j],a.ends[(j+1)%(2*a.k)]);
    }
    bool available(const Move& a)const{
        for(int j=0;j<2*a.k;j+=2)if(marked[a.ends[j]])return false;
        return true;
    }
    void mark(const Move& a,bool value){
        for(int j=0;j<2*a.k;j++)marked[a.ends[j]]=value;
    }
    void updateIndex(){
        atRank.resize(m);
        for(int i=0;i<2*m;i++)if(i<mate[i])atRank[position[i]/2]=i;
    }
    // In any repair, at least one added move must touch the smallest
    // isolated component. Query moves incident on its surviving links.
    void sweepMoves(int width,bool triple){
        int simple=0,pair=0,third=0;
        Order stamp(saved.size(),-1);
        updateIndex();
        for(int r=0;r<int(saved.size());++r){
            const Move& a=saved[r];
            if(a.gain<=eps)break;
            if(!available(a))continue;
            Order small;
            int count=components(a,nullptr,nullptr,&small);
            mark(a,true);
            int match=-1,extra=-1;
            if(count==1)++simple;
            else{
                double best=eps;
                int left=width;
                for(int q:small){
                    if(marked[q])continue;
                    for(int t:incident[q]){
                        const Move& b=saved[t];
                        double sum=a.gain+b.gain;
                        if(sum<=best)break;
                        if(stamp[t]==r||!available(b))continue;
                        stamp[t]=r;
                        Order again;
                        bool patch=triple&&left>0&&count<=4;
                        if(components(a,&b,nullptr,patch?&again:nullptr)==1){
                            match=t;extra=-1;
                            best=sum;
                        }else if(patch&&!again.empty()){
                            mark(b,true);
                            for(int u:again){
                                if(marked[u]||left<=0)continue;
                                for(int v:incident[u]){
                                    const Move& c=saved[v];
                                    double result=sum+c.gain;
                                    if(result<=best||left<=0)break;
                                    if(!available(c))continue;
                                    --left;
                                    if(components(a,&b,&c,nullptr)==1){
                                        match=t;extra=v;best=result;
                                    }
                                }
                            }
                            mark(b,false);
                        }
                    }
                }
                if(match<0){mark(a,false);continue;}
                mark(saved[match],true);install(saved[match]);
                if(extra>=0){mark(saved[extra],true);install(saved[extra]);++third;}
                else ++pair;
            }
            install(a);tour();updateIndex();
        }
        cerr<<m<<" moves "<<saved.size()<<" parts "<<simple<<"+"<<pair<<"+"<<third;
    }
    void paired(int count,double alpha,double noise,int style){
        double old=length();
        auto original=legs;
        for(int i=1;i<n;i++){
            double a=near[path[i-1]][0].d,b=near[path[i]][0].d;
            if(style==2)legs[i]=max(.15*legs[i],legs[i]-.4*(a+b));
            else if(style==3)legs[i]=sqrt(legs[i]*(a+b));
            if(noise>0)legs[i]*=1.+noise*(double(rng()%10000)/5000.-1.);
        }
        prepare(count,.3);
        legs.swap(original);
        for(int i=0;i<2*m;++i)cost[i]=legs[ranges[i/2]];
        prices(alpha);
        high=m<8000?7:m<22000?6:5;
        picks=m<4000?45:m<16000?22:12;
        priority.resize(2*m);
        iota(priority.begin(),priority.end(),0);
        if(style)shuffle(priority.begin(),priority.end(),rng);
        // During enumeration the original link pairs are (2i,2i+1).
        for(int i=0;i<2*m;i+=2)priority[i+1]=priority[i];
        saved.clear();
        for(int x=0;x<2*m;++x){
            int y=mate[x];
            marked[x]=marked[y]=1;
            seq[0]=x;seq[1]=y;
            options.clear();
            quota=m<5000?2500:m<16000?900:350;
            list(1,cost[x],1.2*cost[x]+.05);
            saved.insert(saved.end(),options.begin(),options.end());
            marked[x]=marked[y]=0;
        }
        sort(saved.begin(),saved.end(),better);
        incident.assign(2*m,{});
        for(int t=0;t<int(saved.size());++t){
            const auto& q=saved[t];
            for(int j=0;j<q.k;j++)incident[min(q.ends[2*j],q.ends[2*j+1])].push_back(t);
        }
        sweepMoves(m<18000?18:4,true);
        restore(old);
        cerr<<" saved "<<old-length()<<" km\n";
    }
    void braid(int rounds){
        double start=length();
        for(int r=0;r<rounds;r++){
            double before=length();
            for(int k=min(n-1,163+r*13);;k+=k*4/5){
                int c=min(n-1,k);
                paired(c,r%2?.46:.81,r%4==0?0:.53,r%4);
                if(c==n-1)break;
            }
            polish(5,18);exhaustive_two();
            if(length()>before+1e-5)throw logic_error("Braid pass increased length");
            cerr<<"braid "<<r+1<<" saved "<<before-length()<<" total "<<start-length()<<" km\n";
        }
    }

    // Spend extra trials on longer links. Alternate the original
    // crossover with paired repairs at nearby scales.
    void wide(int rounds){
        double start=length();
        for(int r=0;r<rounds;++r){
            double before=length();
            for(int k=470+rng()%710;k<min(n-1,15000);k+=k*(69+rng()%54)/100){
                int tries=k<1400?1250:k<2800?850:k<4700?510:k<7400?340:188;
                double alpha=.37+.56*(rng()%1000)/1000.;
                double noise=.04+.72*(rng()%1000)/1000.;
                evolve(k,tries,alpha,noise);
            }
            for(int k=1600+rng()%800;k<n-1;k+=k*(75+rng()%70)/100){
                paired(k,.62,.57,r%4);
            }
            polish(5,18);exhaustive_two();
            if(length()>before+1e-5)throw logic_error("Wide pass increased length");
            cerr<<"wide "<<r+1<<" saved "<<before-length()<<" overall "<<start-length()<<" km\n";
        }
        paired(n-1,.73,0.,0);polish(6,20);exhaustive_two();
    }
};
