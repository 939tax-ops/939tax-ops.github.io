// 상속세 간단 계산기(2026-12-29) — 자녀가 있는 가족, 거주자. 화면은 _src/inheritance-tax-calc.html
// 상속세 및 증여세법 제14조①·제18조·제19조①②④·제20조①1호·제21조①·제24조·제25조②(과세표준 50만원 미만은 과세 안 함)·제26조·제69조①, 시행령 제9조②·제17조①, 민법 제1009조
// 계산에 안 넣고 안내만: 사전증여(제13조), 추정상속재산(제15조), 금융재산공제(제22조), 그 밖의 공제
(function(){
  function tax(b){ return b<5e5?0:b<=1e8?b*0.1:b<=5e8?1e7+(b-1e8)*0.2:b<=1e9?9e7+(b-5e8)*0.3:b<=3e9?24e7+(b-1e9)*0.4:104e7+(b-3e9)*0.5; }
  function one(net,kid,sp){ // sp: 0=배우자 없음, 'min'=5억원, 'max'=법정상속분만큼 받음
    var v=Math.max(0,net-5e6), lump=Math.max(5e8,2e8+5e7*kid), s=0;
    if(sp==='min') s=5e8;
    if(sp==='max') s=Math.max(5e8,Math.min(30e8,Math.floor(Math.max(0,net)*1.5/(1.5+kid))));
    var ded=Math.min(v,lump+s), b=v-ded, t=Math.floor(Math.round(tax(b)*100)/100), c=Math.floor(Math.round(t*3)/100);
    return {v:v,lump:lump,s:s,ded:ded,base:b,tax:t,cr:c,pay:t-c};
  }
  function calc(o){ var net=Math.max(0,o.est-o.debt); return o.sp?{lo:one(net,o.kid,'max'),hi:one(net,o.kid,'min')}:{hi:one(net,o.kid,0)}; }
  window.__ihCalc=calc;
  var $=function(id){return document.getElementById(id)}; if(!$('ih')) return;
  var LAST=null;
  function num(id){var v=$(id).value.replace(/[^0-9]/g,'').slice(0,12);return v===''?0:Number(v);}
  function comma(n){return Math.round(n).toLocaleString('ko-KR');}
  function kor(n){ if(!n) return '0원'; var e=Math.floor(n/1e8),m=Math.floor((n%1e8)/1e4),w=Math.round(n%1e4),s=[]; if(e)s.push(comma(e)+'억'); if(m)s.push(comma(m)+'만'); if(w)s.push(comma(w)); return s.join(' ')+'원'; }
  function up(n){ return kor(Math.ceil(n/1e4)*1e4); }
  function sp(){ return document.querySelector('input[name=sp]:checked').value==='1'; }
  function fmt(el){ var v=el.value.replace(/[^0-9]/g,'').replace(/^0+(?=\d)/,'').slice(0,12); el.value=v?Number(v).toLocaleString('ko-KR'):''; var w=document.querySelector('.won[data-for="'+el.id+'"]'); if(w) w.textContent=v&&Number(v)?kor(Number(v)):''; }
  function picks(){ return Array.prototype.filter.call(document.querySelectorAll('#ldCase input'),function(x){return x.checked}).map(function(x){return x.value}); }
  function li(b,s,e,hot){ return '<li'+(hot?' class="hot"':'')+'><span><b>'+b+'</b><small>'+s+'</small></span><em>'+e+'</em></li>'; }
  function show(b,s,m){ $('big').textContent=b; $('sub').textContent=s; $('mini').hidden=!m; $('miniPay').textContent=b; }
  function run(){
    var S=sp(), o={sp:S,kid:num('kid'),est:num('est'),debt:num('debt')}; LAST=null; $('ldHow').hidden=true;
    var A='법정상속분을 받으면', B='5억원 이하를 받으면', C='자녀만 상속받으면';
    function empty(){ $('cmp').innerHTML=S?li(A,'배우자 공제가 커짐','-')+li(B,'배우자 공제 5억원','-',1):li(C,'배우자 공제 없음','-',1); }
    if(o.est&&o.est<1e6){ empty(); show('입력 확인','상속재산은 원 단위로 넣어 주세요. 10억원이면 1,000,000,000입니다.',false); return; }
    if(!o.est||!o.kid){ empty(); show('0원',$('kid').value!==''&&!o.kid?'자녀가 없으면 상속인이 달라집니다. 상담으로 확인하세요.':!o.est?'자녀 수와 상속재산을 넣으면 바로 계산됩니다.':'자녀 수를 넣어 주세요.',false); return; }
    var r=calc(o), h=r.hi;
    if(!h.pay) show('0원',o.debt>o.est?'채무가 재산보다 많습니다. 상속포기나 한정승인 기한(3개월)부터 확인하세요.':'상속세가 나오지 않을 가능성이 높습니다. 부동산이 있다면 그래도 신고를 검토하세요.',true);
    else show((S&&r.lo.pay<h.pay?'최대 ':'약 ')+up(h.pay),S?(r.lo.pay===h.pay?'배우자가 더 많이 받으셔도 이 금액대에서는 공제가 5억원으로 같습니다.':r.lo.pay?'배우자가 얼마나 받는지에 따라 줄어들 수도 있습니다.':'배우자가 얼마나 받는지에 따라 0원이 될 수도 있습니다.'):'배우자가 안 계시면 공제가 5억원으로 줄어듭니다.'.replace('5억원',kor(h.lump)),true);
    $('cmp').innerHTML=S?li(A,'배우자 공제 '+kor(Math.floor(r.lo.s/1e4)*1e4),comma(r.lo.pay)+'원')+li(B,'배우자 공제 5억원',comma(h.pay)+'원',1):li(C,'일괄공제 '+kor(h.lump),comma(h.pay)+'원',1);
    var K=S?[r.lo,h]:[h];
    function row(t,f,m,c){ return '<tr'+(c?' class="total"':'')+'><th scope="row">'+t+'</th>'+K.map(function(k){var n=f(k);return '<td>'+(n?(m?'(-) ':'')+comma(n):'-')+'</td>'}).join('')+'</tr>'; }
    $('th').innerHTML='<tr><th scope="col"></th>'+(S?'<th scope="col">법정상속분</th><th scope="col">5억원 이하</th>':'<th scope="col">자녀만 상속</th>')+'</tr>';
    $('tb').innerHTML=row('상속재산',function(){return o.est})+row('채무',function(){return o.debt},1)+row('장례비',function(){return Math.min(5e6,Math.max(0,o.est-o.debt))},1)+row('일괄공제',function(k){return k.lump},1)+(S?row('배우자 공제',function(k){return k.s},1):'')+row('과세표준',function(k){return k.base})+row('산출세액',function(k){return k.tax})+row('신고 공제',function(k){return k.cr},1)+row('납부할 세금',function(k){return k.pay},0,1);
    $('ldHow').classList.toggle('n1',!S);
    $('ldHow').hidden=false; LAST={o:o,r:r};
  }
  function memo(){
    var s='[상속세 간단 계산기]\n배우자 '+(sp()?'있음':'없음')+(num('kid')?', 자녀 '+num('kid')+'명':'')+(num('est')?', 상속재산 '+kor(num('est')):'')+(num('debt')?', 채무 '+kor(num('debt')):'')+'\n';
    if(LAST) s+='예상 상속세: '+(LAST.r.lo&&LAST.r.lo.pay<LAST.r.hi.pay?kor(LAST.r.lo.pay)+' ~ ':'')+kor(LAST.r.hi.pay)+'\n';
    var p=picks(); if(p.length) s+='해당 사항: '+p.join(', ')+'\n'; return s;
  }
  document.addEventListener('click',function(e){ var a=e.target.closest&&e.target.closest('a[href^="/contact/"]'); if(!a||(!num('est')&&!picks().length)) return; try{ sessionStorage.setItem('tax939_prefill',JSON.stringify({svc:'양도·상속·증여세',memo:memo()})); }catch(_){} });
  ['est','debt'].forEach(function(id){ $(id).addEventListener('input',function(){fmt(this);run();}); });
  $('kid').addEventListener('input',function(){ this.value=this.value.replace(/[^0-9]/g,'').replace(/^0+(?=\d)/,'').slice(0,2); run(); });
  Array.prototype.forEach.call(document.querySelectorAll('input[name=sp]'),function(x){x.addEventListener('change',run)});
  Array.prototype.forEach.call(document.querySelectorAll('#ih .quick button'),function(b){b.addEventListener('click',function(){var id=b.parentNode.getAttribute('data-for'),el=$(id);el.value=b.hasAttribute('data-clear')?'':String(num(id)+Number(b.getAttribute('data-add')));fmt(el);run();exBtn();});});
  var IDS=['kid','est','debt'];
  function exBtn(t){ var any=IDS.some(function(id){return $(id).value!==''}); $('ex').textContent=any?'처음부터 다시':'예시로 보기'; $('exNote').textContent=t||(any?'':'어떤 결과가 나오나요?'); }
  $('ex').addEventListener('click',function(){ var any=IDS.some(function(id){return $(id).value!==''}), v=any?{}:{kid:2,est:15e8,debt:1e8}; IDS.forEach(function(id){$(id).value=v[id]===undefined?'':v[id]}); fmt($('est')); fmt($('debt')); if(any) Array.prototype.forEach.call(document.querySelectorAll('#ldCase input'),function(x){x.checked=false}); run(); exBtn(any?'':'예시 금액입니다.'); });
  $('ih').addEventListener('input',function(){exBtn()});
  run(); exBtn();
})();
