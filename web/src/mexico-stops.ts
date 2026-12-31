import {fmt,names,type Stop} from './data';

export const mexicoFilm={
  edition:'v1.8.1',
  merida:[{id:'k-9e349e20ce418',branch:'1129'},{id:'add-a2fa8a247793f',branch:'1397'}]
} as const;

// The film follows Calle 67 to Calle 65. The live jump follows the route, in either direction.
export function meridaVisit(route:readonly Pick<Stop,'id'|'brand'>[]){
  const [first,last]=mexicoFilm.merida.map(({id,branch})=>({
    branch,index:route.findIndex(p=>p.id===id&&p.brand==='kfc')
  })).sort((a,b)=>a.index-b.index);
  if(first.index<0)return null;
  const between=last.index-first.index-1;
  const middle=between===1?names[route[first.index+1].brand]:between?'途经 '+fmt(between)+' 站':'';
  const order=[first.branch,middle,last.branch].filter(Boolean).join(' → ');
  return {index:first.index,order};
}
