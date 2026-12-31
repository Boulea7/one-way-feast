import raw from '../../sources/brand/quarter/quarter.json';
import {type Brand, type Data, type Edition, type Route, countryName} from './data';
import {marketsFor, routeFor} from './additions';

type Mapping='grouped'|'proxy'|'direct'|'aggregate'|'unmatched'|'historical';
type Row={cc:string;brand:Brand;n:number;ref:number|null;date:string|null;mapping:Mapping};
type Mode='quarter'|'full';
const parents=new Map(Object.entries(raw.groups).flatMap(([key,values])=>values.map(code=>[code,key] as const)));
export const reports=raw.sources;
export const marketName=(code:string)=>code==='*'?'其余市场合计':countryName(code);
export const difference=(row:Row)=>row.ref===null?null:row.n-row.ref;

export function marketReport(data:Data,v:Edition,mode:Mode='quarter'):Row[]{
  if(mode==='full')return marketsFor(data,v).map(([cc,brand,n,ref,date])=>({
    cc,brand,n,ref,date,mapping:ref===null?'unmatched':'historical'
  }));
  // A map entry is one stop ID. Use ISO areas before grouping: KFC's
  // quarterly comparison keeps Jersey and the Isle of Man separate.
  const sums={kfc:new Map<string,number>(),mcd:new Map<string,number>()};
  for(const {brand,cc} of routeFor(data,'both',v)){
    const key=(brand==='mcd'&&parents.get(cc))||cc;
    const counts=sums[brand];
    counts.set(key,(counts.get(key)??0)+1);
  }
  const date=raw.asOf;
  const rows:Row[]=(raw.markets as [string,Brand,number,Mapping][]).map(([cc,brand,ref,mapping])=>{
    const n=sums[brand].get(cc)??0;
    sums[brand].delete(cc);
    return {cc,brand,n,ref,date,mapping};
  });
  // The filing supplies no market-by-market split within the two 'Other' rows.
  rows.push({cc:'*',brand:'mcd',n:[...sums.mcd.values()].reduce((a,n)=>a+n,0),ref:raw.otherMcd,date,mapping:'aggregate'});
  for(const [cc,n] of sums.kfc)rows.push({cc,brand:'kfc',n,ref:null,date:null,mapping:'unmatched'});
  return rows;
}

export const regions={global:'全球',mainland:'中国内地',outside_mainland:'内地以外'} as const;
export type Region=keyof typeof regions;

// Start from the reported worldwide totals. Subtraction keeps all stops,
// including those not broken out individually in the filings.
export function regionReport(data:Data,version:Edition){
  const {routes}=data.editions.stats[version];
  const cn={mcd:0,kfc:0,both:0};
  for(const [cc,b,n] of marketsFor(data,version)){
    if(cc==='CN'){cn[b]+=n;cn.both+=n}
  }
  function count(brand:Route){
    const n=routes[brand].stops,ref=data.official[brand];
    const mainland=brand==='both'?data.mainlandOfficial:data.mainlandByBrand[brand];
    return {
      global:{n,ref},mainland:{n:cn[brand],ref:mainland},
      outside_mainland:{n:n-cn[brand],ref:ref-mainland}
    };
  }
  return {mcd:count('mcd'),kfc:count('kfc'),both:count('both')};
}

export function byGap(a:Row,b:Row){
  const x=difference(a),y=difference(b);
  return (y===null?-1:Math.abs(y))-(x===null?-1:Math.abs(x))||a.cc.localeCompare(b.cc)||a.brand.localeCompare(b.brand);
}
