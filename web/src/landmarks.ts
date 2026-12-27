import type {Correction,Route} from './data';

// d(a',b') and d(a,b) differ by at most d(a,a')+d(b,b'). Each
// displaced site touches at most two legs, even for a zero-length leg.
// Use integer millimetres so rounding the displayed ceiling is conservative.
export function landmarkImpact(changes:Correction[],choice:Route,percent:number){
  if(!Number.isInteger(percent)||percent<0||percent>100)throw Error('Invalid radius percentage');
  const sites=changes.filter(p=>p.action==='add'&&(choice==='both'||choice===p.brand));
  const radii=sites.filter(p=>p.radius_m).map(p=>{
    if(!/^\d+(?:\.\d{1,3})?$/.test(p.radius_m)||Number(p.radius_m)<=0)throw Error('Invalid radius');
    return {mm:Math.round(Number(p.radius_m)*1000),brand:p.brand};
  });
  radii.sort((a,b)=>b.mm-a.mm);
  const mm=radii.reduce((a,b)=>a+b.mm,0);
  return {total:sites.length,count:radii.length,radii,maxMeters:(radii[0]?.mm||0)/1000,
    sumMeters:mm/1000,changeKm:Math.ceil(2*mm*percent/1_000_000)/100};
}
