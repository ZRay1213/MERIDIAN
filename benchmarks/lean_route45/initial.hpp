// Included inside Router, immediately before solve(). Only the first pass
// can reuse geometry. All negotiated conflict scans and cleanup still run.
bool localECO=getenv("MERIDIAN_LOCAL")!=nullptr;
vector<unsigned char> reuseFirst, pinMoved;
void firstPassCache(bool load, const char* file=nullptr, vector<Route>* old=nullptr) {
    fstream io(file ? file : (load ? (localECO ? "parent.full" : "parent.r0") : "routes.r0"),
               ios::binary | (load ? ios::in : ios::out));
    io.exceptions(ios::badbit | ios::failbit);
    auto scalar = [&](int &v) {
        if (load) io.read(reinterpret_cast<char*>(&v), sizeof(v));
        else io.write(reinterpret_cast<const char*>(&v), sizeof(v));
    };
    auto expect = [&](int expected) {
        int v=expected;
        scalar(v);
        if(v!=expected) throw runtime_error("R0 format or grid mismatch");
    };
    auto items = [&](auto &seq) {
        int n=int(seq.size());
        scalar(n);
        if(n<0 || size_t(n)>state.size()) throw runtime_error("R0 shape count");
        if(load) seq.resize(n);
        if(!n) return;
        if(load) io.read(reinterpret_cast<char*>(seq.data()), sizeof(seq[0])*n);
        else io.write(reinterpret_cast<const char*>(seq.data()), sizeof(seq[0])*n);
    };
    expect(0x524f3032);
    expect(int(nets.size()));
    expect(int(state.size()));
    vector<pair<int,int>> moved;
    if(!file){reuseFirst.assign(nets.size(),0);pinMoved.assign(nets.size(),0);}
    for(size_t i=0;i<nets.size();i++){
        auto &r=old?old->at(i):nets[i];
        expect(int(i)); expect(int(r.pins.size())); expect(int(r.clk));
        bool changed=false;
        for(auto p:r.pins){
            int x=p.x,y=p.y;
            expect(p.z); expect(p.side); scalar(x); scalar(y);
            if(x!=p.x || y!=p.y){
                if(p.z!=1 || p.side || r.clk || moved.size()>=64)
                    throw runtime_error("Unsupported R0 pin change");
                moved.emplace_back(x,y);
                moved.emplace_back(p.x,p.y);
                changed=true;
            }
        }
        if(!file && changed)pinMoved[i]=1;
        items(r.points); items(r.vias); items(r.segs);
        int n=int(r.edges.size());
        scalar(n);
        if(n<0 || size_t(n)>state.size()) throw runtime_error("R0 edge count");
        if(load) r.edges.resize(n);
        for(auto &e:r.edges){scalar(e.first);scalar(e.second);}
        if(!load) continue;
        auto valid=[&](int v){return v>0 && size_t(v)<state.size();};
        if(!all_of(r.points.begin(),r.points.end(),valid) ||
           !all_of(r.vias.begin(),r.vias.end(),valid))
            throw runtime_error("R0 vertex");
        for(auto e:r.edges) if(!valid(e.first)||!valid(e.second))
            throw runtime_error("R0 edge");
        for(auto s:r.segs){
            if(s.z<1 || s.z>10) throw runtime_error("R0 layer");
            r.length+=abs(s.x-s.a)+abs(s.y-s.b);
        }
        if(r.pins.size()>1 && !changed){
            if(r.points.empty()) throw runtime_error("Empty R0 net");
            if(!file)reuseFirst[i]=1;
        }
    }
    expect(0x454e4432);
    if(load && io.peek()!=EOF) throw runtime_error("R0 trailing data");
    io.close();
    if(!load || file) return;
    // Install fixed parent routes before searching moved connections.
    // Negotiated repair can still rip them up if any conflict is found.
    if(localECO){
        int fixed=0;
        for(size_t i=0;i<nets.size();i++) if(reuseFirst[i]){
            stamp(nets[i],1);
            fixed++;
        }
        cerr<<"Local seed moved="<<moved.size()/2<<" fixed="<<fixed<<endl;
        return;
    }
    // Heuristic invalidation, not a proof of independence. Routes outside
    // the halo are only seeds. A final global conflict scan is mandatory.
    int halo=20*u, saved=0;
    for(size_t i=0;i<nets.size();i++) if(reuseFirst[i]){
        for(int v:nets[i].points){
            auto a=nodes[v];
            for(auto p:moved) if(abs(p.first-a.x)<=halo && abs(p.second-a.y)<=halo){
                reuseFirst[i]=0;break;
            }
            if(!reuseFirst[i])break;
        }
        saved+=reuseFirst[i];
    }
    cerr<<"R0 moved="<<moved.size()/2<<" reused="<<saved<<endl;
}
void verifyFinal(){
    long long faults=0;
    for(auto &r:nets) if(r.pins.size()>1){
        if(r.points.empty())throw runtime_error("Missing path");
        faults+=conflict(r,false);
    }
    cerr<<"Complete grid scan conflicts="<<faults<<endl;
    if(faults)throw runtime_error("Unresolved route");
}

vector<vector<int>> priorReads;
vector<int> lastRead;
void keepReads(int i, const vector<int>& reads) {
    if(priorReads.empty()) {
        priorReads.resize(nets.size());
        lastRead.assign((state.size()+31)/32,-1);
    }
    for(int v:reads) if(lastRead[v>>5]!=i){
        lastRead[v>>5]=i;
        priorReads[i].push_back(v>>5);
    }
}
void saveReads(){
    ofstream os("routes.reads",ios::binary);
    os.exceptions(ios::badbit|ios::failbit);
    if(priorReads.size()!=nets.size())throw runtime_error("No recorded polish");
    for(auto &v:priorReads){
        int n=int(v.size());
        os.write(reinterpret_cast<const char*>(&n),sizeof(n));
        if(n)os.write(reinterpret_cast<const char*>(v.data()),sizeof(int)*n);
    }
    os.close();
}
// Reuse only unchanged pre-polish nets whose old search footprint does
// not intersect the conservative set of invalidated grid buckets.
void replayPolish(const vector<int>& queue,int quota,double coupling,double cost) {
    vector<Route> before(nets.size()),after(nets.size());
    for(size_t i=0;i<nets.size();i++){
        before[i].pins=after[i].pins=nets[i].pins;
        before[i].clk=after[i].clk=nets[i].clk;
    }
    firstPassCache(true,"parent.fast",&before);
    firstPassCache(true,"parent.full",&after);
    ifstream io("parent.reads",ios::binary);
    io.exceptions(ios::badbit|ios::failbit);
    changed.resize((state.size()+31)/32);
    batchId=1;
    priorReads.resize(nets.size());
    for(auto &v:priorReads){
        int n;
        io.read(reinterpret_cast<char*>(&n),sizeof(n));
        if(n<0 || size_t(n)>changed.size())throw runtime_error("Bad R0 reads");
        v.resize(n);
        if(n)io.read(reinterpret_cast<char*>(v.data()),sizeof(int)*n);
        for(int j:v)if(j<0 || size_t(j)>=changed.size())throw runtime_error("Bad R0 page");
    }
    if(io.peek()!=EOF)throw runtime_error("Trailing reads");
    auto same=[](const Route &a,const Route &b){
        return a.length==b.length && a.vias==b.vias && a.points==b.points && a.edges==b.edges;
    };
    vector<unsigned char> fresh(nets.size());
    for(size_t i=0;i<nets.size();i++){
        auto &r=nets[i];
        if(pinMoved[i] || !same(before[i],r)){
            fresh[i]=1;
            invalidate(before[i]);
            invalidate(after[i]);
            invalidate(r);
        }
    }
    int hit=0,miss=0;
    expanded=0;
    for(int i:queue){
        auto &r=nets[i];
        const auto &reads=priorReads[i];
        bool dirty=fresh[i] || reads.empty() ||
            any_of(reads.begin(),reads.end(),[&](int k){return changed[k].stamp==batchId;});
        if(!dirty){
            stamp(r,-1);
            stamp(after[i],1);
            if(!conflict(after[i],false)){
                after[i].name=r.name;
                after[i].hp=r.hp;
                r=std::move(after[i]);hit++;
                continue;
            }
            stamp(after[i],-1);
            stamp(r,1);
        }
        miss++;
        Proposal p;
        p.coupling=coupling;
        propose(p,r,quota,false);
        if(p.complete){
            stamp(r,-1);
            if(merit(p.alt,coupling,cost)<merit(r,coupling,cost)){
                stamp(p.alt,1);
                bool legal=!conflict(p.alt,false);
                stamp(p.alt,-1);
                if(legal)r=std::move(p.alt);
            }
            stamp(r,1);
        }
        if(fresh[i] || !same(after[i],r)){
            invalidate(after[i]);
            invalidate(r);
        }
    }
    cerr<<"Polish replay reused="<<hit<<" recomputed="<<miss<<" expanded="<<expanded
        <<" t="<<seconds()<<" wl="<<total/u<<" via="<<via_count<<endl;
}
