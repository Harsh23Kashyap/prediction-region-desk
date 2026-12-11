export function merge(regions) {
  const result=[];
  for(const [low,high] of [...regions].sort((a,b)=>a[0]-b[0]||a[1]-b[1])) {
    if(!Number.isFinite(low)||!Number.isFinite(high)||low>high) throw new Error('Use finite bounds with lower ≤ upper.');
    if(result.length&&low<=result.at(-1)[1]) result.at(-1)[1]=Math.max(result.at(-1)[1],high);
    else result.push([low,high]);
  }
  return result;
}
function ratio(value) {
  if(!Number.isFinite(value)||value<0||value>1) throw new Error('Probabilities must lie between zero and one.');
  if(value===0) return [0n,1n];
  const view=new DataView(new ArrayBuffer(8));view.setFloat64(0,value,false);
  const bits=view.getBigUint64(0,false),exponent=Number((bits>>52n)&2047n);
  const mantissa=(bits&((1n<<52n)-1n))+(exponent?1n<<52n:0n);
  const power=(exponent?exponent-1023:-1022)-52;
  return power>=0?[mantissa<<BigInt(power),1n]:[mantissa,1n<<BigInt(-power)];
}
function weights(intervals,target) {
  const parts=intervals.map(row=>ratio(row.p)),[tn,td]=ratio(target);
  const scale=parts.reduce((value,[,den])=>den>value?den:value,td);
  return {values:parts.map(([num,den])=>num*(scale/den)),threshold:tn*(scale/td)};
}
export function levelSet(intervals,target=.9) {
  if(!(target>0&&target<=1)) throw new Error('Use a positive target mass no greater than one.');
  const {values,threshold}=weights(intervals,target),events=new Map();
  intervals.forEach((row,i)=>{
    if(!Number.isFinite(row.lo)||!Number.isFinite(row.hi)||row.lo>row.hi)throw new Error('Use finite bounds with lower ≤ upper.');
    if(!events.has(row.lo))events.set(row.lo,[0n,0n]);
    if(!events.has(row.hi))events.set(row.hi,[0n,0n]);
    events.get(row.lo)[0]+=values[i];events.get(row.hi)[1]+=values[i];
  });
  const points=[...events.keys()].sort((a,b)=>a-b),pieces=[];let active=0n;
  points.forEach((point,i)=>{
    const [enter,leave]=events.get(point),atPoint=active+enter;
    if(atPoint>=threshold)pieces.push([point,point]);
    active=atPoint-leave;
    if(i+1<points.length&&active>=threshold)pieces.push([point,points[i+1]]);
  });
  return merge(pieces);
}
export function descendingUnion(intervals,target=.9) {
  const rows=[...intervals].sort((a,b)=>b.p-a.p||a.state-b.state),{values,threshold}=weights(rows,target);
  let total=0n;const selected=[];
  rows.forEach((row,i)=>{if(total<threshold){selected.push([row.lo,row.hi]);total+=values[i];}});
  return merge(selected);
}
export const measure=regions=>regions.reduce((sum,[low,high])=>sum+high-low,0);
export const contains=(regions,value)=>regions.some(([low,high])=>low<=value&&value<=high);
