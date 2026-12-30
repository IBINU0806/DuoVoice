'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {reviewFlags}=require('../web/protocol');
function parseCsv(text){
  return text.replace(/^\uFEFF/,'').trim().split(/\r?\n/).map(line=>{
    const cells=[];let cell='',quoted=false;
    for(let i=0;i<line.length;i++){
      const ch=line[i];
      if(ch==='"'&&quoted&&line[i+1]==='"'){cell+='"';i++}
      else if(ch==='"')quoted=!quoted;
      else if(ch===','&&!quoted){cells.push(cell);cell=''}
      else cell+=ch;
    }
    cells.push(cell);return cells;
  });
}
const table=parseCsv(fs.readFileSync(path.join(__dirname,'../data/g4-cases.csv'),'utf8'));
const [header,...rows]=table;
const langs=['vi','en','ko','zh'];
assert.deepEqual(header,['id','category',...langs]);
assert(rows.length>=12);
const cases=rows.map(row=>Object.fromEntries(header.map((key,i)=>[key,row[i]])));
// Corrected Korean duration matching leaves no polarity false positives.
const expectedNegationExceptions=[];
const negationExceptions=[];
let directions=0;
for(const c of cases){
  assert(c.id&&c.category,`missing metadata: ${JSON.stringify(c)}`);
  for(const lang of langs)assert(c[lang],`${c.id} missing ${lang}`);
  for(const src of langs)for(const dst of langs){
    if(src===dst)continue;
    const flags=reviewFlags(c[src],src,c[dst],dst);
    if(flags.includes('negation'))negationExceptions.push(`${c.id} ${src}->${dst}`);
    const withDigits=reviewFlags(c[src],src,`${c[dst]} 9186`,dst);
    assert(withDigits.includes('number'),`${c.id} ${src}->${dst}: appended 9186 was not flagged`);
    directions++;
  }
}
assert.deepEqual(negationExceptions,expectedNegationExceptions,'unexpected negation flag on a matched example');
assert.equal(directions,cases.length*12);
const numberMutation=reviewFlags('Move 12 pieces to table 4.','en','Move 12 pieces to table 5.','en');
assert(numberMutation.includes('number'),'number change should be flagged');
const negationMutation=reviewFlags('Do not move tray 8.','en','Move tray 8.','en');
assert(negationMutation.includes('negation'),'negation loss should be flagged');
assert.deepEqual(reviewFlags('Do not move tray 8.','en','Move tray 9.','en'),['number','negation']);
console.log(`PASS G4 ${cases.length} cases, ${directions} directions, extra-digit guard and number/negation mutations`);
