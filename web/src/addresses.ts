import {routeFor,offsets} from './additions';
import {type Data,type Stop,type AddressRow,type Removal} from './data';

// point belongs to the historical screen. index always opens the current
// combined route, where a corrected location may have a different position.
type AddressMember={point:Stop;index:number;current?:Stop};
type AddressGroup={
  members:AddressMember[];min:number;max:number;key:string;
  example?:Example;merged?:Removal;
};
type Example={place:string;reason:string};

const examples:Record<string,Example>={
  'k-4f8212db439d8':{place:'米兰',reason:'两条记录都指向 Merlata Bloom。品牌条款和商场目录只支持一家餐厅。保留与其他来源位置更吻合的一条。'},
  'm-7f27d78e67364':{place:'广州',reason:'两个地图节点都没写门牌。各自关联的 Foursquare 记录却都写了江南大道中 348 号。暂时无法确认是否同一家。'},
  'add-cb49ac0f78a85':{place:'布宜诺斯艾利斯',reason:'Abasto 商场有三个铺号。底层和美食广场各有一家普通麦当劳，另有一家犹太洁食餐厅。第三家离已收录点只有 52.5 米。'},
  'm-04838c1cb7fe5':{place:'株洲',reason:'十处坐标写着同一个门牌，地图节点在同一天更新。可能复制了地址，不能把十个位置直接合成一家。'},
  'k-1b8d3083567a1':{place:'库埃纳瓦卡',reason:'两条记录都写着萨帕塔大道 801 号。肯德基官网的 Zapata 店定位距保留点约 2 米，另一条记录缺少独立分店的证据。'},
  'k-5ca6513df1344':{place:'梅里达',reason:'两份记录相距 1.67 公里，但都写 39 街 319 号。品牌页面与订餐页都指向 Leandro Valle 的 13 号铺，保留一站。'},
  'k-17dc62d4997d9':{place:'托卢卡',reason:'两条记录都写着 Alfredo del Mazo 705 号，原坐标却相距近 60 公里。托卢卡一处可核对到商场 30 号铺，另一处仍待核实。暂不合并。'},
  'm-1acf4e3ee9ee1':{place:'奥布河畔巴尔',reason:'两条记录相距 413 米，品牌分店页和门牌都指向勒克莱尔将军大道 24 号的 1525 号餐厅。保留与另两份位置资料相邻的点。'},
  'm-8bd915ec108fc':{place:'马图拉',reason:'两条记录的地址都带有店名前缀。去掉前缀后，它们与第三条同指印度 2 号公路第 158 公里、炼油厂对面的 A 地块。保留三份位置资料相互吻合的第三个点。'},
  'm-37d7199c72044':{place:'北京',reason:'两条记录都写前门大街 116 号。当地曾有前门大街和大栅栏两家分店，尚不能把历史地址和这两个位置一一对应。'},
  'm-45523e6393ea0':{place:'上海',reason:'两条记录都写潍坊路 162 号。历史店名和地址有多种写法，无法据此确认是同一家店。'},
  'k-413429dad9861':{place:'广州',reason:'两条记录都写远景路 172 号。南侧节点本身没有门牌，该地址来自关联资料，尚待核实。'},
  'm-01d06d4823659':{place:'中山',reason:'两条记录的地址都写到同一个广场和楼层，坐标却相距十多公里。保留两条记录，门牌和位置待核。'},
};

export function addressHint(row:AddressRow){
  const [lo,,ids]=row;
  const example=examples[ids[0]];
  if(example)return example.reason;
  if(lo<=300)return '附近还有同品牌记录写着相同地址。商场柜台、机场分区或公路两侧都可能共用门牌，需核对铺位。';
  return '这些地址在去掉标点并统一大小写后相同。不同城市可能有同名道路，仅凭门牌无法确定为同一家。';
}

// The address screen predates the Milan, branch identity and Mexico reviews.
// Recover retired and moved points so the plot and the archived distances agree.
export function addressBook(data:Data){
  const {addresses,removed}=data.editions.fieldcheck;
  const wanted=new Set(addresses.flatMap(row=>row[2]));
  const found=new Map<string,AddressMember>();
  routeFor(data,'both','fieldcheck').forEach((point,index)=>{
    if(wanted.has(point.id))found.set(point.id,{point,index});
  });
  const merged=new Map(removed.filter(r=>r.action==='omit'&&r.same_as).map(r=>[r.id,r]));
  const moved=new Set(removed.filter(r=>r.action==='move').map(r=>r.id));
  for(const point of routeFor(data,'both','revised')){
    if(!wanted.has(point.id))continue;
    const live=found.get(point.id);
    if(live&&moved.has(point.id))found.set(point.id,{point,index:live.index,current:live.point});
    else if(!live&&merged.has(point.id))found.set(point.id,{point,index:-1});
  }
  const ranks=Object.keys(examples);
  const rank=(key:string)=>ranks.includes(key)?ranks.indexOf(key):ranks.length;
  const groups:AddressGroup[]=addresses.map(([min,max,ids])=>{
    const members=ids.map(key=>{
      const m=found.get(key);
      if(!m)throw Error('Unknown address ID '+key);
      return m;
    });
    const key=ids[0];
    return {members,min,max,key,example:examples[key],merged:ids.map(id=>merged.get(id)).find(Boolean)};
  });
  return groups.sort((a,b)=>rank(a.key)-rank(b.key)||a.min-b.min||a.key.localeCompare(b.key));
}

export function addressPlot(group:AddressGroup){
  // North is up. The first member is the azimuthal equidistant projection origin.
  const xy=group.members.map(m=>offsets(group.members[0].point,m.point));
  const x=xy.map(p=>p.x),y=xy.map(p=>p.y);
  const dx=Math.max(...x)-Math.min(...x),dy=Math.max(...y)-Math.min(...y);
  const ratio=1/(Math.max(dx/216,dy/86)||1);
  const unit=10**Math.floor(Math.log10(56/ratio));
  const km=([5,2,1].find(k=>k*unit*ratio<=56)||1)*unit;
  const pins=xy.map(p=>({x:180+(p.x-Math.min(...x)-dx/2)*ratio,y:67+(p.y-Math.min(...y)-dy/2)*ratio}));
  // Keep each anchor at its projected position. Put crowded labels in two columns.
  const crowded=pins.some((p,i)=>pins.slice(i+1).some(q=>Math.hypot(p.x-q.x,p.y-q.y)<29));
  const labels=pins.slice();
  if(crowded){
    const order=pins.map((p,i)=>({...p,i})).sort((a,b)=>a.x-b.x);
    const split=Math.ceil(order.length/2);
    for(const right of [false,true]){
      const col=right?order.slice(split):order.slice(0,split);
      const edge=right?col.at(-1)!.x+30:col[0].x-30;
      col.sort((a,b)=>a.y-b.y);
      const gap=25;
      let bottom=15;
      for(const [j,p] of col.entries()){
        const y=Math.max(bottom,Math.min(115-gap*(col.length-1-j),p.y));
        labels[p.i]={x:edge,y};
        bottom=y+gap;
      }
    }
  }
  return {pins,labels,crowded,km,bar:km*ratio};
}
