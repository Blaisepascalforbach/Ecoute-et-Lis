const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(__dirname+'/index.html','utf8');const js=html.slice(html.indexOf('function contextTokens('),html.indexOf('async function showTranslation('));
const sent='Lina lit la consigne et souligne les mots importants.';const words=[...sent.matchAll(/\S+/g)].map(m=>({el:{classList:{contains:x=>x==='word'}},start:m.index,end:m.index+m[0].length}));
const box={sentences:[{text:sent,words}],norm:t=>t.trim().replace(/^[\p{P}\p{S}]+|[\p{P}\p{S}]+$/gu,'')};vm.createContext(box);vm.runInContext(js,box);
const ctx=box.wordContext(words[1].el,0);assert.equal(ctx.plain,sent);assert.equal(ctx.marked,'Lina [lit] la consigne et souligne les mots importants.');
const plain='Lina reads the instruction and underscores the important words.';
assert.equal(box.markedEquivalent(plain,'Lina [reads] the instruction and underscores the important words.'),'reads');
assert.equal(box.markedEquivalent(plain,'Lina [bed] the instruction and underscores the important words.'),null);
assert.equal(box.markedEquivalent(plain,plain),null);
assert.equal(box.markedEquivalent('He reads and reads.','He [reads] and reads.'),null);
assert.equal(box.markedEquivalent('She enters the classroom.','She [enters] the classroom.'),'enters');
assert.equal(box.markedEquivalent('يقرا الطالب النص','[يقرا] الطالب النص'),'يقرا');
assert.equal(box.markedEquivalent('He has a bed and reads.','He has a [bed] and reads.'),'bed'); // consistency is not semantic proof
assert.equal(box.markedEquivalent('She enters the classroom.','She [enters] the room.'),null);
const big=Array(220).fill('mot').join(' ')+' '+sent+' '+Array(250).fill('texte').join(' ');const bw=[...big.matchAll(/\S+/g)].map(m=>({el:{classList:{contains:x=>x==='word'}},start:m.index,end:m.index+m[0].length}));box.sentences=[{text:big,words:bw}];const c=box.wordContext(bw[221].el,0);assert(c.plain.length<=920&&c.marked.includes('[lit]'));
console.log('Context, markers, ambiguous or inconsistent translations, long passages: OK');
