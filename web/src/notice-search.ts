import type {Data} from './data';

export type NoticeHit={
  city:string;
  page:number;
  row:number;
  url:string;
  ambiguous:boolean;
  note?:string;
  stop?:string;
};

export function nameForms(value:string){
  const text=value.trim();
  if(!text)return [];
  const bare=text.replace(/\s+/gu,'').replace(/^麦当劳/,'').replace(/餐厅$/,'');
  if(!bare)return [];
  const name='麦当劳'+bare;
  return [...new Set([text,name+'餐厅',name,name+'餐厅（仅限内部员工）'])];
}

// This compact index contains only digests. Preserve duplicate names at different
// positions and their precise row numbers, including rows with multiple links.
export function nameIndex(data:Pick<Data,'notices'|'noticeLookup'>){
  const {digests,multi,notes,stops}=data.noticeLookup;
  const ambiguous=new Set(multi);
  const raw=atob(digests);
  const result=new Map<string,NoticeHit[]>();
  let k=0;
  for(const [city,n,pages,,url] of data.notices){
    if(Math.ceil(n/10)!==pages)throw Error('Wrong page count for '+city);
    for(let i=0;i<n;i++,k++){
      const name=raw.slice(32*k,32*k+32);
      const page=1+Math.floor(i/10);
      const list=result.get(name)??[];
      list.push({city,page,row:1+i%10,url:page===1?url:url+'&page='+page,
        ambiguous:ambiguous.has(k),note:notes[k],stop:stops[k]});
      result.set(name,list);
    }
  }
  if(k*32!==raw.length)throw Error('Incorrect notice index length');
  return result;
}

export async function findNotice(index:ReturnType<typeof nameIndex>,query:string){
  const encoder=new TextEncoder();
  const matches=await Promise.all(nameForms(query).map(async name=>{
    const key=await crypto.subtle.digest('SHA-256',encoder.encode(name));
    return (index.get(String.fromCharCode(...new Uint8Array(key)))??[]).map(hit=>({...hit,name}));
  }));
  return matches.flat();
}
