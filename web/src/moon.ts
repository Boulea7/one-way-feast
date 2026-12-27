import type {Route} from './data';
import feature from './moon.json';

export const moonSeconds=feature.duration;
export const moonFrames=moonSeconds*feature.fps;
export const moonMarks:[number,string][]=feature.chapters.map(({t,title})=>[t,title]);

// Millisecond links must stay inside the presented frame, including the last one.
export function moonLinkTime(t:number){
  const frame=Math.min(moonFrames-1,Math.max(0,Math.floor(t*feature.fps+.0001)));
  const start=Math.ceil(1000*frame/feature.fps);
  const end=Math.ceil(1000*(frame+1)/feature.fps)-1;
  return String(Math.min(end,Math.max(start,Math.round(t*1000)))/1000);
}

export function moonBookmark(q:URLSearchParams) {
  const active=q.get('view')==='moon';
  const t=Number(q.get('t'));
  const lang=active?q.get('lang'):null;
  return {t:active&&t>0&&t<moonSeconds?t:0,lang:lang==='en'?'en':lang==='off'?'':'zh'};
}

export function moonCaptionParams(q:URLSearchParams,lang:string){
  if(lang==='en'||lang==='')q.set('lang',lang||'off');
  else q.delete('lang');
}

// The odometer follows arc length. A linear interpolation of the number of
// stops would send the reader to a different restaurant in almost every frame.
export function moonStation(frame:number) {
  for(const {route,start,visits} of feature.trips){
    const i=frame-start*feature.fps;
    if(i>=0&&i<visits.length)return {route:route as Route,index:visits[i]-1};
  }
  return null;
}

export function moonTopic(seconds:number){
  if(seconds<22)return 'poland';
  if(seconds<44)return 'research';
  if(seconds<56)return 'plates';
  const station=moonStation(Math.floor(seconds*feature.fps));
  if(station)return station.route;
  if(seconds<116)return 'rio';
  if(seconds<142)return 'both';
  if(seconds<150)return 'game';
  if(seconds<158)return 'editions';
  return 'coverage';
}
