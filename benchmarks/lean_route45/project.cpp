// Paired v5 DEF fragments only. Integer boxes exactly match geometry.py.
#include <algorithm>
#include <array>
#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
using Seg=array<int,5>;
struct Net {
    string header;
    vector<Seg> segments;
    long long length=0;
    int vias=0;
};
static void need(bool ok){if(!ok)throw runtime_error("invalid v5 fragment");}
static bool take(string_view& row,string_view prefix){
    if(row.substr(0,prefix.size())!=prefix)return false;
    row.remove_prefix(prefix.size());return true;
}
static int number(string_view& row){
    int v=0;
    auto r=from_chars(row.data(),row.data()+row.size(),v);
    need(r.ec==errc{} && v>=0 && v<=10000000);
    row.remove_prefix(r.ptr-row.data());
    return v;
}
static vector<Net> read(const char* path){
    ifstream is(path);
    vector<Net> nets;
    string line;
    bool end=false,done=false;
    while(getline(is,line)){
        if(!line.empty() && line.back()=='\r')line.pop_back();
        string_view s=line;
        if(end){need(!done && s=="END DESIGN");done=true;continue;}
        if(s=="END NETS"){end=true;continue;}
        if(take(s," - ")){nets.push_back(Net{line});continue;}
        need(!nets.empty());
        if(s==" ;")continue;
        need(take(s,"  + ROUTED metal") || take(s,"    NEW metal"));
        int z=number(s);
        need(z>=1 && z<=10 && take(s," ( "));
        int x=number(s); need(take(s," "));
        int y=number(s); need(take(s," ) "));
        auto &d=nets.back();
        if(take(s,"via")){
            need(z<10 && number(s)==z && take(s,"_"));
            number(s);
            for(int l:{z,z+1})d.segments.push_back({l,x,y,x,y});
            d.vias++;
        }else{
            need(take(s,"( "));
            int u=number(s);need(take(s," "));
            int v=number(s);need(take(s," )") && (x==u || y==v));
            d.segments.push_back({z,min(x,u),min(y,v),max(x,u),max(y,v)});
            d.length+=abs(x-u)+abs(y-v);
        }
        need(s.empty() || s==" ;");
    }
    need(done && !nets.empty());
    return nets;
}
static Seg box(Seg s){
    const int halo[]={0,220,230,230,300,300,300,840,840,1680,1680};
    int h=halo[s[0]];
    return {s[0],s[1]-h,s[2]-h,s[3]+h-1,s[4]+h-1};
}
template<class F> void tiles(const Seg& s,F f){
    // Bias by one tile before division so negative coordinates round down.
    for(int a=(s[1]+2000)/2000;a<=(s[3]+2000)/2000;a++)
        for(int b=(s[2]+2000)/2000;b<=(s[4]+2000)/2000;b++)
            f((uint64_t(s[0])<<40)|(uint64_t(a)<<20)|b);
}
int main(int argc,char** argv)try{
    ios::sync_with_stdio(false);
    need(argc==3);
    auto a=read(argv[1]),b=read(argv[2]);
    need(a.size()==b.size());
    vector<int> ids;
    unordered_set<string> names;
    cout<<a.size()<<"\n";
    for(size_t i=0;i<a.size();++i){
        need(a[i].header==b[i].header);
        auto name=a[i].header.substr(3,a[i].header.find(' ',3)-3);
        need(!name.empty() && names.insert(name).second);
        if(a[i].segments!=b[i].segments){
            ids.push_back(int(i));
            cout<<name<<" "<<a[i].length<<" "<<a[i].vias<<" "<<b[i].length<<" "<<b[i].vias<<"\n";
        }
    }
    cout<<"EDGES\n";
    unordered_map<uint64_t,vector<pair<int,Seg>>> table;
    for(int i=0;i<int(ids.size());i++)for(auto s:a[ids[i]].segments){
        auto t=box(s);
        tiles(t,[&](uint64_t k){table[k].emplace_back(i,t);});
    }
    vector<int> marked(ids.size(),-1);
    for(int i=0;i<int(ids.size());i++){
        vector<int> dest;
        for(auto s:b[ids[i]].segments){
            auto t=box(s);
            tiles(t,[&](uint64_t k){
                auto it=table.find(k);
                if(it==table.end())return;
                for(auto &[j,r]:it->second){
                    if(i==j || marked[j]==i)continue;
                    if(t[1]<=r[3] && r[1]<=t[3] && t[2]<=r[4] && r[2]<=t[4]){
                        marked[j]=i;dest.push_back(j);
                    }
                }
            });
        }
        sort(dest.begin(),dest.end());
        for(auto j:dest)cout<<i<<" "<<j<<"\n";
    }
    return cout.flush()?0:1;
}catch(const exception &e){cerr<<e.what()<<"\n";return 1;}
