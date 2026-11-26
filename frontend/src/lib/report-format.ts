type Block = {kind:"paragraph"|"bullets"|"steps"; lines:string[]};
type Section = {title:string; blocks:Block[]};

export function formatReport(text:string):Section[] {
  const sections:Section[]=[];
  let current:Section={title:"",blocks:[]};
  let separate=true;
  for(const raw of text.split(/\r?\n/)){
    const line=raw.trim();
    if(!line){separate=true;continue;}
    const heading=line.match(/^#{1,6}\s+(.+?)\s*#*$/)
      || line.match(/^\*\*(.{1,90}?)\*\*:?$/)
      || line.match(/^([A-Za-z][^.!?:]{1,65}):$/);
    if(heading){
      if(current.blocks.length||current.title)sections.push(current);
      current={title:heading[1].replace(/\*\*/g,"").replace(/:$/,""),blocks:[]};
      separate=true;
      continue;
    }
    const bullet=line.match(/^[-*•]\s+(.+)/);
    const step=line.match(/^(\d+[.)]\s+.+)/);
    const kind=bullet?"bullets":step?"steps":"paragraph";
    const value=bullet?bullet[1]:line;
    const previous=current.blocks.at(-1);
    if(previous?.kind===kind && (!separate||kind!=="paragraph"))previous.lines.push(value);
    else current.blocks.push({kind,lines:[value]});
    separate=false;
  }
  if(current.blocks.length||current.title)sections.push(current);
  return sections;
}
