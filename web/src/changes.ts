import switches from '../../solver/switch/summary.json';

export {switches};

export function floorCm(count:number) {
  if(!Number.isInteger(count) || count<1 || count>switches.count_upper)throw Error('Invalid switch count');
  let bound = count===1 ? switches.one_switch_lower_cm : 0;
  for(const {lower_cm,penalty_cm} of switches.lines){
    bound=Math.max(bound,lower_cm-penalty_cm*count);
  }
  return bound;
}

// Preserve integer breakpoints of the maximum of the bounds, including the isolated value at one.
// A straight line between two adjacent integer counts is only a visual guide.
export function envelope(){
  const points:[number,number][]=[];
  let previous=0, step=0;
  for(let i=1;i<=switches.count_upper;i++){
    const bound=floorCm(i);
    if(i>3&&bound-previous===step)points.pop();
    points.push([i,bound]);
    step=bound-previous;
    previous=bound;
  }
  return points;
}
