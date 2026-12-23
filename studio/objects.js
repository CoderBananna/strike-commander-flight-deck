// Flight Deck · local object catalogue. The CD archive, models and textures stay on the user's PC.
const word = (a,i=0) => a[i] | a[i+1] << 8;
const signed = (a,i=0) => word(a,i) << 16 >> 16;
const long = (a,i=0) => (word(a,i) | word(a,i+2) << 16) >>> 0;
const ascii = (a,i=0,n=8) => String.fromCharCode(...a.subarray(i,i+n)).split('\0')[0].trim();
const clamp = (x,a,b) => Math.max(a,Math.min(x,b));
const step = (a,size,fn,i=0) => {
  const result=[];
  if (a) for (; i+size<=a.length; i+=size) result.push(fn(i));
  return result;
};

function chunks(bytes) {
  const parts = Object.create(null), forms=[], maps=[], shapes=[];
  function parse(a, depth) {
    if (depth>12) throw Error('Too many nested object groups.');
    for (let i=0;i+8<=a.length;) {
      const name=ascii(a,i,4), size=(a[i+4]<<24 | a[i+5]<<16 | a[i+6]<<8 | a[i+7])>>>0;
      if (i+8+size>a.length+1) break;
      const data=a.subarray(i+8,i+8+size);
      if (name==='FORM') {
        const group=ascii(data,0,4);
        forms.push(group);
        if (group==='TXMS') maps.length=0; // Some archives repeat the texture list inside TRIS.
        parse(data.subarray(4),depth+1);
      } else {
        parts[name]=data;
        if (name==='TXMP' || name==='TXMA') maps.push({data, animated:name==='TXMA'});
        if (name==='SHAP') shapes.push(data);
      }
      i+=8+size+(size&1);
    }
  }
  parse(bytes,0);
  return {parts,forms,maps,shapes};
}

// TRE table entries are relative to the archive, ISO offsets are logical 2 KiB sectors.
async function catalogue(api) {
  const objects=new Map(), palette=[];
  for (const [offset,source] of [[0x53c000,'Strike Commander'],[0x2cd3800,'Tactical Operations']]) {
    const count=long(await api.read(offset,8));
    if (!count || count>4096) throw Error('Unrecognised object archive. Check your CD game data.');
    const table=await api.read(offset+8,count*74), files=[];
    for (let i=0; i+74<=table.length; i+=74) {
      const full=ascii(table,i+1,65).toUpperCase().replaceAll('\\','/');
      const match=full.match(/DATA\/OBJECTS\/([A-Z0-9_-]{1,8})\.(?:IFF|PAK)$/);
      const pal=full.endsWith('DATA/PALETTE/PALETTE.IFF');
      const id=match?.[1];
      if (pal ? palette.length : !id || objects.has(id)) continue;
      const start=offset+long(table,i+66), size=long(table,i+70);
      if (size && size<=1024*1024 && start+size<=offset+0x1800000) files.push({id,start,size,pal});
    }
    files.sort((a,b)=>a.start-b.start);
    for (let i=0; i<files.length;) {
      const start=files[i].start, first=i;
      let end=start;
      while (i<files.length && files[i].start<=end+4096 && (i===first || files[i].start+files[i].size-start<=512*1024)) {
        end=Math.max(end,files[i].start+files[i].size);
        i++;
      }
      const block=await api.read(start,end-start);
      for (const file of files.slice(first,i)) {
        const p=file.start-start, raw=block.subarray(p,p+file.size);
        const fields=chunks(raw);
        if (file.id==='EJECT') {
          const first=long(raw,4)&0xffffff;
          for (let i=4; i<first && first<=4096 && first<=raw.length; i+=4) {
            const start=long(raw,i)&0xffffff, end=i+4<first ? long(raw,i+4)&0xffffff : raw.length;
            if (start>=first && end<=raw.length && end>=start+4) fields.shapes.push(raw.subarray(start,end));
          }
        }
        if (file.pal) {
          const rgb=fields.parts.PALT;
          if (rgb?.length>=772) for (let j=4;j<772;j+=3) {
            palette.push([0,1,2].map(k=>Math.round(clamp(rgb[j+k],0,63)*255/63)));
          }
        } else objects.set(file.id,describe(file.id,source,fields,file.size));
      }
    }
  }
  if (palette.length!==256 || !objects.size) throw Error('Could not locate game objects or their palette.');
  return {objects,palette};
}

// Origin LZ streams: least-significant bit first, codes 256 and 257 reset and finish.
function expand(a,start,size,allowPartial=false) {
  if (!(size>0 && size<=4*1024*1024)) throw Error('Invalid object image size.');
  const out=new Uint8Array(size), parent=new Uint16Array(4096);
  const suffix=new Uint8Array(4096), stack=new Uint8Array(4097);
  let at=start*8, count=0, next=258, bits=9, prev=-1, first=0;
  while (count<size && at+bits<=a.length*8) {
    const pos=at>>3;
    const code=(a[pos] | a[pos+1]<<8 | a[pos+2]<<16) >>> (at&7) & ((1<<bits)-1);
    at+=bits;
    if (code===256) { next=258; bits=9; prev=-1; continue; }
    if (code===257) break;
    if (code>next || (code===next && prev<0)) throw Error('Invalid image code.');
    let n=0, k=code;
    if (code===next) { stack[n++]=first; k=prev; }
    while (k>=258 && n<4096) { stack[n++]=suffix[k]; k=parent[k]; }
    if (k>=256 || count+n>=size) throw Error('Invalid image span.');
    out[count++]=first=k;
    while (n) out[count++]=stack[--n];
    if (prev>=0 && next<4096) {
      parent[next]=prev; suffix[next++]=first;
      if (next===(1<<bits) && bits<12) bits++;
    }
    prev=code;
  }
  if (allowPartial && count<size) return out.subarray(0,count);
  if (count!==size) throw Error('Incomplete object texture.');
  return out;
}

const names={
  'F-16GRAY':'F-16 · Grey','F-16DES':'F-16 · Desert','F-16DESH':'F-16 · Flight data',
  'F-22B':'F-22B','F-117E1':'F-117 · E1','747':'Boeing 747',AWACS:'AWACS',
  C130DES:'C-130 · Desert',C130GRN:'C-130 · Green',LEARJET:'Learjet',MIG21:'MiG-21',
  MIG29:'MiG-29',MIG29GRA:'MiG-29 · Grey',MIRAGE:'Mirage',SU27:'Su-27',TORNCG:'Tornado',
  'TU-20':'Tu-20',YF23:'YF-23',CARRIERW:'Aircraft carrier',DESTROYS:'Destroyer',BOATX:'Boat',
  MOBSAMLN:'Mobile SAM launcher',STASAMLN:'Fixed SAM launcher','40MMAA':'40 mm AA gun',
  'ABRAMS-G':'Abrams',SPARTGUN:'Self-propelled gun',SWINDERJ:'AIM-9J Sidewinder',
  SWINDERM:'AIM-9M Sidewinder',AMRAAM:'AMRAAM',SA2:'SA-2',SA6:'SA-6',MK82:'Mk 82',MK20:'Mk 20',
  'AGM-65D':'AGM-65D Maverick',M261:'M261 rocket',POD:'Rocket pod',TOMAHAWK:'Tomahawk',EJECT:'Ejection sequence',DURANDAL:'Durandal',
  HANGAR3:'Hangar 3',HANGB22:'Hangar B',SPHINX55:'Sphinx',PYRAMID4:'Pyramid',
  RADARSIT:'Radar site',RDRSTL2:'Radar station',OILTANKR:'Oil tank',JEEP:'Jeep',TRUCK:'Truck',
  'F16-CKPT':'F-16 cockpit','F22-CKPT':'F-22 cockpit',F22BCKPT:'F-22B cockpit',
  CHAFF:'Chaff',FLARE:'Flare',CHUTE:'Parachute',EJECSEAT:'Ejection seat'
};
const types={
  JETP:'Aircraft',GRND:'Vehicles',SWPN:'Ships & defences',ORNT:'Structures',XMIT:'Structures',
  SMKG:'Wrecks',MISS:'Weapons',BOMB:'Weapons',DURD:'Weapons',PODR:'Weapons',
  DEBR:'Effects',EXPL:'Effects',DECY:'Effects',AFTB:'Effects',CKPT:'Cockpits',
  OMOB:'Equipment',EJEC:'Equipment',WEAP:'Loadouts',TRCR:'Ammunition'
};
const structures={BARN:'Barn',BRIG:'Bridge',BLDG:'Building',BUILD:'Building',CAS:'Castle',CHURCH:'Church',
  DOME:'Dome',DRUM:'Drums',EAST:'Eastern building',FAC:'Factory',FHOUS:'Farmhouse',FORT:'Fort',
  HANG:'Hangar',HUT:'Hut',MIL:'Military building',NUC:'Nuclear plant',OFF:'Office',OIL:'Oil facility',
  PBLDG:'Building',REF:'Refinery',SILO:'Silo',TOWER:'Tower'};
function describe(id,source,fields,size) {
  const {forms,parts:p,shapes}=fields;
  const mesh=!!(p.VERT && p.VTRI);
  const kind=forms.find(k=>Object.hasOwn(types,k)) || forms[0] || 'Data';
  const group=/^TOMA(HAWK|TYPE)$/.test(id) ? 'Weapons' :
    id==='F-16DESH' ? 'Aircraft' : /^(F22)?GEAR|^EJGUY|^F-16GUN|^F22PIT|^F16PIT/.test(id) ? 'Equipment' : types[kind] || (mesh ? 'Equipment' : 'Other records');
  const prefix=group==='Structures' && Object.keys(structures).find(k=>id.startsWith(k));
  const name=names[id] || (prefix ? structures[prefix]+' '+id.slice(prefix.length) : id);
  const format=mesh ? '3D' : shapes.length ? 'Sprite' : 'Record';
  return {id,source,name,kind,group,format,size,...fields};
}

function model(obj) {
  const p=obj.parts, v=p.VERT, tris=p.VTRI, uv=p.UVXY;
  if (!v.length || v.length>12*4096 || tris.length>8*4096) throw Error('Unrecognised model.');
  let vertices=step(v,12,i=>[long(v,i)|0,long(v,i+4)|0,long(v,i+8)|0]);
  const center=[0,1,2].map(axis=>{
    const values=vertices.map(v=>v[axis]);
    return (Math.min(...values)+Math.max(...values))/2;
  });
  vertices=vertices.map(v=>v.map((x,i)=>x-center[i]));
  const radius=Math.max(1,...vertices.map(v=>Math.hypot(...v)));
  vertices=vertices.map(v=>v.map(x=>x/radius));
  const textures=obj.maps.map(({data:a,animated})=>{
    const w=word(a,8), h=word(a,10);
    if (w>1024 || h>1024) return null;
    try {
      const pixels=a.length>=w*h+12 && ascii(a,12,2)!=='LZ' && !animated ?
        a.subarray(12,12+w*h) : expand(a,animated?18:14,w*h);
      return {pixels,w,h,name:ascii(a)};
    } catch { return null; }
  });
  const faces=step(tris,8,i=>({indices:[tris[i+1],tris[i+2],tris[i+3]],index:tris[i+4],mode:tris[i]}));
  step(uv,8,i=>{
    const face=faces[uv[i]];
    if (face) { face.texture=textures[uv[i+1]]; face.uv=uv.subarray(i+2,i+8); }
  });
  const levels=Object.keys(p).filter(k=>/^LVL\d$/.test(k)).sort().map(k=>({
    name:k, faces:step(p[k],2,i=>faces[word(p[k],i)],4).filter(Boolean)
  }));
  if (!levels.length) levels.push({name:'All',faces});
  return {vertices,levels,textures,faces};
}

// Isolated preview, independent of both the DOS clock and the runtime renderer.
// Both sides share the exact same camera, selected LOD, vertices and materials.
function surface(canvas,w) {
  const h=w*5/8;
  canvas.width=w; canvas.height=h;
  const ctx=canvas.getContext('2d');
  return {w,h,ctx,image:ctx.createImageData(w,h),z:new Float32Array(w*h)};
}

function render(target, mesh, palette, state) {
  const {w,h,ctx,image,z}=target, high=w>320;
  const bytes=image.data;
  bytes.fill(0); z.fill(0);
  const {yaw,pitch,zoom,level,edges}=state;
  const ca=Math.cos(yaw), sa=Math.sin(yaw), cp=Math.cos(pitch), sp=Math.sin(pitch);
  const projected=mesh.vertices.map(([x,y,z])=>{
    const deep=sa*x+ca*y, side=ca*x-sa*y;
    const inv=1/(4-deep*cp-z*sp), vertical=z*cp-deep*sp;
    return [w/2+side*inv*h*2.19*zoom,h/2-vertical*inv*h*2.19*zoom,inv];
  });
  if (edges) ctx.beginPath();
  for (const face of mesh.levels[level].faces) {
    const [i,j,k]=face.indices;
    const a=projected[i], b=projected[j], c=projected[k];
    if (!a || !b || !c) continue;
    const ax=a[0], ay=a[1], bx=b[0], by=b[1], cx=c[0], cy=c[1];
    const det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
    if (Math.abs(det)<0.001) continue;
    if (edges) { ctx.moveTo(ax,ay); ctx.lineTo(bx,by); ctx.lineTo(cx,cy); ctx.closePath(); }
    const x0=Math.max(0,Math.floor(Math.min(ax,bx,cx)));
    const x1=Math.min(w-1,Math.ceil(Math.max(ax,bx,cx)));
    const y0=Math.max(0,Math.floor(Math.min(ay,by,cy)));
    const y1=Math.min(h-1,Math.ceil(Math.max(ay,by,cy)));
    const {texture,uv}=face;
    const base=palette[face.index];
    const A=mesh.vertices[i], B=mesh.vertices[j], C=mesh.vertices[k];
    const ux=B[0]-A[0], uy=B[1]-A[1], uz=B[2]-A[2];
    const vx=C[0]-A[0], vy=C[1]-A[1], vz=C[2]-A[2];
    const nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx;
    const len=Math.hypot(nx,ny,nz)||1;
    const light=.73+.45*Math.abs((-.4*nx+.35*ny+.85*nz)/len);
    const dx1=(by-cy)/det, dx2=(cy-ay)/det, dy1=(cx-bx)/det, dy2=(ax-cx)/det;
    for (let y=y0;y<=y1;y++) {
      let f=(x0+.5-cx)*dx1+(y+.5-cy)*dy1, g=(x0+.5-cx)*dx2+(y+.5-cy)*dy2;
      for (let x=x0;x<=x1;x++,f+=dx1,g+=dx2) {
        const t=1-f-g;
        if (f<-.000001 || g<-.000001 || t<-.000001) continue;
        // Wings often share the same plane on both sides. Resolve depth ties
        // by winding while keeping genuinely one-sided sheets visible on rotation.
        const d=f*a[2]+g*b[2]+t*c[2]+(det<0?1e-7:0), index=y*w+x;
        if (d<z[index]) continue;
        const dst=index*4;
        let rgb=base;
        if (texture) {
          const {w:tw,h:th,pixels}=texture;
          const m=high?f*a[2]/d:f, n=high?g*b[2]/d:g, r=1-m-n;
          const u=clamp(m*uv[0]+n*uv[2]+r*uv[4],0,tw-1);
          const v=clamp(m*uv[1]+n*uv[3]+r*uv[5],0,th-1);
          const ix=Math.round(u), iy=Math.round(v), idx=pixels[iy*tw+ix];
          if (idx===255 && face.mode===9) continue;
          if (idx!==255) rgb=palette[idx];
          if (high && u<tw-1 && v<th-1) {
            const x0=u|0, y0=v|0, p=y0*tw+x0, du=u-x0, dv=v-y0;
            const l=pixels[p], m=pixels[p+1], n=pixels[p+tw], q=pixels[p+tw+1];
            const tl=l===255?rgb:palette[l], tr=m===255?rgb:palette[m];
            const bl=n===255?rgb:palette[n], br=q===255?rgb:palette[q];
            for (let col=0;col<3;col++) bytes[dst+col]=light*((tl[col]*(1-du)+tr[col]*du)*(1-dv)+(bl[col]*(1-du)+br[col]*du)*dv);
            rgb=null;
          }
        }
        if (rgb) {
          bytes[dst]=rgb[0]*light; bytes[dst+1]=rgb[1]*light; bytes[dst+2]=rgb[2]*light;
        }
        bytes[dst+3]=255;
        z[index]=d;
      }
    }
  }
  ctx.putImageData(image,0,0);
  if (edges) {
    ctx.strokeStyle='rgba(116,253,234,.68)'; ctx.lineWidth=w/1050; ctx.stroke();
  }
}

// SHAP records wrap a compressed, indexed directory of signed-origin scanline sprites.
function frames(obj) {
  const list=[];
  let total=0;
  for (const raw of obj.shapes) {
    const start=obj.id==='EJECT'?0:2;
    const size=long(raw,start);
    total+=size;
    if (total>16*1024*1024) break;
    const data=expand(raw,start+4,size,obj.id==='GRNDEX3'), first=long(data,4)&0xffffff;
    if (first<8 || first>8192 || first>data.length || first%4) continue;
    for (let at=4;at<first;at+=4) {
      const start=long(data,at)&0xffffff, end=at+4<first ? long(data,at+4)&0xffffff : long(data);
      // A truncated GRNDEX3 on the CD still carries several complete frames.
      if (start<first || end>data.length || start+8>end) continue;
      const part=data.subarray(start,end);
      const x=signed(part,2), y=signed(part,4);
      const w=x+signed(part)+1, h=y+signed(part,6)+1;
      if (w>0 && h>0 && w<=1024 && h<=1024) list.push({part,x,y,w,h});
    }
  }
  return list;
}

function sprite(frame,palette) {
  const {part:a,x:dx,y:dy,w,h}=frame;
  const canvas=document.createElement('canvas');
  canvas.width=w; canvas.height=h;
  const ctx=canvas.getContext('2d'), image=ctx.createImageData(w,h);
  let p=8;
  while (p+2<=a.length) {
    const flag=word(a,p); p+=2;
    if (!flag) break;
    let left=flag>>1, x=signed(a,p)+dx;
    const y=signed(a,p+2)+dy;
    p+=4;
    while (left) {
      const bits=flag&1?a[p++]:left*2, n=bits>>1, repeat=bits&1;
      if (!n || n>left || p+(repeat?1:n)>a.length) throw Error('Incomplete sprite data.');
      if (y>=0 && y<h) for (let j=0;j<n;j++) {
        if (x+j<0 || x+j>=w) continue;
        const pos=4*(y*w+x+j);
        image.data.set(palette[a[p+(repeat?0:j)]],pos);
        image.data[pos+3]=255;
      }
      left-=n; x+=n; p+=repeat?1:n;
    }
  }
  ctx.putImageData(image,0,0);
  return canvas;
}

const escape=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function facts(rows) {
  return '<dl>'+rows.map(([key,value])=>'<div><dt>'+escape(key)+'</dt><dd>'+escape(value)+'</dd></div>').join('')+'</dl>';
}
function dossier(o,guide,mesh,pictures,objects) {
  const p=o.parts, rows=[];
  if (mesh) rows.push(['Vertices',mesh.vertices.length],['Face records',mesh.faces.length],['Texture maps',mesh.textures.length],['Detail levels',mesh.levels.length]);
  if (pictures?.length) rows.push(['Readable frames',pictures.length]);
  if (p.DAMG?.length===2) rows.push(['Damage field · DAMG',word(p.DAMG)]);
  if (p.WDAT?.length===22) {
    const damage=word(p.WDAT), radius=word(p.WDAT,2);
    const fields=guide?.values;
    const match=(!fields?.Damage || +fields.Damage===damage) && (!fields?.['Radius (m)'] || +fields['Radius (m)']===radius);
    rows.push([match?'Damage · WDAT':'WDAT · word 1',damage],[match?'Radius · WDAT':'WDAT · word 2',radius]);
  }
  if (p.CTRL?.length) rows.push(['Controller',ascii(p.CTRL)]);
  if (p.DCOY?.length===4) rows.push(['Decoy counts',word(p.DCOY)+' / '+word(p.DCOY,2)]);
  rows.push(['File size',o.size.toLocaleString('en-US')+' B']);
  let card='';
  if (guide) {
    card+='<div class="obj-guide"><div class="eyebrow">Playtesters’ Guide · p. '+escape(guide.page)+'</div><h3>'+escape(guide.name)+'</h3>';
    if (o.group==='Structures') card+='<small class="muted">Example for this building type. Individual models can differ.</small>';
    card+=facts(Object.entries(guide.values))+'</div>';
  }
  card+='<div><div class="eyebrow">Game record · '+escape(o.kind)+'</div>'+facts(rows)+'</div>';
  if (rows.some(([key])=>key==='WDAT · word 1')) card+='<small class="muted">These weapon values differ from the guide. Other game data may affect how much damage a hit does.</small>';
  const related=id=>objects.has(id)?'<button class="btn" data-link="'+escape(id)+'">'+escape(id)+' ↗</button>':escape(id);
  const dest=step(p.DEST,14,i=>ascii(p.DEST,i)).filter(id=>objects.has(id));
  if (dest.length) card+='<div><div class="eyebrow">On destruction</div><div class="tabs">'+dest.map(related).join('')+'</div></div>';
  return card;
}
function details(o,mesh,objects) {
  const p=o.parts, groups=[];
  const weapons=step(p.WPNS,10,i=>[ascii(p.WPNS,i+2).toUpperCase(),word(p.WPNS,i)]);
  const systems=step(p.SYSM,18,i=>[ascii(p.SYSM,i+2)+' · '+ascii(p.SYSM,i+10),word(p.SYSM,i)],2);
  const maps=mesh?.textures.filter(Boolean).map(t=>[t.name,t.w+' × '+t.h]) || [];
  function add(name,items,open=false) {
    if (items.length) groups.push('<details class="obj-extra" '+(open?'open':'')+'><summary>'+name+' · '+items.length+'</summary>'+facts(items)+'</details>');
  }
  if (weapons.length) {
    add('Weapon records · WPNS',weapons,o.format==='Record');
    const ids=weapons.map(([k])=>k).filter(id=>objects.has(id));
    if (ids.length) groups.push('<div class="tabs">'+ids.map(id=>'<button class="btn" data-link="'+escape(id)+'">'+escape(objects.get(id).name)+' ↗</button>').join('')+'</div>');
  }
  add('System values · SYSM',systems);
  add('Texture directory',maps);
  return groups.join('');
}

export async function mount(root,api) {
  root.className='obj-viewer';
  root.innerHTML='<div class="panel" role="status">Indexing aircraft, structures and equipment…</div>';
  const {objects,palette}=await catalogue(api);
  const sorted=[...objects.values()].sort((a,b)=>{
    const rank=o=>o.format==='3D' ? (o.group==='Aircraft'?0:1) : o.format==='Sprite'?2:3;
    return rank(a)-rank(b) || a.group.localeCompare(b.group) || a.name.localeCompare(b.name,undefined,{numeric:true});
  });
  const groups=[...new Set(sorted.map(o=>o.group))];
  const initial=objects.get(String(api.selectedModel||'').toUpperCase()) || objects.get('F-16GRAY') || sorted[0];
  root.innerHTML='<div class="workspace">'+
    '<aside class="rail obj-rail"><div class="eyebrow">Local archive · '+objects.size+' objects</div>'+
    '<input type="search" placeholder="Find a model or file…" aria-label="Find a model or file">'+
    '<select aria-label="Object type"><option value="">All categories</option>'+groups.map(g=>'<option>'+escape(g)+'</option>').join('')+'</select>'+
    '<div class="obj-count muted" aria-live="polite"></div><div class="listing" aria-label="Game objects"></div></aside>'+
    '<section class="stage"><div class="obj-header"><div><div class="obj-source eyebrow"></div><h2></h2></div><span class="obj-id"></span></div>'+
    '<div class="obj-content"><div class="obj-column"><div class="obj-display">'+
    '<div class="obj-screen" tabindex="0" role="group" aria-label="Object preview. Use the arrow keys to orbit and plus or minus to zoom.">'+
    '<canvas class="obj-low"></canvas><canvas class="obj-high"></canvas><div class="obj-divider"></div>'+
    '<span class="obj-label obj-old">Original style · 320 × 200</span><span class="obj-label obj-new">Enhanced · 1280 × 800</span></div>'+
    '<div class="obj-compare"><div class="tabs"><button class="btn" data-mode="0">Original style</button><button class="btn" data-mode="1">Split</button><button class="btn" data-mode="2">Enhanced</button></div>'+
    '<input aria-label="Comparison divider" type="range" min="1" max="99" value="50"></div>'+
    '<div class="toolbar obj-controls"><button class="btn" data-action="out" aria-label="Zoom out">−</button><button class="btn" data-action="in" aria-label="Zoom in">+</button>'+
    '<button class="btn" data-action="reset">Reset</button><button class="btn" data-action="spin">Rotate</button><button class="btn" data-action="edges">Wireframe</button>'+
    '<select aria-label="Detail level or sprite frame"></select></div></div>'+
    '<div class="panel obj-placeholder"></div><p class="muted obj-note"></p><div class="obj-details"></div></div>'+
    '<aside class="panel obj-stats"></aside></div></section></div>';
  const $=s=>root.querySelector(s), all=s=>root.querySelectorAll(s);
  const rail=$('.listing'), search=$('[type=search]'), group=$('.obj-rail select');
  const screen=$('.obj-screen'), divider=$('[type=range]'), level=$('.obj-controls select');
  const low=surface($('.obj-low'),320), high=surface($('.obj-high'),1280);
  const state={edges:false,level:0,yaw:0,pitch:0,zoom:1,mode:1};
  let selected=initial, mesh=null,pictures=null,spin=false,drag=null,pending=0,previous=0;
  function listing(scroll=true) {
    const simplified=v=>v.toLowerCase().replace(/[^a-z0-9]/g,'');
    const query=simplified(search.value);
    const items=sorted.filter(o=>(!group.value || o.group===group.value) &&
      simplified([o.id,o.name,o.group,o.format,o.source,api.stats?.[o.id]?.name].join(' ')).includes(query));
    $('.obj-count').textContent=items.length+' results';
    rail.innerHTML=items.map(o=>'<button data-id="'+escape(o.id)+'" aria-pressed="'+(o===selected)+'">'+
      '<span>'+escape(o.name)+'<small>'+escape((o.name===o.id?'':o.id+' · ')+o.group)+'</small></span><b>'+o.format+'</b></button>').join('') ||
      '<p class="muted">Try a different name or category.</p>';
    if (scroll) {
      const button=rail.querySelector('[aria-pressed=true]');
      if (button) rail.scrollTop+=button.getBoundingClientRect().top-rail.getBoundingClientRect().top-rail.clientHeight*.35;
    }
  }
  function compare() {
    const n=state.mode===0?100:state.mode===2?0:+divider.value;
    screen.style.setProperty('--divider',n+'%');
    $('.obj-low').hidden=n===0; $('.obj-high').hidden=n===100;
    $('.obj-old').hidden=n===0; $('.obj-new').hidden=n===100;
    $('.obj-divider').hidden=divider.disabled=state.mode!==1;
    for (const b of all('[data-mode]')) b.setAttribute('aria-pressed',+b.dataset.mode===state.mode);
  }
  function reset() {
    state.yaw=.98; state.pitch=.53;
    state.zoom=mesh && selected.group==='Aircraft'?1.08:mesh && selected.group==='Structures' ? .86 : .98;
  }
  function play(value) {
    spin=value; previous=0;
    $('[data-action=spin]').setAttribute('aria-pressed',spin);
    $('[data-action=spin]').textContent=spin?'Pause':mesh?'Rotate':'Play';
    if (spin) request();
  }
  function request() { if (!pending) pending=requestAnimationFrame(draw); }
  function draw(t) {
    pending=0;
    if (spin) {
      if (previous && t-previous<(mesh?40:110)) { request(); return; }
      if (mesh) state.yaw+=Math.min(80,t-previous)*.00045;
      else if (pictures?.length) level.selectedIndex=state.level=(state.level+1)%pictures.length;
      previous=t; request();
    }
    if (mesh) {
      if (state.mode!==2) render(low,mesh,palette,state);
      if (state.mode!==0) render(high,mesh,palette,state);
    } else if (pictures?.length) {
      try {
        const src=sprite(pictures[state.level],palette);
        for (const {ctx,w,h} of [low,high]) {
          const factor=Math.min(w/src.width,h/src.height)*.8*state.zoom;
          ctx.clearRect(0,0,w,h);
          ctx.imageSmoothingEnabled=false;
          ctx.drawImage(src,(w-src.width*factor)/2,(h-src.height*factor)/2,src.width*factor,src.height*factor);
        }
      } catch (e) {
        play(false);
        for (const {ctx,w,h} of [low,high]) ctx.clearRect(0,0,w,h);
        $('.obj-note').textContent=e.message+' Choose another frame.';
      }
    }
  }
  function choose(o,jump=false) {
    if (!o) return;
    selected=o; api.selectedModel=o.id; mesh=pictures=null; state.level=0; drag=null;
    $('.obj-source').textContent=o.source+'  /  '+o.group;
    $('h2').textContent=o.name;
    $('.obj-id').textContent=o.id+(o.id==='EJECT'?'.PAK':'.IFF');
    let issue='';
    try {
      if (o.format==='3D') mesh=model(o);
      if (o.format==='Sprite') pictures=frames(o);
    } catch (e) { issue=e.message; }
    const ready=!!mesh || pictures?.length>0;
    $('.obj-display').hidden=!ready;
    $('.obj-placeholder').hidden=ready;
    $('.obj-placeholder').textContent=issue || (o.format==='Record'?
      'This file contains game data only. It has no standalone model or sprite.':'No complete image frames found.');
    $('.obj-compare').hidden=!mesh;
    $('[data-action=edges]').hidden=!mesh;
    $('[data-action=spin]').hidden=!mesh && !(pictures?.length>1);
    $('[data-action=edges]').setAttribute('aria-pressed',state.edges);
    level.innerHTML=mesh?mesh.levels.map(l=>'<option>'+escape(l.name)+' · '+l.faces.length+' faces</option>').join(''):
      (pictures||[]).map((s,i)=>'<option>Frame '+(i+1)+' / '+pictures.length+' · '+s.w+' × '+s.h+'</option>').join('');
    level.disabled=level.length<2;
    $('.obj-note').textContent=mesh?
      'Drag or use the arrow keys to turn the model. Scroll to zoom. Both views use the same model from your game. Original shows the nearest pixel. Enhanced filters the textures and draws four times as many pixels along each axis. The camera and lighting differ in flight.':
      pictures?.length?'Original sprite frames with the game palette. Playback is for inspection.'+(o.id==='GRNDEX3'?' This record ends early. Only complete frames are shown.':''):'';
    $('.obj-stats').innerHTML=dossier(o,api.stats?.[o.id],mesh,pictures,objects);
    $('.obj-details').innerHTML=details(o,mesh,objects);
    if (jump) {
      search.value=''; group.value=''; listing();
    } else for (const b of all('[data-id]')) b.setAttribute('aria-pressed',b.dataset.id===o.id);
    if (mesh) compare();
    else {
      $('.obj-divider').hidden=$('.obj-high').hidden=$('.obj-new').hidden=$('.obj-old').hidden=true;
      $('.obj-low').hidden=false;
      screen.style.setProperty('--divider','100%');
    }
    reset(); play(false); request();
  }
  function zoom(f) { state.zoom=clamp(state.zoom*f,.3,4); request(); }
  function orbit(x,y) {
    if (!mesh) return;
    state.yaw+=x;
    state.pitch=clamp(state.pitch+y,-Math.PI/2,Math.PI/2); request();
  }
  search.oninput=group.onchange=()=>listing(false);
  divider.oninput=compare;
  level.onchange=()=>{ play(false); state.level=level.selectedIndex; request(); };
  root.onclick=e=>{
    const b=e.target.closest('button');
    if (!b) return;
    const {id,link,mode,action}=b.dataset;
    if (id || link) choose(objects.get(id||link),!!link);
    if (mode!==undefined) { state.mode=+mode; compare(); request(); }
    if (action==='spin') play(!spin);
    if (action==='edges') { state.edges=!state.edges; b.setAttribute('aria-pressed',state.edges); request(); }
    if (action==='reset') { play(false); reset(); request(); }
    if (action==='in' || action==='out') zoom(action==='in'?1.2:1/1.2);
  };
  screen.onpointerdown=e=>{
    if (!mesh || e.button!==0) return;
    const box=screen.getBoundingClientRect();
    const movingSplit=state.mode===1 && Math.abs(e.clientX-box.left-box.width*divider.value/100)<12;
    play(false); drag=[e.clientX,e.clientY,movingSplit]; screen.setPointerCapture(e.pointerId);
  };
  screen.onpointermove=e=>{
    if (!drag || !screen.hasPointerCapture(e.pointerId)) return;
    if (drag[2]) {
      const box=screen.getBoundingClientRect();
      divider.value=Math.round(100*(e.clientX-box.left)/box.width);
      compare(); return;
    }
    orbit((e.clientX-drag[0])*.009,(e.clientY-drag[1])*.009);
    drag=[e.clientX,e.clientY];
  };
  screen.onlostpointercapture=()=>{ drag=null; };
  screen.onwheel=e=>{ e.preventDefault(); zoom(Math.exp(clamp(-e.deltaY*.0015,-.2,.2))); };
  screen.onkeydown=e=>{
    const actions={ArrowLeft:()=>orbit(-.12,0),ArrowRight:()=>orbit(.12,0),ArrowUp:()=>orbit(0,.12),
      ArrowDown:()=>orbit(0,-.12),'+':()=>zoom(1.2),'=':()=>zoom(1.2),'-':()=>zoom(1/1.2)};
    if (Object.hasOwn(actions,e.key)) { e.preventDefault(); actions[e.key](); }
  };
  listing(); choose(initial);
  return ()=>{ cancelAnimationFrame(pending); root.onclick=null; };
}

