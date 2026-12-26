// The horizontal axis is station order, including the zero-distance departure.
export function columnsFor(width:number){
  return Math.max(1,Math.min(240,Math.floor(width/2.5)));
}

export function histogram(acc:ArrayLike<number>,columns:number):number[]{
  const n=acc.length;
  const count=Math.min(n,Math.max(1,Math.floor(columns)));
  const peaks=Array<number>(count).fill(0);
  for(let i=1;i<n;i++){
    const index=Math.floor(i*count/n);
    peaks[index]=Math.max(peaks[index],acc[i]-acc[i-1]);
  }
  return peaks;
}

// Hover uses the native slider's continuous axis, independent of visual buckets.
export function stopAt(x:number,width:number,count:number){
  if(width<=0||count<2)return 0;
  return Math.round(Math.max(0,Math.min(1,x/width))*(count-1));
}

// Preserve grouping rules when copying a station number, including full-width numerals.
export function stationDigits(raw:string){
  return raw.replace(/[０-９，]/g,c=>String.fromCharCode(c.charCodeAt(0)-0xfee0));
}
export function readStation(raw:string,count:number){
  const s=stationDigits(raw.trim());
  if(!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(s))return null;
  const n=Number(s.replaceAll(',',''));
  return n>=1&&n<=count?n-1:null;
}
