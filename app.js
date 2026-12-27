const $=id=>document.getElementById(id), tabs=[...document.querySelectorAll('[data-page]')], viewer=$('viewer');
let current=0,dark=false;
function show(i){
 current=(i+tabs.length)%tabs.length;
 const tab=tabs[current],title=tab.textContent,url=tab.dataset.page+(dark?'-dark':'')+'.webp?v=270';
 tabs.forEach((t,j)=>t.setAttribute('aria-pressed',j===current));
 $('screenName').textContent=$('caption').textContent=title;
 for(const img of [$('shot'),$('large')]){img.src=url;img.alt=title+' في OraxBak 2.7.0 ببيانات تجريبية'}
 $('theme').setAttribute('aria-pressed',dark);
 $('theme').title=dark?'عرض اللقطات الفاتحة':'عرض اللقطات الداكنة';
 $('theme').setAttribute('aria-label',$('theme').title);
}
tabs.forEach((tab,i)=>{
 tab.onclick=()=>show(i);
 tab.onkeydown=e=>{
  if(!['ArrowRight','ArrowLeft','Home','End'].includes(e.key))return;
  e.preventDefault();
  show(e.key==='Home'?0:e.key==='End'?tabs.length-1:i+(e.key==='ArrowLeft'?1:-1));
  tabs[current].focus();
 };
});
for(const link of document.querySelectorAll('[data-preview]')){
 link.onclick=()=>{
  show(tabs.findIndex(t=>t.dataset.page===link.dataset.preview));
  viewer.showModal();
 };
}
show(0);
$('theme').onclick=()=>{dark=!dark;show(current)};
$('browse').onclick=$('shotBtn').onclick=$('zoomBtn').onclick=()=>{show(current);viewer.showModal()};
$('close').onclick=()=>viewer.close();
$('next').onclick=()=>show(current+1);
$('prev').onclick=()=>show(current-1);
viewer.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(current+(e.key==='ArrowLeft'?1:-1))}};
viewer.onclick=e=>{if(e.target===viewer)viewer.close()};
function calculate(){
 const count=$('days').valueAsNumber*Number($('frequency').value),gb=count*$('size').valueAsNumber;
 $('result').textContent=$('calc').checkValidity()?count.toLocaleString('en-US')+' نسخة ‌· '+gb.toLocaleString('en-US',{maximumFractionDigits:3})+' GB':'أدخل حجمًا موجبًا وعدد أيام صحيحًا من 1 إلى 3650.';
}
$('calc').oninput=calculate;
$('calc').onsubmit=e=>{e.preventDefault();calculate()};
calculate();

const menu=$('menu');
function displayMenu(open){menu.setAttribute('aria-expanded',open);$('nav').classList.toggle('open',open)}
menu.onclick=()=>displayMenu(menu.getAttribute('aria-expanded')!=='true');
document.addEventListener('click',e=>{if(!menu.contains(e.target))displayMenu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape')displayMenu(false)});

function showTransferHelp(){
 for(const id of ['transfer','integrity','alerts','archives','update','service','startup','report','lan','compat']){
  if(location.hash==='#'+id){$(id).open=true;$(id).scrollIntoView();}
 }
}
window.addEventListener('hashchange',showTransferHelp);
showTransferHelp();

const packageDownloads=releases=>releases.filter(r=>!r.prerelease&&!r.draft).flatMap(r=>r.assets).filter(a=>/\.(exe|zip)$/i.test(a.name)&&!/source/i.test(a.name)).reduce((n,a)=>n+a.download_count,0);
async function refreshStats(){
 const releases=[];
 for(let page=1;page<=10;page++){
  const response=await fetch('https://api.github.com/repos/Mohammedorax/OraxBAK/releases?per_page=100&page='+page,{credentials:'omit',signal:AbortSignal.timeout(7000)});
  if(!response.ok)return;
  const batch=await response.json();
  if(!Array.isArray(batch))return;
  releases.push(...batch.filter(r=>!r.draft&&!r.prerelease));
  if(batch.length===100)continue;
  const total=packageDownloads(releases);
  if(!Number.isSafeInteger(total)||!releases.some(r=>r.tag_name==='v2.7.0'))return;
  $('downloadsCount').textContent=total.toLocaleString('en-US');
  $('releaseCount').textContent=releases.length;
  $('asof').textContent='حُدّثت عند فتح الصفحة';
  return;
 }
}
refreshStats().catch(()=>{}); // Retain the dated snapshot if GitHub is unavailable.
