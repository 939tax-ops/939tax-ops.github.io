// 1:1 상담 신청 폼 — 구글폼(formResponse)으로 전송
(function(){
  var PAGES={'/':'첫 화면','/contact/':'상담 신청','/fees/':'수수료 안내','/services/bookkeeping/':'세무기장','/services/tax-filing/':'세금 신고대리','/services/capital-gains/':'양도소득세','/services/inheritance-tax/':'상속세','/services/gift-tax/':'증여세','/area/dongdaemun/':'동대문구 안내','/services/refund-claim/':'경정청구','/services/tax-audit/':'세무조사 대응','/services/tax-planning/':'절세상담','/calculators/amended-return/':'경정청구 확인 계산기'};
  function where(){ return (PAGES[location.pathname]||location.pathname)+' 페이지에서'; }
  document.querySelectorAll('form.lead').forEach(function(f){
    var cfg = {}; try { cfg = JSON.parse(f.getAttribute('data-cfg')) || {}; } catch(e) {}
    var msg = f.querySelector('.lf-msg'), btn = f.querySelector('.lf-btn');
    function say(t, ok){ msg.textContent = t; msg.className = 'lf-msg ' + (ok ? 'ok' : 'err'); }
    f.addEventListener('submit', function(ev){
      ev.preventDefault();
      var svc = f.querySelector('.lf-opts input:checked');
      var name = f.name.value.trim(), phone = f.phone.value.trim();
      if (!svc) return say('상담 분야를 선택해 주세요.');
      if (!name) return say('성함을 적어 주세요.');
      var isTel = /^[0-9\-+ ()]{9,20}$/.test(phone), isMail = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(phone);
      if (!isTel && !isMail) return say('전화번호나 이메일 주소를 확인해 주세요.');
      if (!f.a1.checked || !f.a2.checked) return say('개인정보 동의에 체크해 주세요.');
      if (!cfg.action) return say('신청 접수 연결을 준비 중입니다. 전화나 카카오톡으로 연락해 주세요.');
      var d = new FormData();
      d.append(cfg.service, (cfg.tag||'') + svc.value + ' · ' + where()); d.append(cfg.name, name); d.append(cfg.phone, phone);
      if (cfg.time) d.append(cfg.time, f.time.value || '상관없음');
      if (cfg.memo) d.append(cfg.memo, f.memo.value.trim());
      if (cfg.agree) d.append(cfg.agree, '동의');
      btn.disabled = true; say('보내는 중입니다…', true);
      fetch(cfg.action, {method:'POST', mode:'no-cors', body:d}).then(function(){
        f.reset(); btn.disabled = false;
        say('신청이 접수되었습니다. 확인 후 연락드리겠습니다.', true);
      }).catch(function(){
        btn.disabled = false; say('전송하지 못했습니다. 잠시 뒤 다시 시도하시거나 전화로 연락해 주세요.');
      });
    });
  });
})();

/* 전체 동의 ↔ 개별 동의 연동 (2026-10-14) */
document.querySelectorAll('form.lead').forEach(function(f){
  var all=f.querySelector('[data-all]'); if(!all) return;
  var items=[f.a1,f.a2].filter(Boolean);
  all.addEventListener('change',function(){ items.forEach(function(c){ c.checked=all.checked; }); });
  items.forEach(function(c){ c.addEventListener('change',function(){ all.checked=items.every(function(x){return x.checked;}); }); });
});

/* 계산기 → 상담 신청서 자동 채우기 (2026-10-20): 상담 분야·메모만 채움. 이름·연락처·동의는 본인이 직접 */
(function(){
  var p=null; try{ p=JSON.parse(sessionStorage.getItem('tax939_prefill')||'null'); sessionStorage.removeItem('tax939_prefill'); }catch(e){}
  if(!p) return; var f=document.getElementById('f-lc'); if(!f) return;
  var r=f.querySelector('.lf-opts input[value="'+String(p.svc||'').replace(/"/g,'')+'"]'); if(r) r.checked=true;
  if(f.memo && !f.memo.value && p.memo){
    f.memo.value=String(p.memo).slice(0,300); f.memo.rows=5;
    var n=document.createElement('small'); n.className='lf-prefill'; n.style.cssText='display:block;margin-top:6px;color:var(--sub);font-size:13px;line-height:1.5';
    n.textContent='위 내용은 계산기에서 자동으로 들어갔습니다. 그 아래에 궁금한 점을 자유롭게 이어서 적어 주세요.';
    f.memo.insertAdjacentElement('afterend',n);
  }
})();
