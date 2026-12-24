// Linux Studio runs independently of the game. Keep reference pages in
// the same window in Gaming Mode. Never discard an open Studio project.
const mast = document.querySelector('#mast .shell')
const note = mast.querySelector('.session small')
note.textContent = 'Save your work before closing this tab'
const style = document.createElement('style')
style.textContent = [
 '.fd-tools{display:flex;gap:.6rem;flex-wrap:wrap}',
 '.fd-tools button,#fd-book button{padding:11px 16px;color:#91eddc;background:#142c3f;border:1px solid #436379;border-radius:6px;font-weight:700}',
 '.fd-tools button:hover,#fd-book button:hover{border-color:#ffbd47;color:#ffbd47}',
 '.fd-tools button:focus-visible,#fd-book button:focus-visible{outline:3px solid #ffbd47}',
 '#fd-book{width:min(94vw,1340px);max-width:96vw;padding:0;background:#0c1d2c;color:#ecfaff;border:1px solid #416077;border-radius:12px}',
 '#fd-book::backdrop{background:#020913da}',
 '#fd-book .fd-heading{display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #385168;padding:12px 20px}',
 '#fd-book h2{font-size:30px;margin:0}',
 '#fd-book iframe{width:100%;height:calc(90vh - 77px);display:block;border:0;background:white}',
 '#fd-book .fd-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:10px;padding:20px}',
 '#fd-book .fd-list button{text-align:left;display:grid;gap:4px;font-size:20px}',
 '#fd-book small{color:#b7ccda;font-size:15px;font-weight:400}',
 '#fd-book [hidden]{display:none!important}',
 '#fd-book p{max-width:72ch;padding:20px;line-height:1.6;margin:auto}'
].join('\n')
document.head.append(style)
const dialog = document.createElement('dialog')
dialog.id = 'fd-book'
dialog.setAttribute('aria-labelledby','fd-book-title')
dialog.innerHTML = '<div class="fd-heading"><h2 id="fd-book-title">Flight library</h2><button type="button">Back to Studio</button></div><div class="fd-list"></div><p role="status" hidden></p><iframe title="Flight library" sandbox="allow-scripts allow-modals allow-downloads allow-popups allow-popups-to-escape-sandbox" hidden></iframe>'
document.body.append(dialog)
const list = dialog.querySelector('.fd-list'), frame = dialog.querySelector('iframe')
const info = dialog.querySelector('p'), heading = dialog.querySelector('h2')
const back = dialog.querySelector('button')
function open(title) {
  heading.textContent = title
  list.hidden = frame.hidden = info.hidden = true
  dialog.showModal()
  back.focus()
}
back.onclick = () => dialog.close()
dialog.addEventListener('close',()=> frame.removeAttribute('src'))
for (const [file,title,detail] of [
  ['Manual.html','Pilot’s manual','Installation, controls and flying'],
  ['Controls.html','Controller cards','View or print your button layout'],
  ['Briefings.html','Mission briefings','Both campaigns, objectives and maps'],
  ['Campaign comparison.html','Campaign tests','Results of the CD and floppy comparisons'],
  ['Asset Studio.txt','Asset Studio guide','Music, cinema and mission design'],
  ['History.html','Flight Deck history','How it started and what’s changed']
]) {
  const b = document.createElement('button')
  b.textContent = title
  b.append(Object.assign(document.createElement('small'),{textContent:detail}))
  b.onclick = () => {
    list.hidden = true
    frame.hidden = false
    frame.title = heading.textContent = title
    frame.src = 'library/'+encodeURIComponent(file)
    back.focus()
  }
  list.append(b)
}
const tools = document.createElement('div')
tools.className = 'fd-tools'
tools.innerHTML = '<button type="button">Flight library</button><button type="button">Test Deck pads</button>'
mast.insertBefore(tools, mast.querySelector('.session'))
tools.firstChild.onclick = () => {
  open('Flight library')
  list.hidden = false
  list.firstChild.focus()
}
const post = path => fetch(path,{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:new Uint8Array()})
tools.lastChild.onclick = async () => {
  open('Steam Deck  /  Landing pulse')
  info.hidden = false
  info.textContent = 'Checking the built-in trackpads…'
  try {
    const r = await post('pad-test')
    info.textContent = r.ok ? (await r.json()).message : 'Wait a moment and try again.'
  } catch { info.textContent = 'Reopen Asset Studio to reconnect to Flight Deck.' }
}
// Stop the private server when the last Studio window closes, so the
// Steam entry can be launched again. A reload gets time to reconnect.
const alive = () => post('studio-alive').catch(()=>{})
alive()
setInterval(alive,20000)
window.addEventListener('pageshow',alive)
window.addEventListener('pagehide', event => {
  if(!event.persisted) navigator.sendBeacon('studio-exit',new Blob([],{type:'application/octet-stream'}))
})
