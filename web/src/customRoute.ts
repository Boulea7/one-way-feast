import {type Stop,distance} from './data';

// Treat stores at exactly the same coordinates as one indivisible visit.
// Most latitudes are unique, so allocate a longitude map only on a collision.
function groupSites(list:Stop[],start:number){
  const latitudes=new Map<number,number|Map<number,number>>();
  const members=new Map<Stop,Stop[]>(), sites:Stop[]=[];
  let origin=0;
  for(let i=0;i<list.length;i++){
    const stop=list[i];
    let row=latitudes.get(stop.lat);
    if(typeof row==='number'){
      row=new Map([[sites[row].lon,row]]);
      latitudes.set(stop.lat,row);
    }
    let index=row?.get(stop.lon);
    if(index===undefined){
      index=sites.length;
      if(row)row.set(stop.lon,index);
      else latitudes.set(stop.lat,index);
      sites.push(stop);
    }else{
      const site=sites[index], group=members.get(site)??[site];
      group.push(stop);members.set(site,group);
    }
    if(i===start)origin=index;
  }
  return {sites,members,origin};
}

// Compare every second cut in each direction using only changed edges.
function twoCuts(sites:Stop[],origin:number){
  const n=sites.length;
  let best=Infinity,cut=0,reverse=false;
  for(const rev of [false,true]){
    const p=rev?n-1-origin:origin;
    const at=(i:number)=>sites[rev?n-1-i:i];
    const before=at(p-1),first=at(0),removed=distance(before,at(p));
    for(let j=p;j<n;j++){
      const delta=distance(at(j),before)-removed+
        (j<n-1?distance(first,at(j+1))-distance(at(j),at(j+1)):0);
      if(delta<best){best=delta;cut=j;reverse=rev}
    }
  }
  const a=reverse?sites.reverse():sites,p=reverse?n-1-origin:origin;
  const path=a.slice(p,cut+1).concat(a.slice(0,p).reverse(),a.slice(cut+1));
  const joins=[cut-p];
  if(cut<n-1)joins.push(cut);
  return {path,joins};
}

// A straight chord is a lower bound on the great-circle distance.
function chord(a:Stop,b:Stop){
  const u=a.xyz,v=b.xyz;
  return 6371.0088*Math.sqrt((u[0]-v[0])**2+(u[1]-v[1])**2+(u[2]-v[2])**2);
}

function improve(path:Stop[],joins:number[]){
  const last=path.length-1, km=new Float64Array(last);
  for(let i=0;i<last;i++)km[i]=distance(path[i],path[i+1]);
  // Only scan edges against the new joins. Fixed rounds keep shared routes
  // deterministic across devices. The final station is free to change.
  for(let round=0;round<3;round++){
    let best=1e-7,lo=-1,hi=-1;
    for(const i of joins){
      if(!km[i])continue;
      const a=path[i],b=path[i+1];
      for(let k=0;k<=last;k++){
        if(Math.abs(i-k)<2||(k<last&&!km[k]))continue;
        const c=path[k],d=k<last?path[k+1]:null;
        const old=km[i]+(d?km[k]:0);
        const remaining=old-best-chord(a,c);
        if(remaining<=0||(d&&chord(b,d)>=remaining))continue;
        const saved=old-distance(a,c)-(d?distance(b,d):0);
        if(saved>best){best=saved;lo=Math.min(i,k);hi=Math.max(i,k)}
      }
    }
    if(lo<0)break;
    // Reverse (lo,hi], preserving the first visit and all interior lengths.
    for(let l=lo+1,r=hi;l<r;l++,r--){
      const tmp=path[l];path[l]=path[r];path[r]=tmp;
    }
    km.subarray(lo+1,hi).reverse();
    km[lo]=distance(path[lo],path[lo+1]);
    if(hi<last)km[hi]=distance(path[hi],path[hi+1]);
    joins=joins.map(i=>i>lo&&i<hi?lo+hi-i:i);
    if(!joins.includes(lo))joins.push(lo);
    if(hi<last&&!joins.includes(hi))joins.push(hi);
  }
}

function route(list:Stop[],start:number,refine:boolean){
  if(!list.length)return [];
  const selected=list[start];
  if(!selected)throw new RangeError('Invalid starting stop');
  const backward=start===list.length-1;
  const {sites,members,origin}=groupSites(backward?list.slice().reverse():list,backward?0:start);
  let path=sites;
  if(origin===sites.length-1)path=sites.reverse();
  else if(origin>0){
    const cut=twoCuts(sites,origin);
    path=cut.path;
    if(refine)improve(path,cut.joins);
  }
  if(!members.size)return path;
  const result:Stop[]=[];
  for(const site of path){
    const group=members.get(site);
    if(!group){result.push(site);continue}
    if(!result.length){
      const index=group.indexOf(selected);
      if(index>0){group.splice(index,1);group.unshift(selected)}
    }
    for(const stop of group)result.push(stop);
  }
  return result;
}

export function cutRoute(list:Stop[],start:number){
  return route(list,start,false);
}

export function customRoute(list:Stop[],start:number){
  return route(list,start,true);
}
