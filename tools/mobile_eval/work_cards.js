'use strict';
// Print one bilingual review row per template and direction. Use stdout only.
const {languages,patterns,fields,render,translate}=require('../../mobile/web/work');
const assert=require('node:assert/strict');
const csv=values=>values.map(s=>'"'+String(s).replaceAll('"','""')+'"').join(',');
const rows=[csv(['id','src','dst','title','field_1','field_2','source','translation','reviewer_code','meaning','note'])];
for(const [key,p] of Object.entries(patterns)){
 for(const [i,src] of languages.entries()){
  const source=render(key,src,'003','17');
  for(const dst of languages){
   if(src===dst)continue;
   const translation=translate(source,src,dst);
   assert.equal(translation,render(key,dst,'003','17'));
   rows.push(csv([key,src,dst,p.title[i],fields[p.fields[0]][i],
    p.fields[1]?fields[p.fields[1]][i]:'',source,translation,'','','']));
  }
 }
}
process.stdout.write('\uFEFF'+rows.join('\r\n')+'\r\n');
