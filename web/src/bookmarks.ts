import {firstEdition,routeFor} from './additions';
import type {Data, Edition, Route, Stop} from './data';

export const chapters={
  research:['distance','savings','switches','roads'],
  coverage:['overview','markets','mainland','addresses','radius','sources']
} as const;
export type Chapter=typeof chapters[keyof typeof chapters][number];
export type ChapterSelect={chapter?:Chapter;chooseChapter:(c:Chapter)=>void};
export type QuestionLink={id:string;brand:Route;edition:Edition;omitted:string[]};

export function initialRegion(q:URLSearchParams){
  const scope=q.get('scope'),topic=q.get('topic');
  if(q.get('view')==='coverage'&&(!topic||topic==='overview')
     &&(scope==='mainland'||scope==='outside_mainland'))return scope;
  return 'global' as const;
}

export function initialRadius(q:URLSearchParams){
  const raw=q.get('metres');
  return q.get('view')==='coverage'&&q.get('topic')==='radius'&&raw!==null&&/^(0|[1-9]\d*0)$/.test(raw)&&Number(raw)<=1000?Number(raw):500;
}

export function firstChapter(q:URLSearchParams){
  const view=q.get('view');
  if(view==='coverage'||view==='research')return chapters[view].find(c=>c===q.get('topic'));
}

export function firstQuestion(q:URLSearchParams):QuestionLink|undefined{
  if(q.get('view')!=='questions')return;
  const brand=q.get('studyRoute'),ed=q.get('studyEdition');
  if((brand!=='kfc'&&brand!=='mcd'&&brand!=='both')||
     (ed!=='record'&&ed!=='control'&&ed!=='plus'&&ed!=='film'))return;
  return {brand,edition:ed,id:q.get('case')||'',omitted:(q.get('skip')||'').split(',').filter(Boolean)};
}

// Early links predate edition tags. Only infer an edition for an otherwise
// missing ID when the URL does not specify one. Keep explicit versions intact.
export function linkedEdition(data:Data,q:URLSearchParams){
  const legacy=firstEdition(q);
  if(q.has('edition'))return legacy;
  const id=q.get('from')||q.get('stop');
  if(!id||!id.startsWith('add-'))return legacy;
  if(data.editions.fieldcheck.changes.some(r=>r.id===id&&r.action==='add'))return 'fieldcheck';
  if(data.editions.changes.some(r=>r.id===id&&r.action==='add'))return 'revised';
  if(legacy==='film'&&data.editions.extra.some(r=>r.id===id))return 'record';
  if(legacy==='film')return 'plus';
  return legacy;
}
export function missingLocation(q:URLSearchParams,base:Stop[]){
  for(const key of ['from','stop'] as const){
    const id=q.get(key);
    if(id&&!base.some(s=>s.id===id))return {id,key};
  }
}

export function alternatives(data:Data,id:string){
  const removed=data.editions.fieldcheck.removed.find(r=>r.id===id&&r.action==='omit')
    || data.editions.removed.find(r=>r.id===id&&r.action==='omit');
  const versions:Edition[]=['fieldcheck','revised','record','plus','film'];
  const links:{edition:Edition;i:number;point:Stop;successor:boolean}[]=[];
  if(!/^(?:k|m|add)-[a-z0-9-]+$/i.test(id))return links;
  for(const edition of versions){
    const route=routeFor(data,'both',edition);
    const i=route.findIndex(s=>s.id===id);
    if(i!==-1){
      links.push({edition,i,point:route[i],successor:false});
      break;
    }
    if(removed?.same_as&&edition==='fieldcheck'){
      const n=route.findIndex(s=>s.id===removed.same_as);
      if(n!==-1)links.push({edition,i:n,point:route[n],successor:true});
    }
  }
  return links;
}
