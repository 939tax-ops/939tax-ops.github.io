// 파는 해별 양도세 비교 계산기(2026-12-29) — 비사업용 토지(land) / 1세대 1주택(one). 화면은 _src/land-calc.html, _src/one-house-calc.html
// 세액 계산은 calc-cg.js의 __cgCalc 한 곳에서만 함(세율·공제율은 그 파일에서 고침)
// land: 2027년까지 종전 제104조①8(+10%)·제95조②표1 / 2028.1.1.부터 개정 제104조①8(+20%)·제95조④3(공제 배제). 양도소득세만(지방소득세 별도)
// one: 2027년 종전 제95조②표2 / 2028년·2029년부터 개정 제95조② 표1·표2, ⑤ 한도, 제103조① 단서. 지방소득세 포함
// 시행: 법률 제22151호 부칙 제1조1·제11조·제13조·제23조. 계산에 안 넣고 안내만: 2009.3.16.~2012.12.31. 취득 토지(법률 제9270호 부칙 제14조①)
(function(){
  var C=window.__cgCalc;
  function base(o){ return {exempt:false,heavy:0,live:0,sale:o.sale,buy:o.buy,cost:o.cost,hold:o.hold}; }
  function mix(a,b){ for(var k in b) a[k]=b[k]; return a; }
  var KIND={
    land:{ex:{hold:20,sale:5e8,buy:2e8},exText:'예시 금액입니다.',min:1e6,
      keys:['biz','now','y28'],from:'now',to:'y28',amt:'tax',name:'비사업용 토지 계산기',
      memo:function(r){return '양도세: 2027년까지 '+km(r.now.tax)+' / 2028년부터 '+km(r.y28.tax);},
      same:'2027년까지 팔 때와 세금이 같습니다.',diff:'2027년까지 팔 때와 비교한 금액입니다.',
      calc:function(o){ function f(nb,y){ return C(mix(base(o),{type:'land',nonbiz:nb,y28:y})); } return {biz:f(false,false),now:f(true,false),y28:f(true,true)}; }},
    one:{ex:{hold:10,live:2,sale:2e9,buy:1e9},exText:'예시 금액입니다.',min:1e7,
      keys:['y27','y28','y29'],from:'y27',to:'y29',amt:'total',name:'1주택 연도별 비교 계산기',
      memo:function(r){return '세금: 2027년 '+km(r.y27.total)+' / 2028년 '+km(r.y28.total)+' / 2029년부터 '+km(r.y29.total);},
      same:'2027년에 팔 때와 세금이 같습니다.',diff:'2027년에 팔 때와 비교한 금액입니다.',
      calc:function(o){ function f(y){ return C(mix(base(o),{type:'house',exempt:true,live:o.live,y27:true,yr:y})); } return {y27:f(2027),y28:f(2028),y29:f(2029)}; }}
  };
  window.__cmpCalc=function(k,o){return KIND[k].calc(o)};
  var $=function(id){return document.getElementById(id)}, F=$('ld'); if(!F) return;
  var T=KIND[F.getAttribute('data-kind')], ONE=T===KIND.one, K=T.keys, LAST=null;
  function num(id){var v=$(id).value.replace(/[^0-9]/g,'').slice(0,12);return v===''?0:Number(v);}
  function comma(n){return Math.round(n).toLocaleString('ko-KR');}
  function won(n){return comma(n)+'원';}
  function kor(n){ if(!n) return '0원'; var e=Math.floor(n/1e8),m=Math.floor((n%1e8)/1e4),w=Math.round(n%1e4),s=[]; if(e)s.push(comma(e)+'억'); if(m)s.push(comma(m)+'만'); if(w&&!e&&!m)s.push(comma(w)); return s.join(' ')+'원'; }
  function km(n){ return kor(Math.round(n/1e4)*1e4); }
  function full(n){ var w=n%1e4; return (n>=1e4?kor(n).replace(/원$/,''):'')+(w?(n>=1e4?' ':'')+comma(w):'')+'원'; }
  function man(n,minus){ var v=n/1e4, s=(v&&v<10)?(Math.round(v*10)/10).toLocaleString('ko-KR'):comma(v); return n?(minus?'(-) ':'')+s:'-'; }
  function fmt(el){ var v=el.value.replace(/[^0-9]/g,'').replace(/^0+(?=\d)/,'').slice(0,12); el.value=v?Number(v).toLocaleString('ko-KR'):''; var w=document.querySelector('.won[data-for="'+el.id+'"]'); if(w) w.textContent=v&&Number(v)?full(Number(v)):''; }
  function rate(r){ return r.rateNote.replace(' (더 큰 쪽)','').replace('기본세율 6~45%','6~45%').replace('기본세율 + 10%','16~55%').replace('기본세율 + 20%','26~65%'); }
  function lt(r){ return r.ltRate?Math.round(r.ltRate*100)+'%':'없음'; }
  function picks(){ return Array.prototype.filter.call(document.querySelectorAll('#ldCase input'),function(x){return x.checked}).map(function(x){return x.value}); }
  function row(t,f,c){ return '<tr'+(c?' class="'+c+'"':'')+'><th scope="row">'+t+'</th>'+K.map(function(k){return '<td>'+f(k)+'</td>'}).join('')+'</tr>'; }
  function show(big,sub,mini){ $('big').textContent=big; $('sub').textContent=sub; $('mini').hidden=!mini; $('miniPay').textContent=big; }
  function clear(txt){ K.forEach(function(k){ $('p-'+k).textContent=txt; $('s-'+k).textContent=$('s-'+k).getAttribute('data-d'); }); $('ldHow').hidden=true; LAST=null; }
  function blank(id){ return $(id).value===''&&$(id+'M').value===''; }
  function mon(id){ return num(id)*12+num(id+'M'); }
  function ym(id){ var y=num(id), m=num(id+'M'); return (y||!m?y+'년':'')+(m?(y?' ':'')+m+'개월':''); }
  function low(o){ return ONE&&o.live<2?' 취득 당시 조정대상지역이었다면 비과세가 안 될 수도 있습니다.':''; }  // 시행령 제154조①
  // 기간 확인. 1주택은 금액을 넣기 전에 공제율만 먼저 비교
  function terms(o){
    function stop(b,t){ clear('-'); show(b,t,b==='입력 확인'); return false; }
    if(ONE){ $('lbl').textContent='2029년부터 팔면 더 내는 세금'; $('rate').hidden=true; }
    if(num('holdM')>11||(ONE&&num('liveM')>11)) return stop('입력 확인','개월은 0부터 11까지 넣어 주세요.');
    if(blank('hold')||(ONE&&blank('live'))) return stop('0원',ONE?'보유기간과 거주기간을 넣으면 공제율부터 비교됩니다.':'보유기간과 금액을 넣으면 바로 비교됩니다.');
    if(ONE&&mon('live')>mon('hold')) return stop('입력 확인','거주기간이 보유기간보다 길 수 없습니다.');
    if(ONE&&o.hold<2) return stop('입력 확인','1세대 1주택 비과세는 2년 이상 보유가 기본 요건입니다.');
    if(ONE){ var r=T.calc({sale:20e8,buy:10e8,cost:0,hold:o.hold,live:o.live}), p=function(k){return Math.round(r[k].ltRate*100)+'%'};
      $('rate').innerHTML='공제율 <b>'+p('y27')+'</b> → 2029년부터 <b>'+p('y29')+'</b>'; $('rate').hidden=false; }
    if(o.sale&&o.buy){ if(o.sale<T.min) return stop('입력 확인','양도가액은 원 단위로 넣어 주세요. 5억원이면 500,000,000입니다.'); return true; }
    if(!ONE) return stop('0원','양도가액과 취득가액을 넣으면 바로 비교됩니다.');
    clear('-'); K.forEach(function(k){ $('p-'+k).textContent=p(k); });
    $('lbl').textContent='2027년 → 2029년부터 공제율';
    show(p('y27')+' → '+p('y29'),'양도가액과 취득가액을 넣으면 세금까지 비교됩니다.',false); return false;
  }
  function run(){
    var o={sale:num('sale'),buy:num('buy'),cost:num('cost'),hold:num('hold'),live:ONE?num('live'):0};  // 공제율·세율은 다 채운 햇수로 정함(개월은 입력 확인에만 씀)
    if(!terms(o)) return;
    if(ONE&&o.sale<=12e8){ clear('0원'); show('0원','12억원 이하로 팔면 비과세 요건을 갖춘 경우 양도세가 없습니다.'+low(o),true); return; }
    if(o.sale-o.buy-o.cost<=0){ clear('0원'); show('0원','양도차익이 없어 낼 양도세가 없습니다.',true); return; }
    var r=T.calc(o), A=T.amt, d=r[T.to][A]-r[T.from][A], cap=K.some(function(k){return r[k].capped});
    K.forEach(function(k){ $('p-'+k).textContent=won(r[k][A])+(r[k].capped?' 이상':''); $('s-'+k).textContent=(ONE?'공제율 '+(r[k].ltRate?lt(r[k]):'0%'):'세율 '+rate(r[k]).replace('단기 세율 ','')+', 공제 '+lt(r[k])); });
    show(cap&&!d?'확인 필요':cap?kor(Math.floor(d/1e4)*1e4)+' 이상':won(d),cap?'공제 한도에 걸려 세금이 더 많을 수도 있습니다. 상담으로 확인하세요.':(d?T.diff:T.same)+low(o),true);
    $('tb').innerHTML=row('양도차익',function(k){return man(r[k].gain)})+
      (ONE?row('12억 초과분',function(k){return man(r[k].taxGain)}):'')+
      row(ONE?'공제율':'세율',function(k){return ONE?(r[k].ltRate?lt(r[k]):'-'):rate(r[k])})+
      row(ONE?'공제 금액':'장기보유 공제',function(k){return man(r[k].lt,1)})+
      row('기본공제',function(k){return man(Math.min(r[k].ded,r[k].income),1)})+
      row('과세표준',function(k){return man(r[k].base)})+
      (ONE?row('양도소득세',function(k){return man(r[k].tax)})+row('지방소득세',function(k){return man(r[k].local)}):'')+
      row(ONE?'합계':'양도소득세',function(k){return man(r[k][A])},'total');
    $('ldHow').hidden=false; LAST={o:o,r:r};
  }
  function memo(){
    var p=picks(), s='['+T.name+']\n';
    var a=[]; if(!blank('hold')) a.push('보유기간 '+ym('hold')); if(ONE&&!blank('live')) a.push('거주기간 '+ym('live'));
    if(num('sale')) a.push('양도가액 '+kor(num('sale'))); if(num('buy')) a.push('취득가액 '+kor(num('buy'))); if(num('cost')) a.push('필요경비 '+kor(num('cost')));
    if(a.length) s+=a.join(', ')+'\n';
    if(LAST) s+=T.memo(LAST.r)+'\n';
    if(p.length) s+='해당 사항: '+p.join(', ')+'\n';
    return s;
  }
  // 상담 신청서로 넘어갈 때 분야·내용을 미리 채움(브라우저 안에서만, 개인정보 없음)
  document.addEventListener('click',function(e){ var a=e.target.closest&&e.target.closest('a[href^="/contact/"]'); if(!a||(!num('sale')&&!picks().length)) return; try{ sessionStorage.setItem('tax939_prefill',JSON.stringify({svc:'양도·상속·증여세',memo:memo()})); }catch(_){} });
  ['sale','buy','cost'].forEach(function(id){ $(id).addEventListener('input',function(){fmt(this);run();}); });
  (ONE?['hold','holdM','live','liveM']:['hold','holdM']).forEach(function(id){ $(id).addEventListener('input',function(){ this.value=this.value.replace(/[^0-9]/g,'').replace(/^0+(?=\d)/,'').slice(0,2); run(); }); });
  Array.prototype.forEach.call(document.querySelectorAll('#ld .quick button'),function(b){b.addEventListener('click',function(){var id=b.parentNode.getAttribute('data-for'),el=$(id);el.value=b.hasAttribute('data-clear')?'':String(num(id)+Number(b.getAttribute('data-add')));fmt(el);run();});});
  // 예시로 보기 ↔ 처음부터 다시
  var IDS=ONE?['hold','holdM','live','liveM','sale','buy','cost']:['hold','holdM','sale','buy','cost'];
  function exBtn(txt){ var any=IDS.some(function(id){return $(id).value!==''}); $('ex').textContent=any?'처음부터 다시':'예시로 보기'; $('exNote').textContent=txt||(any?'':'어떤 결과가 나오나요?'); }
  function fill(v){ IDS.forEach(function(id){ $(id).value=v[id]===undefined?'':v[id]; }); ['sale','buy','cost'].forEach(function(id){fmt($(id));}); run(); }
  $('ex').addEventListener('click',function(){ var any=IDS.some(function(id){return $(id).value!==''}); fill(any?{}:T.ex); if(any) Array.prototype.forEach.call(document.querySelectorAll('#ldCase input'),function(x){x.checked=false}); exBtn(any?'':T.exText); });
  $('ld').addEventListener('input',function(){exBtn()}); $('ld').addEventListener('click',function(e){ if(e.target.closest('.quick')) exBtn(); });
  run(); exBtn();
})();
