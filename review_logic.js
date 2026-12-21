// Pure functions shared between the offline page and the optional Node unit test.
function reviewCSV(data,confirmed,elapsed,skipped){
  const fields='rank,row,col,draft_x,draft_y,draft_z,x,y,z,offset_vox,review_ms,state';
  const rows=data.map((a,i)=>{
    const d=confirmed[i];
    const xyz=d===null?['','','']:a.p.map((v,j)=>(v+a.n[j]*d).toFixed(6));
    return [i+1,a.i,a.j,...a.p,...xyz,d??'',elapsed[i],d!==null?'confirmed':skipped[i]?'skipped':'unreviewed'].join(',');
  });
  return [fields,...rows].join('\n')+'\n';
}
function offsetAt(y,height){return Math.round(Math.max(-15,Math.min(15,(y/height-.5)*30.25)))}
if(typeof module!=='undefined') module.exports={reviewCSV,offsetAt};
