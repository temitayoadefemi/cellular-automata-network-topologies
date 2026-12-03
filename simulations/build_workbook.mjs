// Optional companion builder: requires the Codex bundled @oai/artifact-tool.
import fs from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const data=JSON.parse(await fs.readFile(new URL('../data/workbook-data.json',import.meta.url),'utf8'));
const wb=Workbook.create();
const note=wb.worksheets.add('Read me');
note.showGridLines=false;
note.getRangeByIndexes(0,0,data.notes.length,2).values=data.notes;
note.getRange(`A1:B${data.notes.length}`).format.font={name:'Arial',size:11,color:'#20252A'};
note.getRange(`A1:A${data.notes.length}`).format.columnWidth=27;
note.getRange(`B1:B${data.notes.length}`).format.columnWidth=108;
note.getRange(`A1:B${data.notes.length}`).format.wrapText=true;
note.getRange(`A1:B${data.notes.length}`).format.rowHeight=45;
note.getRange(`A1:A${data.notes.length}`).format.font.bold=true;
note.getRange('A1:B1').format.font.size=14;
note.getRange('A1:B1').format.rowHeight=32;
const counts={};
for (const entry of data.sheets){
  const sh=wb.worksheets.add(entry.name);
  sh.showGridLines=false;
  const n=entry.rows.length,m=entry.header.length;
  sh.getRangeByIndexes(0,0,n+1,m).values=[entry.header,...entry.rows];
  const all=sh.getRangeByIndexes(0,0,n+1,m);
  all.format.font={name:'Arial',size:10,color:'#20252A'};
  all.format.columnWidth=20;
  all.format.rowHeight=18;
  sh.getRangeByIndexes(1,0,n,m).setNumberFormat('0.0000');
  sh.getRangeByIndexes(0,0,1,m).format={fill:'#24475C',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:43};
  sh.freezePanes.freezeRows(1);
  for(let c=0;c<m;c++){
    const vals=entry.rows.map(r=>r[c]).filter(v=>v!==null);
    const column=sh.getRangeByIndexes(1,c,n,1);
    if(vals.every(v=>typeof v==='number'&&Number.isInteger(v)))column.setNumberFormat('0');
    if(vals.some(v=>typeof v==='string')){
      column.format.horizontalAlignment=['policy','condition','order','comparison','implementation'].includes(entry.header[c])?'center':'left';
      if(entry.name==='Summary' && (c===1||c===2)){
        sh.getRangeByIndexes(0,c,n+1,1).format.columnWidth=c===1?48:28;
      }
    }else column.format.horizontalAlignment='right';
  }
  counts[entry.name]=n;
}
await fs.mkdir(new URL('../qa/workbook/',import.meta.url),{recursive:true});
const renderNames=process.argv.includes('--last-polish')?['Timing','Paired effects']:(process.argv.includes('--polish')?['Static runs','Queue runs','Failure runs','Phase order']:['Read me',...data.sheets.map(s=>s.name)]);
for(const sh of renderNames){
  const isNotes=sh==='Read me';
  const preview=await wb.render({sheetName:sh,range:isNotes?'A1:B8':'A1:F12',scale:1.5,format:'png'});
  await fs.writeFile(new URL(`../qa/workbook/${sh.replaceAll(' ','_')}.png`,import.meta.url),new Uint8Array(await preview.arrayBuffer()));
}
const check=await wb.inspect({kind:'table',range:"'Queue runs'!A1:H5",include:'values',tableMaxRows:5,tableMaxCols:8});
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'Final error scan'});
console.log(JSON.stringify({rows:counts,check:check.ndjson,errors:errors.ndjson}));
const xlsx=await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(fileURLToPath(new URL('../data/simulation-data.xlsx',import.meta.url)));
console.log('Exported simulation-data.xlsx');
