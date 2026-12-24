// Render the original Steam and Desktop marks from vector paths, offline.
// Run with playwright-core and a Chromium-compatible browser in BROWSER.
const { chromium } = require('playwright-core')
const fs = require('node:fs'), path = require('node:path')
const dest = path.resolve(__dirname, '../SC-Deck/Library')
const font = fs.readFileSync(path.resolve(__dirname,'../docs/assets/fonts/barlow-condensed-800-italic.woff2')).toString('base64')
const jet = fs.readFileSync(path.resolve(__dirname,'../site/mark.svg'),'utf8').match(/<path.*(?=<\/svg>)/)[0]
const badge = studio => studio ?
 '<path fill="#88f3df" d="M32 2 61 17 32 32 3 17Z"/><path fill="#26b9b3" d="M3 22 32 37 61 22V30L32 45 3 30Z"/><path fill="#eefafa" d="M3 35 32 50 61 35V43L32 58 3 43Z"/>' :
 '<g transform="translate(0 8)" fill="#ffbe51">'+jet+'</g>'
function art(w,h,kind,studio) {
 const accent=studio?'#77f2d7':'#ffbf4f', title=studio?'ASSET STUDIO':'FLIGHT DECK'
 const mark=(x,y,d)=>'<g transform="translate('+x+' '+y+') scale('+d/64+')">'+badge(studio)+'</g>'
 let out='<svg width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" xmlns="http://www.w3.org/2000/svg">'
 if(kind=='icon')return out+'<rect width="256" height="256" rx="54" fill="#0b1d2c"/><rect x="6" y="6" width="244" height="244" rx="49" fill="none" stroke="'+accent+'" stroke-width="8"/>'+mark(24,24,208)+'</svg>'
 const hero=kind=='hero', portrait=kind=='portrait',logo=kind=='logo'
 let cx=w*(portrait?.5:hero?.685:.79),cy=h*(portrait?.36:.5),r=h*(portrait?.236:.394)
 if(!logo){
  out+='<defs><radialGradient id="bg" cx="'+(cx/w)+'" cy="'+(cy/h)+'" r=".69"><stop stop-color="'+(studio?'#15565c':'#674431')+'"/><stop offset="1" stop-color="#061423"/></radialGradient><pattern id="grid" width="42" height="42" patternUnits="userSpaceOnUse"><path d="M0 42V0H42" fill="none" stroke="#b9ebfd" opacity=".16"/></pattern></defs><rect width="100%" height="100%" fill="url(#bg)"/><rect width="100%" height="100%" fill="url(#grid)"/>'
  out+='<g transform="translate('+cx+' '+cy+')" stroke="'+accent+'" fill="none">'
  for(const radius of [r*.82,r,r*1.36,r*1.72]) out+='<circle r="'+radius+'" opacity=".34" stroke-width="1.6"/>'
  for(let a=0;a<360;a+=5) out+='<path transform="rotate('+a+')" d="M0 '+r+'v-'+(a%45===0?28:a%15===0?15:6)+'" stroke-width="'+(a%15===0?4:2)+'"/>'
  out+='</g>'+mark(cx-r*.65,cy-r*.65,r*1.3)
 }
 if(!hero){
  const x=portrait?w/2:logo?28:50, baseline=portrait?630:logo?93:169
  out+='<g text-anchor="'+(portrait?'middle':'start')+'"><text x="'+x+'" y="'+baseline+'" fill="'+accent+'" style="font: bold '+(logo?32:portrait?25:22)+'px monospace;letter-spacing:4px">STRIKE COMMANDER</text><text x="'+x+'" y="'+(baseline+(logo?156:portrait?112:105))+'" fill="#f6faff" style="font:'+(logo?181:portrait?99:96)+'px Brand">'+title+'</text></g>'
  if(portrait) out+='<path stroke="'+accent+'" stroke-width="6" d="M235 807h130"/>'
 }
 return out+'</svg>'
}
// Use the same unmodified sunset banner and title as the launcher.
// Steam positions the transparent lockup separately on top of the hero.
function flightLayout(kind) {
 const data = (file,type) => 'data:image/'+type+';base64,'+fs.readFileSync(path.resolve(__dirname,'..',file)).toString('base64')
 const sunset=data('windows/Sunset.jpg','jpeg'), title=data('SC-Deck/StrikeCommander.png','png')
 const poster=kind==='portrait', logo=kind==='logo', hero=kind==='hero'
 const unit=poster?498:logo?734:302
 const offset=poster?'bottom:69px;left:50%;transform:translateX(-50%)':logo?'bottom:12px;left:13px':'left:27px;top:112px'
 let layer=poster?'linear-gradient(0deg,#06101dfc 0%,#0b1726d9 21%,transparent 60%)':hero?'linear-gradient(90deg,#03111e82,transparent 55%)':'linear-gradient(90deg,#040f1f77,transparent 60%)'
 return '<style>html,body{height:100%;overflow:hidden}main{position:absolute;inset:0;background:'+layer+',url('+sunset+') '+(poster?'62%':'50%')+' 49%/cover no-repeat}.signature{width:'+unit+'px;position:absolute;'+offset+';filter:drop-shadow(0px 5px 8px #030d1cf0);color:white;display:flex;align-items:center;flex-direction:column}.signature img{width:89%;display:block}strong{white-space:nowrap;font:'+unit*.193+'px/.99 Brand;letter-spacing:.005em}aside{position:absolute;display:flex;align-items:center;gap:12px;bottom:22px;width:100%;justify-content:center;font:600 13px monospace;color:#ffbf50;letter-spacing:3px}aside:before,aside:after{content:"";width:62px;height:1px;background:#ffbf50}</style>'+
  (logo?'':'<main></main>')+
  (hero?'':'<div class="signature"><img src="'+title+'"><strong>FLIGHT DECK</strong></div>')+
  (poster?'<aside>COMMUNITY EDITION</aside>':'')
}
function makeIcon(images) {
 const head=Buffer.alloc(6+16*images.length)
 head.writeUInt16LE(1,2);head.writeUInt16LE(images.length,4)
 let pos=head.length
 images.forEach(([size,b],n)=>{
  const i=6+n*16
  head[i]=head[i+1]=size%256;head.writeUInt16LE(1,i+4);head.writeUInt16LE(32,i+6)
  head.writeUInt32LE(b.length,i+8);head.writeUInt32LE(pos,i+12);pos+=b.length
 })
 fs.writeFileSync(path.resolve(__dirname,'../windows/Badge.ico'), Buffer.concat([head,...images.map(i=>i[1])]))
}

;(async()=>{
 fs.mkdirSync(dest,{recursive:true})
 const b=await chromium.launch({executablePath:process.env.BROWSER,headless:true})
 try {
  const p=await b.newPage()
  for(const app of ['studio','flight'])for(const [name,w,h] of [['icon',256,256],['portrait',600,900],['header',920,430],['hero',1920,620],['logo',1080,300]]){
   const flight=app==='flight'
   await p.setViewportSize(flight&&name==='logo'?{width:765,height:473}:{width:w,height:h})
   await p.setContent('<style>@font-face{font-family:Brand;src:url(data:font/woff2;base64,'+font+')}body{margin:0}</style>'+(flight&&name!=='icon'?flightLayout(name):art(w,h,name,app==='studio')))
   await p.evaluate(()=>document.fonts.ready)
   const jpg=flight&&name==='hero'
   await p.screenshot({path:path.join(dest,app+'-'+name+(jpg?'.jpg':'.png')),omitBackground:!jpg,...(jpg?{quality:96}:{})})
   if (flight&&name==='icon'){
    const images=[]
    for (const size of [256,128,64,48,32,24,16]){
     await p.setViewportSize({width:size,height:size})
     await p.evaluate(d=>document.querySelector('svg').setAttribute('style','width:'+d+'px;height:'+d+'px'),size)
     images.push([size,await p.screenshot({omitBackground:true})])
    }
    makeIcon(images)
   }
  }
 }finally{await b.close()}
})()
