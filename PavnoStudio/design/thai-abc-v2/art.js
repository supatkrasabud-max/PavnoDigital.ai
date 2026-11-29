/* ภาพประกอบ 44 คำ ก-ฮ (PAVNO Art v2) · วาดเองทั้งหมด
   แต่ละภาพอยู่ในผืน 200×200 ใช้คลาสสีแบบเดียวกับสมุดระบายสี (.o = มีเส้นขอบ, .d = เส้นบาง, .l = เส้นหนาไม่มีสีพื้น)
   ART[key](color) คืนค่า <svg> */
(function(){
const O=(cls,d)=>`<path class="o ${cls}" d="${d}"/>`;
const C=(cls,cx,cy,r)=>`<circle class="o ${cls}" cx="${cx}" cy="${cy}" r="${r}"/>`;
const E=(cls,cx,cy,rx,ry,rot=0)=>`<ellipse class="o ${cls}" cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}"${rot?` transform="rotate(${rot} ${cx} ${cy})"`:''}/>`;
const D=d=>`<path class="d" d="${d}"/>`;
const L=d=>`<path class="l" d="${d}"/>`;
const eyes=(x1,x2,y,r=5)=>`<circle class="eye" cx="${x1}" cy="${y}" r="${r}"/><circle class="hi" cx="${x1-1.6}" cy="${y-1.8}" r="${r*.38}"/><circle class="eye" cx="${x2}" cy="${y}" r="${r}"/><circle class="hi" cx="${x2-1.6}" cy="${y-1.8}" r="${r*.38}"/>`;
const blush=(x1,x2,y)=>`<ellipse class="blush" cx="${x1}" cy="${y}" rx="7" ry="4"/><ellipse class="blush" cx="${x2}" cy="${y}" rx="7" ry="4"/>`;
const smile=(x,y,w=8)=>D(`M${x-w} ${y}q${w} ${w} ${w*2} 0`);
const face=(x,y,s=1)=>eyes(x-14*s,x+14*s,y,5*s)+blush(x-24*s,x+24*s,y+10*s)+smile(x,y+8*s,6*s);
const spark=(x,y,s=1)=>`<path class="d" style="stroke:#f4b860" d="M${x} ${y-8*s}v${16*s}M${x-8*s} ${y}h${16*s}"/>`;
const mascot=id=>c=>{const m=(window.MASCOTS||{})[id];if(!m)return'';return (c?m.color:m.line).replace(/#4a3340/g,'#2b2b2b').replace(/^<svg[^>]*>/,'').replace(/<\/svg>\s*$/,'').replace(/^/,'<g transform="translate(0 0) scale(.5)">')+'</g>'};

/* คนแบบตัวเล็กหัวโต */
function person(o){
  const skin=o.skin||'skin', top=o.top||'shirt1';
  let s='';
  if(o.hair==='long') s+=O(o.hairC||'hair',`M62 74Q60 30 100 30Q140 30 138 74V128Q120 122 120 100H80Q80 122 62 128Z`);
  // ตัว
  if(o.robe) s+=O(top,`M66 176Q64 120 100 106Q136 120 134 176Z`)+D('M100 108Q84 140 74 176');
  else if(o.dress) s+=O(top,`M70 176 84 108H116L130 176Z`);
  else { s+=O(o.pants||'pants',`M80 150H120V178H104V160H96V178H80Z`)+O(top,`M74 152Q72 110 100 106Q128 110 126 152Z`); }
  // แขน
  if(o.salute) s+=O(skin,`M120 116Q140 96 132 78`)+C(skin,130,76,8);
  else if(o.wave) s+=O(top,`M124 118Q146 104 146 84`)+C(skin,146,80,9);
  else s+=O(top,`M124 118Q138 130 136 146`)+C(skin,136,148,8);
  s+=O(top,`M76 118Q62 130 64 146`)+C(skin,64,148,8);
  // หัว
  s+=C(skin,100,72,36);
  if(o.hair==='short') s+=O(o.hairC||'hair',`M64 70Q62 34 100 34Q138 34 136 70Q120 56 100 60Q86 50 64 70Z`);
  if(o.hair==='long') s+=O(o.hairC||'hair',`M64 66Q66 36 100 36Q134 36 136 66Q118 50 100 54Q82 50 64 66Z`);
  if(o.hair==='bald') s+=D('M78 52q10-10 22-12');
  s+=face(100,74,1);
  if(o.beard) s+=O('beard',`M74 86Q78 132 100 136Q122 132 126 86Q112 96 100 94Q88 96 74 86Z`)+smile(100,92,6);
  if(o.hat==='helmet') s+=O('army',`M62 64Q62 30 100 30Q138 30 138 64Z`)+O('army',`M56 62H144V70H56Z`)+C('star',100,46,6);
  if(o.hat==='crown') s+=O('gold',`M74 42 70 12 86 26 100 4 114 26 130 12 126 42Z`)+C('gem',100,32,5);
  if(o.hat==='tall') s+=O('gold',`M76 44Q80 30 88 26L100-6L112 26Q120 30 124 44Z`)+D('M84 36h32M90 24h20')+C('gem',100,38,4);
  if(o.hat==='hermit') s+=O('tiger',`M70 46Q76 14 100 8Q124 14 130 46Z`)+D('M86 22l6 10M110 18l-4 12M100 30v10');
  if(o.fangs) s+=`<path class="o tooth" d="M90 86l3 8 3-8ZM104 86l3 8 3-8Z" style="stroke-width:2.5px"/>`;
  if(o.cane) s+=L('M150 100V180')+L('M150 100q0-12 12-10');
  if(o.ball) s+=C('ball',150,160,16)+D('M136 156q14 6 28 0M150 144q-6 16 2 32');
  if(o.garland) s+=D('M80 110q20 20 40 0')+C('pet1',86,118,4)+C('pet1',100,124,4)+C('pet1',114,118,4);
  return s;
}

const A={
 kai:c=>O('white',`M58 120Q52 84 82 78L96 62Q100 44 118 44Q140 46 140 70Q140 84 130 92Q150 112 134 146Q110 170 76 160Q54 150 58 120Z`)
   +O('red',`M108 46Q104 30 116 32Q118 22 128 28Q138 26 134 42Z`)+O('beak',`M140 64 156 70 140 76Z`)+O('red',`M138 80Q142 94 132 94Q128 86 134 80Z`)
   +O('brown',`M62 112Q36 94 40 72Q54 88 66 92Q54 70 62 56Q72 80 82 84Z`)+D('M88 120q16 14 34 0')+`<circle class="eye" cx="124" cy="62" r="5"/><circle class="hi" cx="122.4" cy="60.2" r="1.9"/>`+`<ellipse class="blush" cx="126" cy="76" rx="6" ry="3.5"/>`
   +L('M88 160v18M106 160v18')+L('M80 178h16M98 178h16'),
 khai:c=>`<g transform="translate(-50 10)">`+O('nest',`M60 148Q150 196 240 148Q236 182 150 188Q64 182 60 148Z`)+E('egg1',112,126,26,34,-12)+`<g class="spot"><circle cx="102" cy="112" r="5"/><circle cx="120" cy="128" r="6"/></g>`+E('egg2',190,126,26,34,12)+D('M166 120l10-8 10 8 10-8 10 8')
   +C('chick',150,96,30)+O('chick','M146 66q-2-14 8-16q-2 8 4 14')+eyes(140,160,94,4.5)+O('beak','M144 104h12l-6 8Z')+O('egg3','M116 120l10-10 10 10 8-10 8 10 8-10 10 10 10-10 8 10Q186 170 150 174Q114 170 116 120Z')+D('M76 166q20 8 40 4M184 168q22 0 40-8')+`</g>`,
 khuat:c=>O('glass','M80 70V48H120V70Q140 82 140 104V170Q140 182 128 182H72Q60 182 60 170V104Q60 82 80 70Z')+O('water','M62 118H138V170Q138 180 128 180H72Q62 180 62 170Z')+O('cap','M76 30H124V50H76Z')+D('M84 30v20M100 30v20M116 30v20')
   +O('label','M68 132H132V162H68Z')+O('heart','M100 156C88 148 86 140 92 136S100 138 100 142C100 138 104 132 110 136S112 148 100 156Z')+D('M72 84q-6 14-6 30'),
 khwai:c=>O('horn','M54 64Q20 56 22 26Q34 44 60 48Z')+O('horn','M146 64Q180 56 178 26Q166 44 140 48Z')+E('gray',48,82,18,10,-20)+E('gray',152,82,18,10,20)
   +O('gray','M60 70Q60 40 100 40Q140 40 140 70Q146 120 120 150H80Q54 120 60 70Z')+E('muzzle',100,138,32,24)+`<circle class="eye" cx="88" cy="138" r="4"/><circle class="eye" cx="112" cy="138" r="4"/>`+eyes(80,120,90,6)+blush(70,130,104)+D('M90 150q10 6 20 0'),
 khon:c=>person({hair:'short',top:'shirt2',wave:1}),
 rakhang:c=>O('gold','M100 30Q92 30 92 40H108Q108 30 100 30Z')+O('gold','M60 150Q66 120 64 90Q66 46 100 44Q134 46 136 90Q134 120 140 150Z')+O('gold','M50 150H150V162H50Z')+C('gold2',100,172,12)+D('M74 96q26 12 52 0M70 124q30 12 60 0')+spark(36,70)+spark(164,70)+spark(170,120,.7)+D('M30 110q-8 10 0 20M170 150q8 10 0 20'),
 ngu:c=>`<path d="M40 150Q40 110 80 116T120 100Q130 70 100 60" fill="none" stroke="#2b2b2b" stroke-width="34" stroke-linecap="round"/><path class="snake" d="M40 150Q40 110 80 116T120 100Q130 70 100 60" fill="none" stroke-width="22" stroke-linecap="round" style="stroke:var(--snake,#fff)"/>`
   +E('snake2',112,52,30,22)+eyes(102,124,48,5)+blush(96,132,58)+O('red','M84 58 70 62 64 56M70 62l-6 8')+D('M110 60q4 4 8 0')+`<g class="spot2"><circle cx="58" cy="128" r="5"/><circle cx="90" cy="114" r="5"/><circle cx="118" cy="92" r="4"/></g>`,
 jan:c=>E('plate',100,118,76,40)+E('plate2',100,112,54,26)+O('white','M70 110Q66 92 86 92Q96 80 112 90Q132 88 130 108Q130 124 100 122Q72 124 70 110Z')+C('yolk',100,104,13)+D('M94 98q4-3 8-2')+L('M168 70v70M160 70v20q8 6 16 0V70'),
 ching:c=>L('M70 44Q100 20 130 44')+O('gold','M40 100Q44 68 72 66Q100 68 104 100Z')+O('gold','M96 100Q100 68 128 66Q156 68 160 100Z')+C('gold2',72,62,6)+C('gold2',128,62,6)+O('gold','M36 100H108V108H36Z')+O('gold','M92 100H164V108H92Z')+spark(48,136)+spark(150,140)+D('M84 130q16 12 32 0'),
 chang:mascot('elephant'),
 so:c=>[[40,90],[78,110],[116,90],[154,110]].map(([x,y],i)=>`<rect class="o metal" x="${x-24}" y="${y-14}" width="48" height="28" rx="14" transform="rotate(${i%2?20:-20} ${x} ${y})"/><rect class="o white" x="${x-12}" y="${y-5}" width="24" height="10" rx="5" transform="rotate(${i%2?20:-20} ${x} ${y})"/>`).join(''),
 choe:c=>O('trunk','M86 182 90 110H110L114 182Z')+D('M98 150l-12-12M102 126l10-10')+`<g class="o canopy"><circle cx="64" cy="86" r="34"/><circle cx="136" cy="86" r="34"/><circle cx="100" cy="56" r="40"/><circle cx="100" cy="100" r="32"/></g>`+C('red',72,96,6)+C('red',128,70,6)+C('red',110,104,6)+D('M80 60q8-8 16-6'),
 ying:c=>person({hair:'long',dress:1,top:'dress',wave:1}),
 chada:c=>O('gold','M54 176H146V160H54Z')+O('gold','M60 160 66 120H134L140 160Z')+O('gold','M70 120 76 88H124L130 120Z')+O('gold','M80 88 88 58H112L120 88Z')+O('gold','M90 58 100 10 110 58Z')
   +C('gem',100,140,7)+C('gem2',80,140,5)+C('gem2',120,140,5)+C('gem',100,104,6)+C('gem2',100,74,5)+D('M60 168h80M70 128h60M80 96h40')+spark(40,60)+spark(160,80),
 patak:c=>`<g transform="rotate(-30 100 100)">`+O('wood','M94 60H106V190H94Z')+D('M94 100h12M94 140h12')+O('metal','M90 60H110V48H90Z')+O('metal','M92 48 100 8 108 48Z')+O('metal','M108 54Q130 54 128 76Q126 88 116 86Q122 70 108 66Z')+`</g>`+spark(40,40)+spark(160,150,.8),
 than:c=>O('gold','M40 176H160V162H40Z')+O('gold2','M50 162 58 140H142L150 162Z')+O('gold','M64 140V120H136V140Z')+O('gold2','M56 120 64 104H136L144 120Z')+D('M80 120v20M100 120v20M120 120v20')
   +O('lotus','M70 104Q66 70 100 60Q134 70 130 104Z')+D('M100 62v42M84 70q4 18 6 34M116 70q-4 18-6 34'),
 montho:c=>person({hair:'long',hairC:'hair',dress:1,top:'green',hat:'tall',garland:1}),
 phuthao:c=>person({hair:'bald',beard:1,top:'shirt3',cane:1}),
 nen:c=>person({hair:'bald',robe:1,top:'robe'}),
 dek:c=>person({hair:'short',top:'shirt1',ball:1}),
 tao:mascot('turtle'),
 thung:c=>O('bag','M50 80H150L158 176H42Z')+L('M74 80V66Q74 40 100 40Q126 40 126 66V80')+O('heart','M100 146C76 130 72 114 84 106S100 110 100 118C100 110 106 100 118 106S124 130 100 146Z')+D('M50 92h100'),
 thahan:c=>person({hair:'none',hat:'helmet',top:'army',pants:'army',salute:1}),
 thong:c=>L('M50 20V184')+C('gold',50,18,7)+`<g class="o"><path class="flagr" d="M54 30H164V44H54Z"/><path class="white" d="M54 44H164V58H54Z"/><path class="flagb" d="M54 58H164V86H54Z"/><path class="white" d="M54 86H164V100H54Z"/><path class="flagr" d="M54 100H164V114H54Z"/></g>`+O('grass','M20 184Q60 170 100 178T180 176V196H20Z'),
 nu:c=>O('gray','M140 150Q186 156 170 120')+C('gray',62,62,26)+C('gray',138,62,26)+C('pinkin',62,62,14)+C('pinkin',138,62,14)
   +O('gray','M52 130Q50 76 100 74Q150 76 148 130Q146 170 100 172Q54 170 52 130Z')+eyes(84,116,110,5.5)+blush(74,126,126)+C('pinkin',100,124,6)+D('M70 120l-20-4M70 128l-20 4M130 120l20-4M130 128l20 4'),
 baimai:c=>`<g transform="rotate(-25 100 100)">`+O('leaf','M20 100Q70 30 180 100Q70 170 20 100Z')+D('M26 100H170M70 100l24-26M70 100l24 26M110 100l22-20M110 100l22 20')+`</g>`+O('leaf2','M140 150Q160 130 186 150Q160 170 140 150Z'),
 pla:mascot('fish'),
 phueng:c=>E('wing',84,62,22,30,-25)+E('wing',122,62,22,30,25)+E('bee',100,112,52,40)+D('M82 74v76M112 74v76')+O('bee','M100 76')+C('bee',150,98,24)+eyes(144,158,94,4.5)+blush(138,164,106)+L('M150 74q-4-16 6-24M160 76q6-14 18-14')+O('dark','M48 112 30 106 34 120Z'),
 fa:c=>O('pot','M40 110H160V160Q160 178 142 178H58Q40 178 40 160Z')+O('pot','M28 110H172V122H28Z')+`<g transform="rotate(-12 100 76)">`+O('lid','M40 92Q42 56 100 54Q158 56 160 92Z')+O('lid','M34 92H166V100H34Z')+C('gold',100,46,9)+`</g>`+D('M64 40q-8-12 0-24M140 40q8-12 0-24'),
 phan:c=>O('gold','M60 180H140V168H60Z')+O('gold','M80 168 90 130H110L120 168Z')+O('gold','M30 130H170L160 112H40Z')+D('M50 122h100')
   +`<g class="o flower2"><circle cx="70" cy="96" r="14"/><circle cx="100" cy="86" r="16"/><circle cx="130" cy="96" r="14"/><circle cx="86" cy="104" r="12"/><circle cx="114" cy="104" r="12"/></g>`+O('leaf','M100 70Q90 50 100 40Q110 50 100 70Z'),
 fan:c=>O('tooth','M60 70Q60 30 84 36Q100 42 116 36Q140 30 140 70Q140 100 128 136Q122 158 112 140Q104 116 100 116Q96 116 88 140Q78 158 72 136Q60 100 60 70Z')+face(100,76,.9)+spark(152,40)+spark(46,40,.8)
   +`<g transform="rotate(30 160 130)">`+O('brush','M152 100H168V190H152Z')+O('white','M150 80H170V100H150Z')+D('M154 80v-8M160 80v-8M166 80v-8')+`</g>`,
 samphao:c=>O('water','M10 160q22-10 45 0t45 0 45 0 45 0V196H10Z')+O('wood','M30 130H170L150 164H50Z')+D('M48 144h104')+L('M80 130V40M126 130V56')
   +O('sail','M84 44Q116 60 110 120H84Z')+D('M84 64h28M84 84h28M84 104h26')+O('sail','M130 60Q156 74 152 120H130Z')+D('M130 80h24M130 100h22')+O('flagr','M80 40 64 34 80 28Z'),
 ma:c=>O('brown','M64 170Q54 120 82 104Q78 70 96 46L104 30Q112 42 112 52Q146 60 150 96Q154 120 128 120Q116 118 112 106Q108 140 120 170Z')+O('mane','M100 40Q80 60 82 104Q72 80 76 60Q84 44 100 40Z')+E('muzzle',138,104,16,13)+`<circle class="eye" cx="134" cy="102" r="2.6"/><circle class="eye" cx="144" cy="104" r="2.6"/>`+`<circle class="eye" cx="118" cy="76" r="5"/><circle class="hi" cx="116.4" cy="74.2" r="1.9"/>`+`<ellipse class="blush" cx="122" cy="92" rx="6" ry="3.5"/>`,
 yak:c=>person({hair:'none',skin:'giant',top:'gold2',hat:'tall',fangs:1}),
 ruea:c=>O('water','M10 150q22-10 45 0t45 0 45 0 45 0V196H10Z')+O('wood','M24 120Q100 140 176 120L160 156Q100 168 40 156Z')+D('M34 132Q100 150 166 132')+L('M120 70 80 170')+O('wood','M74 160 70 186 88 184 86 162Z'),
 ling:c=>O('brown','M140 150Q180 140 170 100Q166 90 158 96')+C('skin',50,86,16)+C('skin',150,86,16)+O('brown','M52 100Q48 46 100 44Q152 46 148 100Q150 154 100 156Q50 154 52 100Z')
   +O('skin','M64 108Q60 74 86 80Q100 70 114 80Q140 74 136 108Q134 142 100 144Q66 142 64 108Z')+eyes(86,114,100,5)+blush(76,124,116)+D('M92 124q8 8 16 0')+`<g transform="rotate(30 166 150)">`+O('banana','M150 140Q170 180 196 150Q176 164 160 138Z')+`</g>`,
 waen:c=>`<path d="M100 150A42 42 0 1 1 100.1 150" fill="none" stroke="#2b2b2b" stroke-width="26"/><path class="ring" d="M100 150A42 42 0 1 1 100.1 150" fill="none" stroke-width="14" style="stroke:var(--ringc,#fff)"/>`
   +O('gem3','M74 66 86 44H114L126 66 100 92Z')+D('M74 66h52M86 44 100 66 114 44M100 66v26')+spark(150,40)+spark(44,50,.8)+spark(160,96,.6),
 sala:c=>O('roof','M20 92 100 24 180 92 160 92 100 44 40 92Z')+O('roof','M30 100 100 46 170 100Z')+O('gold','M92 30 100 6 108 30Z')+O('wood','M40 100H160V110H40Z')+O('wood','M50 110H62V160H50ZM94 110H106V160H94ZM138 110H150V160H138Z')
   +O('step','M30 160H170V172H30Z')+O('step','M20 172H180V184H20Z')+D('M24 92 14 84M176 92l10-8'),
 ruesi:c=>person({hair:'none',beard:1,top:'tiger',robe:1,hat:'hermit',cane:1}),
 suea:c=>O('orange','M56 60Q44 30 70 40ZM144 60Q156 30 130 40Z')+O('orange','M44 106Q42 52 100 50Q158 52 156 106Q156 160 100 162Q44 160 44 106Z')+O('white','M70 120Q72 96 100 100Q128 96 130 120Q128 146 100 148Q72 146 70 120Z')
   +D('M100 52v18M86 54l4 14M114 54l-4 14M46 96h16M46 110h14M154 96h-16M156 110h-14')+eyes(82,118,96,5.5)+blush(70,130,112)+O('pinkin','M92 112h16l-8 9Z')+D('M92 128q8 8 16 0'),
 hip:c=>O('wood','M40 92H160V172H40Z')+O('wood','M40 92Q40 50 100 50Q160 50 160 92Z')+O('gold','M40 88H160V100H40Z')+O('gold','M64 52V172H76V52Z')+O('gold','M124 52V172H136V52Z')+O('gold','M88 88H112V120H88Z')+C('dark',100,104,4)+spark(34,40)+spark(168,40,.8),
 chula:c=>L('M100 120Q130 160 110 196')+O('kite','M100 18 118 72 176 72 130 104 148 160 100 126 52 160 70 104 24 72 82 72Z')+D('M100 18V126M24 72 176 72M52 160 130 104M148 160 70 104')+O('flagr','M100 126l-8 20 8-6 8 6Z'),
 ang:c=>O('water','M34 96H166Q166 150 100 156Q34 150 34 96Z')+E('basin',100,96,70,18)+E('water2',100,96,58,12)+O('basin','M70 154H130L124 176H76Z')+`<circle class="o bubble" cx="76" cy="80" r="10"/><circle class="o bubble" cx="96" cy="70" r="7"/><circle class="o bubble" cx="124" cy="78" r="12"/><circle class="o bubble" cx="140" cy="64" r="6"/>`,
 nokhuk:mascot('owl')
};
const WORDS=[
 ['ก','ไก่','gor gai','chicken','kai'],['ข','ไข่','khor khai','egg','khai'],['ฃ','ขวด','khor khuat','bottle','khuat'],['ค','ควาย','khor khwai','buffalo','khwai'],
 ['ฅ','คน','khor khon','person','khon'],['ฆ','ระฆัง','khor ra-khang','bell','rakhang'],['ง','งู','ngor ngu','snake','ngu'],['จ','จาน','jor jan','plate','jan'],
 ['ฉ','ฉิ่ง','chor ching','small cymbals','ching'],['ช','ช้าง','chor chang','elephant','chang'],['ซ','โซ่','sor so','chain','so'],['ฌ','เฌอ','chor choe','tree','choe'],
 ['ญ','หญิง','yor ying','woman','ying'],['ฎ','ชฎา','dor cha-da','headdress','chada'],['ฏ','ปฏัก','tor pa-tak','goad','patak'],['ฐ','ฐาน','thor than','pedestal','than'],
 ['ฑ','มณโฑ','thor mon-tho','queen Montho','montho'],['ฒ','ผู้เฒ่า','thor phu-thao','old man','phuthao'],['ณ','เณร','nor nen','novice monk','nen'],['ด','เด็ก','dor dek','child','dek'],
 ['ต','เต่า','tor tao','turtle','tao'],['ถ','ถุง','thor thung','bag','thung'],['ท','ทหาร','thor tha-han','soldier','thahan'],['ธ','ธง','thor thong','flag','thong'],
 ['น','หนู','nor nu','mouse','nu'],['บ','ใบไม้','bor bai-mai','leaf','baimai'],['ป','ปลา','por pla','fish','pla'],['ผ','ผึ้ง','phor phueng','bee','phueng'],
 ['ฝ','ฝา','for fa','lid','fa'],['พ','พาน','phor phan','offering tray','phan'],['ฟ','ฟัน','for fan','teeth','fan'],['ภ','สำเภา','phor sam-phao','junk ship','samphao'],
 ['ม','ม้า','mor ma','horse','ma'],['ย','ยักษ์','yor yak','giant','yak'],['ร','เรือ','ror ruea','boat','ruea'],['ล','ลิง','lor ling','monkey','ling'],
 ['ว','แหวน','wor waen','ring','waen'],['ศ','ศาลา','sor sa-la','pavilion','sala'],['ษ','ฤๅษี','sor rue-si','hermit','ruesi'],['ส','เสือ','sor suea','tiger','suea'],
 ['ห','หีบ','hor hip','chest','hip'],['ฬ','จุฬา','lor chu-la','star kite','chula'],['อ','อ่าง','or ang','basin','ang'],['ฮ','นกฮูก','hor nok-huk','owl','nokhuk']
];
window.WORDS=WORDS;
window.ART=(key,color)=>`<svg class="art ${color?'color':'line'}" viewBox="0 0 200 200" preserveAspectRatio="xMidYMid meet">${A[key](color)}</svg>`;
})();
