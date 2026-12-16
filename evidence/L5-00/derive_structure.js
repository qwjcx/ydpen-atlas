
// Structural marker stats across 38 installed apps. Usage: node derive_structure.js <extracted_app_bins_dir>
const fs=require('fs'),path=require('path');
const TMP=process.argv[2]; if(!TMP||!fs.existsSync(TMP)){console.error('usage: node derive_structure.js <extracted_app_bins_dir>');process.exit(2);}
function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;}return [v,i];}
function atoms(p){const d=fs.readFileSync(p);let i=0,r=leb(d,i);r=leb(d,r[1]);const cnt=r[0];i=r[1];const o=[];for(let k=0;k<cnt;k++){r=leb(d,i);const h=r[0];i=r[1];const ln=h>>1,w=h&1;if(w){o.push(d.slice(i,i+2*ln).toString('utf16le'));i+=2*ln;}else{o.push(d.toString('utf8',i,i+ln));i+=ln;}}return o;}
function walkBins(dir){const acc=[];(function w(d,rel){for(const f of fs.readdirSync(d)){const p=path.join(d,f);const r=rel?rel+'/'+f:f;const st=fs.statSync(p);if(st.isDirectory()){if(['libs','images','assets'].includes(f))continue;w(p,r);}else if(f.endsWith('.js.bin'))acc.push(r);}})(dir,'');return acc.sort();}
const st={apps:0,appsTheme:0,themeAtomCount:0,appsMulti:0,appsVue:0,vueAtomsTotal:0,appsFile:0,modulesWithFileAtom:0,appsOnError:[],appsRenderStatic:0,appsWebpack:0,appsRequire:0,appsImport:0}; const themeAtoms=new Set();
for(const appid of fs.readdirSync(TMP).sort()){const ad=path.join(TMP,appid);if(!fs.statSync(ad).isDirectory())continue;const v=fs.readdirSync(ad).find(x=>fs.existsSync(path.join(ad,x,'manifest.json')));if(!v)continue;const dir=path.join(ad,v);const bins=walkBins(dir);st.apps++;
 let theme=false,multi=false,vue=false,file=false,rs=false,wp=false,req=false,imp=false,err=false,vueN=0;
 for(const b of bins){const arr=atoms(path.join(dir,b));
  for(const a of arr){ if(a.startsWith('theme-')){theme=true;themeAtoms.add(a);} if(a==='multi-instance')multi=true; if(/\.vue$/.test(a)){vue=true;vueN++;} if(a==='__file'){file=true;st.modulesWithFileAtom++;} if(a==='webpackJsonp'||a==='__webpack_require__'||a==='webpackChunk')wp=true; if(a==='require')req=true; if(a==='import')imp=true; if(a==='onError')err=true; }
  if(arr.includes('render')&&arr.includes('staticRenderFns'))rs=true;
 }
 if(vue)st.vueAtomsTotal+=vueN;
 if(theme)st.appsTheme++; if(multi)st.appsMulti++; if(vue)st.appsVue++; if(file)st.appsFile++; if(rs)st.appsRenderStatic++; if(wp)st.appsWebpack++; if(req)st.appsRequire++; if(imp)st.appsImport++; if(err)st.appsOnError.push(appid+':'+vueN);
}
st.themeAtomCount=themeAtoms.size;
fs.writeFileSync(path.join(__dirname,'structure_summary.json'),JSON.stringify({...st,theme_atoms:[...themeAtoms].sort()},null,1));
console.log(JSON.stringify(st));
