{// d: 이 물건의 답변을 센 결과. build.py가 GenRank.com API 응답으로 만들어 페이지에 넣는다
const $=i=>document.getElementById(i),d=JSON.parse($('data').textContent),LAST=d.w.length-1;let k=0,els=[],busy=0,me=null;
// 소리: 파일 없이 그때그때 만든다. 버튼을 누른 뒤에만 난다
let on=1,ac=null;try{on=localStorage.getItem('snd')!='0'}catch{}
const sl=()=>{$('snd').textContent=on?'소리 끄기':'소리 켜기'};sl();
const tone=(f,g,at,len,vol,type='sine')=>{const t=ac.currentTime+at,o=ac.createOscillator(),v=ac.createGain();o.type=type;o.frequency.setValueAtTime(f,t);o.frequency.exponentialRampToValueAtTime(g,t+len);v.gain.setValueAtTime(vol,t);v.gain.exponentialRampToValueAtTime(.001,t+len);o.connect(v).connect(ac.destination);o.start(t);o.stop(t+len+.02)};
function play(n,mine,end,left){if(!on)return;try{ac=ac||new(window.AudioContext||window.webkitAudioContext)();ac.resume?.();
for(let i=0;i<Math.min(n,9);i++)tone(420-i*22,130,i*.055,.11,.16,'triangle');
if(mine=='out')tone(230,48,.3,.45,.5);
if(end&&mine!='out'){if(left)[523,659,784].forEach((f,i)=>tone(f,f,.75+i*.13,.35,.2));else tone(300,70,.75,.7,.35)}}catch{}}
$('snd').onclick=()=>{on=!on;try{localStorage.setItem('snd',on?1:0)}catch{}sl();if(on)play(1)};
const kd=w=>{const[y,m,a]=w.split('-').map(Number);return`${m}월 ${a}일`};
const esc=s=>s.replace(/[&<]/g,c=>({'&':'&amp;','<':'&lt;'}[c]));
$('q').onchange=e=>{location.href=e.target.value};
function start(){[...$('box').querySelectorAll('.n')].forEach((e,i)=>els.push({e,x:d.n[i]}));$('box').className='pick';lay();text()}
// 새 주 답변이 늦어지면 숨기지 않고 알린다
(()=>{const days=(Date.now()-Date.parse(d.w[LAST]+'T00:00:00+09:00'))/864e5,m=d.status=='failed'?'이번 주 답변을 받지 못했어요. ':days>16?'새 주 답변이 아직 안 왔어요. ':'';if(m){$('note').textContent=m+kd(d.w[LAST])+' 주까지의 결과를 보여드려요.';$('note').hidden=false}})();
const over=()=>k==LAST||!live().length;
// 끝까지 남은 제품을 찍었으면 기억해 두고, 새 주가 나온 뒤 다시 오면 또 나왔는지 알린다
const norm=s=>s.replace(/[^\p{L}\p{N}_]/gu,'').toLowerCase();
const mem={get(){try{return JSON.parse(localStorage.getItem('pick'))}catch{return null}},set(v){try{localStorage.setItem('pick',JSON.stringify(v))}catch{}}};
const remember=name=>mem.set({name,item:d.path,page:d.l,week:d.w[LAST]});
(async()=>{const p=mem.get();if(!p||!(p.week<d.w[LAST]))return;try{const r=await fetch(d.root+'latest.json');if(!r.ok)return;const j=await r.json(),all=j.items[p.item];if(!all)return;
$('note').textContent=`지난번에 찍은 “${p.name}”, ${kd(j.week)} 주 답변에${all.includes(norm(p.name))?'도 나왔어요.':'는 안 나왔어요.'}`;$('note').hidden=false;mem.set({...p,week:j.week})}catch{}})();
const live=()=>els.filter(o=>o.x[1]>k);
function lay(){const a=live(),H=$('box').clientHeight-20,W=$('box').clientWidth-28,c=a.length>17?2:1,r=Math.ceil(a.length/c),pk=$('box').classList.contains('pick'),h=pk?Math.max(44,H/r):Math.min(H/r,110),top=pk?6:10+(H-h*r)/2;
a.forEach((o,i)=>{const s=o.e.style;s.top=top+(i%r)*h+'px';s.left=14+Math.floor(i/r)*(W/c)+'px';s.width=W/c-(c>1?8:0)+'px';s.height=h+'px';s.fontSize=(k==LAST?(a.length>4?Math.min(18,h*.62):o.x[0].length>26?18:25):pk?15:Math.min(22,Math.max(10.5,h*.74)))+'px'})}
function text(){const n=live().length,end=over();
const m=me&&me.x[1],dead=m&&m<=k;$('say').className=m?'mine':'';const nm=me&&esc(me.x[0]);
$('say').innerHTML=k==0?(me?`<b>${nm}</b><p>이걸로 찍었어요. 이제 AI에게 다시 물어볼까요?</p>`:`<b>“${d.q}”</b><p>첫 주에 AI가 말한 이름 ${n}개예요. 하나 찍어보세요.</p>`)
:m==k?`<b>떨어졌어요</b><p>찍은 제품은 ${k+1}주째 답변에 안 나왔어요. 나쁜 제품이라는 뜻은 아니에요.</p>`
:end&&!n?`<b>${d.n.length}개가 전부 사라졌어요</b><p>AI 답이 매번 바뀌는 질문이에요. 한 번 듣고 바로 사지는 마세요.</p>`
:end?`<b>${m&&!dead?'살아남았어요!':n+'개만 끝까지 남았어요'}</b><p>${m&&!dead&&n>1?`${n}개만 `:''}${LAST+1}주 내내 나왔어요. AI가 계속 말했다는 뜻이고, 제일 좋다는 뜻은 아니에요.</p>`
:`<b>${m&&!dead?`${k+1}주째, 아직 살아 있어요`:`${k+1}주째, ${n}개 남았어요`}</b><p>${m&&!dead?`${n}개 남았고, `:''}처음 보는 이름이 ${d.new[k]}개 또 나왔어요.</p>`;
$('go').textContent=end?'다른 물건도 해보기':'다시 물어보기';$('fact').hidden=!end;if(end){const keep=me&&live().includes(me);$('fact').textContent=d.fact+(keep&&d.next_day?` 찍은 제품이 ${d.next_day} 새 답변에도 나오는지, 다시 오면 알려드릴게요.`:'');if(keep)remember(me.x[0])}
$('s2').hidden=!end;$('s2').textContent='결과 보내기'}
$('box').onclick=e=>{if(k||busy)return;const b=e.target.closest('.n');if(!b)return;const o=els.find(o=>o.e==b);me=me==o?null:o;els.forEach(o=>{o.e.classList.toggle('me',o==me);o.e.setAttribute('aria-pressed',o==me)});text()};
$('go').onclick=()=>{if(busy)return;if($('box').classList.contains('pick')){busy=1;$('box').className='';$('box').scrollTop=0;lay();setTimeout(()=>{busy=0;$('go').onclick()},650);return}if(over()){location.href=d.next;return}
const b=live();k++;const g=b.filter(o=>o.x[1]<=k);g.forEach((o,i)=>{o.e.style.transitionDelay=Math.min(i*12,400)+'ms';o.e.classList.add('out');o.e.style.transform=`translate(${(i%5-2)*14}px,${$('box').clientHeight+40}px) rotate(${(i%7-3)*9}deg)`;setTimeout(()=>o.e.remove(),1700)});
play(g.length,me&&me.x[1]==k?'out':'',over(),live().length);
busy=1;setTimeout(()=>{busy=0;if(k==LAST)$('box').className=live().length>4?'fin many':'fin';if(!live().length)$('box').insertAdjacentHTML('beforeend','<div id="zero" class="big">하나도<br>안 남았어요</div>');if(k==LAST)shop();lay();text()},g.length?650:120)};
// 끝까지 남은 이름은 누르면 가격을 찾아볼 수 있다
function shop(){const many=live().length>4;live().forEach(o=>{const a=document.createElement('a');a.className=o.e.className;a.style.cssText=o.e.style.cssText;a.target='_blank';a.rel='noopener';a.href='https://search.naver.com/search.naver?query='+encodeURIComponent(o.x[0]+' 가격');
a.innerHTML=`<span>${esc(o.x[0])}</span><small>${many?'':`답변 ${d.t}개 중 ${o.x[2]}개, `}<u>가격 보기</u></small>`;o.e.replaceWith(a);o.e=a})}
$('s2').onclick=async()=>{const n=live().length,t=`${d.l}, AI가 추천한 이름 ${d.n.length}개 중 ${LAST+1}주 내내 나온 건 ${n?n+'개뿐이에요':'하나도 없어요'}.`;
try{if(navigator.share)return await navigator.share({title:'대신 물어봤어요',text:t,url:d.url})}catch(e){if(e.name=='AbortError')return}
try{await navigator.clipboard.writeText(t+' '+d.url);$('s2').textContent='복사했어요. 붙여넣어 보내세요'}catch{$('s2').textContent='주소창의 주소를 복사해 보내세요'}};
addEventListener('resize',lay);start()}
