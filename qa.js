// 세무 Q&A 목록: 종류별 칩 필터 + 더 보기
(function(){
  var PAGE = 9;
  var chips = document.querySelectorAll('.qchips button');
  var cards = Array.prototype.slice.call(document.querySelectorAll('.qa-feed .qcard'));
  var more = document.querySelector('.qa-more'), none = document.querySelector('.qa-none');
  var cur = 'all', shown = PAGE;
  var vs = Array.prototype.slice.call(document.querySelectorAll('.vstrip .vcard')), vopen = false;
  var strip = document.querySelector('.vstrip'), vbtn = null;
  if (strip && vs.length) {
    var vw = document.createElement('div'); vw.className = 'qa-more-wrap'; vw.style.margin = '14px 0 0';
    vbtn = document.createElement('button'); vbtn.type = 'button'; vbtn.className = 'qa-more';
    vw.appendChild(vbtn); strip.appendChild(vw);
    vbtn.addEventListener('click', function(){
      vopen = !vopen; render();
      if (!vopen) strip.scrollIntoView({block: 'nearest'});
    });
  }
  function render(){
    var hit = cards.filter(function(c){ return cur === 'all' || c.getAttribute('data-t') === cur; });
    cards.forEach(function(c){ c.hidden = true; });
    hit.forEach(function(c, i){ c.hidden = i >= shown + 1; });
    var rest = hit.length - (shown + 1);
    more.hidden = rest <= 0;
    if (rest > 0) more.textContent = '글 ' + rest + '개 더 보기';
    none.hidden = hit.length > 0; if (!none.hidden) none.textContent = '이 분류의 글은 준비 중입니다.';
    chips.forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-f') === cur); });
    // 영상 줄도 같은 분류로 거르기: 처음엔 폰 2개·PC 4개만, 버튼(▼/▲)으로 펼치고 접기. 없으면 줄 숨김(2026-10-14, 12-06 펼치기 추가)
    // 영상은 보조 분류(topic2)까지 data-t에 공백으로 들어감(2026-12-06)
    var vmax = window.matchMedia('(max-width:760px)').matches ? 2 : 4;
    var vhit = vs.filter(function(v){ return cur === 'all' || (' ' + v.getAttribute('data-t') + ' ').indexOf(' ' + cur + ' ') >= 0; });
    vs.forEach(function(v){ v.hidden = true; });
    vhit.forEach(function(v, i){ v.hidden = !vopen && i >= vmax; });
    if (strip) strip.hidden = vhit.length === 0;
    if (vbtn) {
      vbtn.parentNode.hidden = vhit.length <= vmax;
      vbtn.textContent = vopen ? '영상 접기 ▲' : '영상 ' + (vhit.length - vmax) + '개 더 보기 ▼';
      vbtn.setAttribute('aria-expanded', vopen ? 'true' : 'false');
    }
  }
  chips.forEach(function(b){ b.addEventListener('click', function(){
    cur = b.getAttribute('data-f'); shown = PAGE; vopen = false;
    history.replaceState(null, '', cur === 'all' ? location.pathname : '#' + cur); render();
  }); });
  more.addEventListener('click', function(){ shown += PAGE; render(); });
  var h = location.hash.slice(1);
  if (h && document.querySelector('.qchips button[data-f="' + h + '"]')) cur = h;
  render();
})();
