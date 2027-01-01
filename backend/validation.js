export function validate(tool, raw) {
 const result={};
 if (!raw || typeof raw!=='object' || Array.isArray(raw)) throw Error('Invalid parameters');
 for(const f of tool.fields){
  const v=raw[f.id]??f.default;
  if(f.type==='number'){if(typeof v!=='number'||!Number.isFinite(v)||v<f.min||v>f.max) throw Error('Invalid '+f.label);}
  else if(f.type==='select'){if(!f.options.includes(v))throw Error('Invalid '+f.label);}
  else if(f.type==='checkbox'){if(typeof v!=='boolean')throw Error('Invalid '+f.label);}
  else if(f.type==='video'){if(typeof v!=='string'||!/^[a-f0-9]{24}$/.test(v))throw Error('Select '+f.label);}
  else if(typeof v!=='string'||v.length>2000)throw Error('Invalid '+f.label);
  result[f.id]=v;
 }
 return result;
}
