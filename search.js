// 세무 Q&A 검색 — 일상어 문장도 세법 용어로 풀어서 찾음
(function(){
  var box=document.querySelector('[data-search]'); if(!box) return;
  var input=box.querySelector('input'), btn=box.querySelector('button'), out=box.querySelector('.search-out'), data=null;
  if(window.matchMedia&&matchMedia('(max-width:760px)').matches&&input.placeholder.length>18) input.placeholder='예: 부모님께 1억';   // 휴대폰에서 예시 문구가 잘리지 않게
  // 일상 표현 → 검색에 쓸 세법 용어 (왼쪽 말이 들어 있으면 오른쪽 말도 함께 찾음)
  var SYN=[
    [['증여','물려','받았','받은','받으','줬','주려','주고','주면','주시','주신','준다','줄건','드렸','넣어','입금','드렸','드리','넘겨','넘기','이체','송금','보내','용돈','생활비','결혼자금','전세자금','집값','보태','지원'],['증여']],
    [['부모','엄마','아빠','어머니','아버지','부모님','친정'],['부모','직계존속']],
    [['할머니','할아버지','조부모','외할','손주','손자','손녀'],['조부모','손자녀','세대생략']],
    [['아내','남편','배우자','와이프','신랑','부인'],['배우자']],
    [['아들','딸','자녀','자식','아이','애들','애한테'],['자녀']],
    [['시부모','시어머니','시아버지','시댁','장인','장모','처가','며느리','사위','형제','동생','언니','오빠','누나','형한테','삼촌','이모','고모','친척'],['친족']],
    [['결혼','혼인','웨딩','신혼','출산','아기','애기','낳','출생'],['혼인','출산']],
    [['한도','얼마까지','면제','비과세','세금없','세금안','안내도','안내','공제','괜찮'],['한도','공제']],
    [['10년','십년','여러번','나눠','나누어','분할','매년','합산'],['10년','합산']],
    [['미성년','미성년자','어린','초등','중학','고등','학생'],['미성년']],
    [['상속','돌아가','사망','유산','물려받','장례'],['상속']],
    [['팔','매도','매매','양도','처분'],['양도']],
    [['집','아파트','주택','빌라','오피스텔','상가','토지','땅','부동산'],['주택','부동산']],
    [['환급','돌려받','더냈','더낸','많이냈','많이낸','잘못냈','잘못낸','빠뜨','누락','놓친','못받'],['경정청구','환급']],
    [['기한','언제까지','마감','날짜','신고일'],['기한','신고']],
    [['세무조사','조사','소명','해명','통지'],['세무조사']],
    [['사업자','가게','장사','창업','개업','쇼핑몰','프리랜서'],['사업자']],
    [['장부','기장','세무사','맡기'],['기장']],
    [['세율','몇퍼','퍼센트','%','얼마나'],['세율']],
    [['부가세','부가가치세','부가','매입세액','매출세액','세금계산서','계산서','간이과세','간이','일반과세','예정고지','예정신고','확정신고','매입','매출'],['부가가치세','부가세','매입세액','간이과세']],
    [['종소세','종합소득세','소득세','5월','오월','종합소득','사업소득','필요경비','경비처리','비용처리'],['종합소득세','소득세','필요경비']],
    [['양도세','양도소득세','장특','장기보유'],['양도','양도소득세','장기보유특별공제']],
    [['상증세','상속증여','상속세','증여세'],['상속','증여']],
    [['법인세','주식회사','법인설립','법인전환','법인사업자'],['법인세','법인전환','법인설립','법인사업자']],
    [['원천세','원천징수','3.3','삼점삼','2.2','인건비','급여','월급','일용','알바','아르바이트','프리랜서'],['원천세','인건비','프리랜서']],
    [['4대보험','사대보험','국민연금','건강보험','고용보험','산재','퇴사','입사','정산'],['4대보험','건강보험']],
    [['연말정산','소득공제','세액공제','월세','의료비','교육비','기부금','연금저축'],['연말정산','공제']],
    [['종부세','종합부동산세','재산세','취득세','지방세','보유세'],['지방세','종합부동산세','취득세']],
    [['가산세','과태료','늦게','지연','미신고','무신고','기한후'],['가산세','신고']],
    [['기장료','수수료','보수','비용','가격','견적'],['기장료','보수']],
    [['창업','세액감면','감면','중소기업'],['창업','세액감면']],
    [['퇴직금','퇴직','퇴직소득'],['퇴직']],
    [['근로장려금','자녀장려금','장려금'],['근로장려금','장려금']],
    // 2026.10.14 추가: 줄임말·일상어·안내 페이지
    [['오시는길','오는길','위치','주소','주차','찾아가','길찾','방문','지도'],['오시는','주차','위치','주소']],
    [['연락처','전화번호','전화','카톡','카카오','이메일','메일','문의','예약'],['문의','연락처','카카오톡']],
    [['계산기','계산','얼마나와','얼마나오','얼마나올'],['계산기']],
    [['다주택','2주택','3주택','두채','세채','두개','중과'],['다주택','중과','2주택']],
    [['1주택','1세대','한채','일시적'],['1주택','1세대','비과세']],
    [['현금영수증','신용카드','체크카드','카드','사업용카드'],['신용카드','현금영수증','카드']],
    [['사업자등록','개업','폐업','업종','휴업'],['사업자등록','폐업','업종']],
    [['홈택스','손택스'],['홈택스']],
    [['실수령','세후','세전','월급','연봉'],['실수령액','급여','4대보험']],
    [['해외주식','미국주식','주식','코인','가상자산'],['주식','해외주식']],
    [['로또','복권','당첨'],['당첨금','기타소득']],
    [['수정신고','정정','고치','잘못신고'],['수정신고','경정청구']],
    [['유튜버','유튜브','크리에이터','인플루언서','블로거'],['유튜버','크리에이터','1인']],
    [['중고','당근','번개장터','중고거래'],['중고거래']],
    [['기한후','늦게신고','신고안','안했'],['기한후','가산세']]
  ];
  // 자주 찾는 단어 → 먼저 보여 줄 페이지 순서(2026-12-27). 더 긴 단어가 걸리면 짧은 단어는 무시. '='로 시작하면 그 단어만 쳤을 때
  // q=세무 Q&A, v=영상, s=업무 안내, c=계산기
  var BEST=[
    ['상속서류,상속세서류,상속필요서류,상속세필요서류,상속세신고서류,상속세신고필요서류,상속준비서류,안심상속,원스톱','s:inheritance-tax q:inheritance-filing-schedule c:inheritance-tax'],
    ['증여서류,증여세서류,증여필요서류,증여세필요서류,증여세신고서류,증여세신고필요서류,증여준비서류','s:gift-tax q:gift-tax-limit c:gift-tax'],
    ['필요서류,준비서류,준비물,=서류','s:inheritance-tax s:gift-tax s:bookkeeping /contact/'],
    ['카드소득공제,신용카드공제,신용카드소득공제,체크카드공제,연말카드,카드공제','q:credit-card-deduction-year-end-spending q:year-end-settlement-prep'],
    ['증여,증여세,면제한도,증여공제,비과세증여,가족증여,자녀증여,증여한도','c:gift-tax q:gift-tax-limit v:child-gift-methods s:gift-tax q:gift-detection-routes'],
    ['현금증여,주식증여,미성년,적금,유기정기금','v:child-gift-methods q:gift-tax-limit c:gift-tax'],
    ['배우자증여,부부증여,부부간','q:gift-tax-limit c:gift-tax'],
    ['축의금,결혼식','q:wedding-gift-money v:family-gift-misconceptions q:marriage-gift-deduction'],
    ['결혼,혼인,신혼,출산,혼수','q:marriage-gift-deduction c:gift-tax q:wedding-gift-money v:family-gift-misconceptions'],
    ['차용증,무이자,이자없이,돈빌,돈을빌,빌려,빌린,빌릴,빌리,돈거래,금전거래,금전대차','q:family-loan-promissory-note v:family-loan-interest-free-limit v:family-gift-misconceptions'],
    ['자금출처,자금조달,소명,해명','q:debt-repayment-explanation-notice q:loan-repayment-gift-presumption q:income-expenditure-analysis q:gift-detection-routes s:tax-audit'],
    ['대출상환,빚,대신갚,대출','q:loan-repayment-gift-presumption q:debt-repayment-explanation-notice'],
    ['용돈,생활비,세뱃돈','q:holiday-allowance-gift-tax v:family-gift-misconceptions q:gift-tax-limit'],
    ['전세자금,전세금지원','q:marriage-gift-deduction v:family-gift-misconceptions q:gift-tax-limit c:gift-tax'],
    ['계좌이체,통장,송금,이체','q:gift-detection-routes q:holiday-allowance-gift-tax v:family-gift-misconceptions'],
    ['손주,손자,손녀,할머니,할아버지,조부모,세대생략','q:grandchild-gift-surcharge q:gift-tax-limit c:gift-tax'],
    ['며느리,사위,시부모,=장인,장인어른,장모,형제,남매,친척,삼촌,이모,조카,친구','q:gift-deduction-by-relationship q:gift-tax-limit c:gift-tax'],
    ['가족매매,저가양도,저가매매,가족간매매,직거래','q:family-direct-property-deal v:parent-house-gift-inherit-sale'],
    ['상속,상속세,상속공제,유산','q:inheritance-tax-exemption-prior-gift q:inheritance-filing-schedule q:inheritance-lump-sum-deduction v:seoul-one-house-inheritance-tax s:inheritance-tax'],
    ['상속세면제,상속세한도,상속면제,일괄공제,상속세공제','q:inheritance-lump-sum-deduction q:inheritance-tax-exemption-prior-gift v:inheritance-exemption-limit-prior-gift v:inheritance-under-exemption-why-file'],
    ['배우자상속,배우자공제','q:spouse-inheritance-deduction-limit q:inheritance-death-order-tax-gap'],
    ['상속세신고,상속신고,사망신고,돌아가,사망,장례','q:inheritance-filing-schedule q:inheritance-lump-sum-deduction q:pre-death-cash-withdrawal q:inheritance-tax-exemption-prior-gift'],
    ['상속포기,한정승인,상속등기','q:inheritance-filing-schedule s:inheritance-tax'],
    ['상속주택,상속받은집,상속받은아파트','q:shared-inherited-house-minor-share q:inherited-property-appraisal-value v:inheritance-zero-tax-appraisal'],
    ['동거주택','q:cohabiting-house-deduction-daughter-in-law v:seoul-one-house-inheritance-tax'],
    ['사전증여,미리증여','q:inheritance-tax-exemption-prior-gift v:inheritance-exemption-limit-prior-gift'],
    ['사망보험금,생명보험금,보험금,종신보험,생명보험,보험금상속,보험금상속세,상속보험금,상속세보험금,보험금증여세','q:death-insurance-payout-inheritance-tax q:inheritance-lump-sum-deduction s:inheritance-tax'],
    ['다주택환급,중과환급,다주택중과환급,다주택양도세환급','v:multi-home-surcharge-relief-refund c:capital-gains s:capital-gains'],
    ['장기거주,장기거주공제,장기거주소득공제','c:one-house-capital-gains q:one-house-long-term-deduction-reform q:long-term-holding-deduction-limit'],
    ['유족연금','q:national-pension-death-benefit-inheritance'],
    ['감정평가,감정가,시가,기준시가','q:inherited-property-appraisal-value q:nts-appraisal-reassessment v:inheritance-zero-tax-appraisal'],
    ['공시가격,공시지가','q:comprehensive-real-estate-tax-threshold q:nts-appraisal-reassessment q:inherited-property-appraisal-value'],
    ['양도,양도세,양도소득세,집팔,아파트팔,매도,매매,부동산매매,부동산세금','c:capital-gains q:capital-gains-tax-calculation-steps q:capital-gains-filing-deadline s:capital-gains'],
    ['비과세,1주택,1세대,한채,거주요건,보유기간,실거주','c:capital-gains c:one-house-capital-gains q:final-one-house-holding-period-reset q:long-term-holding-deduction-limit q:multi-family-house-four-floors'],
    ['2주택,일시적,갈아타기,이사,대체주택','q:temporary-two-houses-after-three-houses v:temporary-two-houses-three-houses q:final-one-house-holding-period-reset c:capital-gains'],
    ['다주택,3주택,중과,주택수','c:capital-gains v:multi-home-surcharge-relief-refund q:temporary-two-houses-after-three-houses q:final-one-house-holding-period-reset q:officetel-house-count q:pre-sale-right-acquisition-date'],
    ['장특,장기보유,장특공,장특공제','c:one-house-capital-gains q:long-term-holding-deduction-limit q:one-house-long-term-deduction-reform c:capital-gains'],
    ['분양권,청약,당첨일','q:pre-sale-right-acquisition-date'],
    ['오피스텔','q:officetel-house-count'],
    ['다가구,원룸,빌라,다세대','q:multi-family-house-four-floors c:capital-gains'],
    ['중개수수료,복비,양도비','q:capital-gains-tax-calculation-steps c:capital-gains s:capital-gains'],
    ['농지,자경,논밭','q:inherited-farmland-self-cultivation-exemption c:capital-gains'],
    ['비사업용,시골땅,농사안,나대지,임야,잡종지','c:non-business-land c:capital-gains s:capital-gains'],
    ['상가,토지,땅','c:capital-gains c:non-business-land q:capital-gains-tax-calculation-steps s:capital-gains'],
    ['임대사업자,임대등록,임대주택,자동말소','q:auto-cancelled-rental-residence-exemption q:officetel-house-count'],
    ['월세공제,월세세액공제,=월세,월세환급','q:monthly-rent-tax-credit c:amended-return q:employee-housing-support'],
    ['취득세,집살,집사면,주택구입,생애최초,첫집,내집마련','c:acquisition-tax q:first-home-acquisition-tax-exemption'],
    ['종부세,종합부동산세,재산세,보유세,공동명의','q:comprehensive-real-estate-tax-threshold'],
    ['필요경비,경비,비용처리,경비처리','q:estimated-expense-rate-tax-gap q:family-payroll-necessary-expense q:input-vat-non-deduction q:business-credit-card-hometax'],
    ['경비율,단순경비율,기준경비율,추계,무기장','q:estimated-expense-rate-tax-gap q:startup-tax-reduction-estimated-filing'],
    ['종소세,종합소득세,종합소득,소득세,5월신고','s:tax-filing q:first-year-business-loss q:estimated-expense-rate-tax-gap v:sole-proprietor-first-year-tax q:academy-tax-filing'],
    ['적자,결손,손실','q:first-year-business-loss'],
    ['프리랜서,3.3,삼점삼,2.2,원천세,원천징수','c:freelancer-withholding q:freelancer-withholding-rate-cut v:freelancer-33-to-22 q:freelancer-33-employee-reclassification'],
    ['알바,아르바이트,일용직,직원,인건비,직원채용','q:freelancer-33-employee-reclassification c:four-insurance c:freelancer-withholding q:mid-month-resignation-social-insurance'],
    ['유튜버,유튜브,애드센스,크리에이터,인플루언서,블로그수익,블로거,협찬','q:creator-adsense-zero-rate q:creator-startup-tax-reduction'],
    ['쿠팡,스마트스토어,온라인판매,쇼핑몰,오픈마켓,통신판매,이커머스,전자상거래,셀러,네이버스토어,11번가,지마켓','q:openmarket-settlement-sales v:online-seller-tax q:simplified-vs-general-taxpayer'],
    ['중고,당근,번개장터,리셀','q:secondhand-sales-tax'],
    ['음식점,식당,카페,미용실,네일,술집,영업신고','q:business-registration-document-exemption v:before-business-registration v:sole-proprietor-first-year-tax'],
    ['학원,교습소,과외,공부방,사업장현황','q:academy-tax-filing'],
    ['꽃집,화원,=면세,면세품,면세사업','q:flower-shop-vat'],
    ['병원비,간병비','q:parent-medical-expense-deduction'],
    ['부가세,부가가치세','s:tax-filing v:vat-why-high q:vat-preliminary-notice q:simplified-taxpayer-january-vat-filing q:simplified-vs-general-taxpayer'],
    ['부가세언제,부가세신고,부가가치세신고,부가세기한,부가세납부,부가가치세신고기간','q:vat-preliminary-notice q:simplified-taxpayer-january-vat-filing c:filing-deadline s:tax-filing'],
    ['예정고지,4월부가세,10월부가세','q:vat-preliminary-notice'],
    ['간이과세,=간이,간이사업자,일반과세','q:simplified-vs-general-taxpayer v:simplified-vs-general q:simplified-taxpayer-january-vat-filing q:simplified-taxpayer-tax-invoice'],
    ['세금계산서,계산서','q:simplified-taxpayer-tax-invoice q:input-vat-non-deduction'],
    ['매입세액,불공제,접대비,업무추진비,승용차,차량,자동차,법인차량,업무용승용차','q:input-vat-non-deduction q:business-credit-card-hometax v:vat-why-high'],
    ['카드매출,발행세액공제,발행공제','q:credit-card-issuance-tax-credit'],
    ['사업용카드,사업자카드,법인카드,홈택스','q:business-credit-card-hometax'],
    ['신용카드,체크카드,현금영수증','q:credit-card-deduction-year-end-spending q:year-end-settlement-prep q:business-credit-card-hometax q:credit-card-issuance-tax-credit'],
    ['사업자등록,사업자등록증,업종코드,개업,사업시작','v:before-business-registration q:business-registration-document-exemption v:sole-proprietor-first-year-tax c:filing-deadline'],
    ['창업,스타트업','v:before-business-registration q:year-end-business-start-tax q:startup-tax-reduction-estimated-filing q:business-registration-document-exemption c:amended-return'],
    ['창업감면,창업중소기업,청년창업,창업세액감면,세액감면','q:startup-tax-reduction-estimated-filing c:amended-return q:year-end-business-start-tax q:startup-tax-reduction-estimated-filing v:young-startup-age-military q:creator-startup-tax-reduction'],
    ['12월,연말개업,연말창업','v:december-business-start q:year-end-business-start-tax'],
    ['개인사업자,사장님,자영업','v:sole-proprietor-first-year-tax c:bookkeeping-fee v:before-business-registration q:sole-proprietor-vs-corporation'],
    ['법인,법인전환,법인사업자,법인세,법인설립,주식회사,대표자급여,대표급여,대표이사,가지급금,배당','q:sole-proprietor-vs-corporation v:corporation-first-year-tax c:bookkeeping-fee s:bookkeeping'],
    ['가족급여,가족직원,배우자급여,가족월급','q:family-payroll-necessary-expense'],
    ['복식부기,간편장부,장부','q:double-entry-bookkeeping-threshold s:bookkeeping c:bookkeeping-fee'],
    ['기장,기장료,기장대행,세무대리,세무사비용,세무사수수료,세무사추천,세무사변경,기장수수료','c:bookkeeping-fee /fees/ s:bookkeeping q:double-entry-bookkeeping-threshold'],
    ['수수료,비용얼마,=가격,=비용,=견적,상담비,상담료,신고대행비,신고비용','/fees/ c:bookkeeping-fee s:tax-planning'],
    ['=상담,상담예약,세무상담,상담신청,=문의,무료상담,전화번호,연락처,카톡,이메일','/contact/ s:tax-planning /fees/ /location/'],
    ['경정청구,환급,돌려받,놓친세금,세금환급,많이낸,더낸','c:amended-return v:amended-return-refund s:refund-claim'],
    ['특별세액감면,고용증대,통합고용,고용세액','c:amended-return v:amended-return-refund s:refund-claim'],
    ['연말정산,13월','q:year-end-settlement-prep q:parent-dependent-deduction-living-apart q:monthly-rent-tax-credit q:year-end-tax-overclaim-amended-return c:amended-return'],
    ['부양가족,인적공제,부모님공제','q:parent-dependent-deduction-living-apart q:year-end-tax-overclaim-amended-return c:amended-return'],
    ['의료비,교육비,기부금,과다공제','q:year-end-tax-overclaim-amended-return q:year-end-settlement-prep'],
    ['연금저축,irp,퇴직연금','q:year-end-settlement-prep q:retirement-income-tax'],
    ['퇴직금,퇴직소득,퇴직','q:retirement-income-tax q:mid-month-resignation-social-insurance'],
    ['4대보험,사대보험,건강보험,건보료,고용보험,산재,국민연금,퇴사,입사','c:four-insurance q:mid-month-resignation-social-insurance q:sole-proprietor-vs-corporation'],
    ['실수령,월급,연봉,급여,세후,세전','c:four-insurance q:mid-month-resignation-social-insurance q:employee-housing-support'],
    ['근로장려금,장려금','q:eitc-semiannual-application'],
    ['해외주식,미국주식,서학개미,=주식,주식양도,주식양도세,해외주식양도세,주식양도소득세','q:overseas-stock-capital-gains c:filing-deadline'],
    ['로또,복권,당첨금,경품,기타소득','q:lottery-prize-tax'],
    ['세무조사,=조사,국세청연락','s:tax-audit q:loan-repayment-gift-presumption q:income-expenditure-analysis q:gift-detection-routes q:tax-assessment-period'],
    ['가산세,기한후,늦게신고,무신고,신고안','q:late-filing-penalty c:filing-deadline q:tax-assessment-period'],
    ['제척기간,시효,몇년지나','q:tax-assessment-period'],
    ['신고기한,신고기간,=기한,=일정,=신고,언제까지,세무일정','c:filing-deadline q:capital-gains-filing-deadline q:inheritance-filing-schedule q:vat-preliminary-notice s:tax-filing'],
    ['연부연납,물납','q:inheritance-death-order-tax-gap v:seoul-one-house-inheritance-tax'],
    ['해외송금,비거주자,해외거주,유학,해외사는','q:nonresident-gift-tax-payment v:nonresident-child-gift-tax-parent-payment q:overseas-korean-property-sale-certificate'],
    ['외국인,재외국민,영주권,교포','q:overseas-korean-property-sale-certificate v:overseas-korean-property-sale'],
    ['이혼','q:gift-deduction-by-relationship'],
    ['절세,세금줄','s:tax-planning v:vat-why-high c:amended-return q:sole-proprietor-vs-corporation'],
    ['=세금,=세무,=세무사,=국세청','s:tax-planning s:tax-filing /fees/ c:filing-deadline v:sole-proprietor-first-year-tax'],
    ['=부동산,=아파트,=주택,=집','c:capital-gains c:acquisition-tax q:comprehensive-real-estate-tax-threshold q:capital-gains-tax-calculation-steps q:family-direct-property-deal'],
    ['=자녀,=아들,=딸,=부모님,=부모','c:gift-tax q:gift-tax-limit v:child-gift-methods q:family-loan-promissory-note v:parent-house-gift-inherit-sale'],
    ['청량리,동대문,중랑구,주차,위치,오시는,주소,찾아가','/location/ /contact/ /about/'],
    ['김태형,세친구,대표세무사,마을세무사,세무회계택','/about/ /contact/ /location/']
  ];
  // 아직 딱 맞는 글이 없는 단어 → 가까운 안내를 보여 주고, 그렇다고 한 줄로 밝힘. 글을 새로 쓰면 여기서 빼고 BEST로 옮길 것
  var NEAR=[
    ['유류분,유언,유언장,신탁','s:inheritance-tax q:inheritance-filing-schedule /contact/'],
    ['가업승계,가업상속','s:inheritance-tax s:tax-planning /contact/'],
    ['부담부증여,부담부','v:parent-house-gift-inherit-sale q:capital-gains-filing-deadline s:gift-tax'],
    ['위자료,재산분할','s:tax-planning s:capital-gains /contact/'],
    ['재개발,재건축,입주권,조합원,분담금','s:capital-gains q:final-one-house-holding-period-reset c:capital-gains'],
    ['공공기관이전,지방이전,혁신도시','s:capital-gains q:temporary-two-houses-after-three-houses c:capital-gains'],
    ['신생아','c:acquisition-tax q:first-home-acquisition-tax-exemption'],
    ['간주임대료,주택임대,임대소득,월세수입,상가임대,전세보증금,임대료','s:tax-filing s:tax-planning /contact/'],
    ['금융소득,배당소득,이자소득,isa,금투세','s:tax-filing s:tax-planning /contact/'],
    ['코인,비트코인,가상자산,가상화폐','s:tax-planning /contact/'],
    ['투잡,부업,겸업,n잡','c:freelancer-withholding s:tax-filing q:creator-adsense-zero-rate'],
    ['직구,구매대행,위탁판매,무재고,해외판매,수출','v:online-seller-tax q:openmarket-settlement-sales s:tax-filing'],
    ['인테리어업,건설업,=인테리어,공인중개사,부동산중개,중개업,배달,배달대행,대리운전,펜션,숙박,에어비앤비,민박','v:before-business-registration s:bookkeeping c:bookkeeping-fee'],
    ['병원개원,=병원,치과,한의원,약국','s:bookkeeping c:bookkeeping-fee /contact/'],
    ['가수금','q:sole-proprietor-vs-corporation v:corporation-first-year-tax s:bookkeeping'],
    ['리스,렌트카,감가상각,통신비,경조사,간이영수증,증빙,영수증','q:input-vat-non-deduction q:business-credit-card-hometax s:bookkeeping'],
    ['삼쩜삼,자비스,세금환급앱','c:amended-return v:amended-return-refund s:refund-claim'],
    ['연구개발,rnd,r&d,벤처','s:refund-claim c:amended-return /contact/'],
    ['피부양자','q:mid-month-resignation-social-insurance c:four-insurance'],
    ['체납,연체,분납,납부유예,압류,독촉','q:late-filing-penalty s:tax-planning /contact/'],
    ['폐업,휴업,권리금','s:tax-filing /contact/ q:simplified-taxpayer-january-vat-filing'],
    ['불복,심판청구,이의신청','s:tax-audit /contact/']
  ];
  var DIR={q:'/qa/',v:'/video/',s:'/services/',c:'/calculators/'};
  function urls(t){ return t.split(' ').map(function(x){ return x.charAt(0)==='/'?x:DIR[x.charAt(0)]+x.slice(2)+'/'; }); }
  function picks(q){ // 걸린 단어 중 다른 걸린 단어 안에 포함된 짧은 것은 버림
    var f=norm(q).replace(/거주소득/g,'거주 소득').replace(/[?!.]+$/,'').replace(/([여속도득가])새/g,'$1세'), hits=[];
    [[BEST,0],[NEAR,1]].forEach(function(T){ T[0].forEach(function(e){ e[0].split(',').forEach(function(k){
      var ex=k.charAt(0)==='='; if(ex) k=k.slice(1);
      if(ex?f===k:f.indexOf(k)>=0) hits.push({k:k,u:urls(e[1]),near:T[1]}); }); }); });
    if(/부모|엄마|아빠|어머니|아버지|아들|딸|자녀|자식|남편|아내|와이프|배우자|가족/.test(f) && /받으|받은|받았|받을|줬|줄|주면|주려|주고|드리|드렸|보태|넘겨|물려|준돈|준다|보냈|보낸|보냄|보내|입금/.test(f) && !/상속|환급|공제/.test(f)) hits.push({k:'증여',u:urls(BEST[0][1]),near:0});
    if(/상속/.test(f) && /팔|매도|양도/.test(f)) hits.push({k:'상속주택매도',u:urls('q:inherited-property-appraisal-value v:inheritance-zero-tax-appraisal q:shared-inherited-house-minor-share c:capital-gains q:inherited-farmland-self-cultivation-exemption'),near:0});
    return hits.filter(function(h){ return !hits.some(function(o){ return o.k.length>h.k.length && o.k.indexOf(h.k)>=0; }); });
  }
  var PARTICLE=/(에게서|한테서|으로부터|로부터|에게|한테|께서|께|에서|관련|이나|으로|로|은|는|이|가|을|를|의|에|도|만|랑|이랑|하고|와|과|나|요|죠|나요|까요|는데|인데)$/;
  var STOP={'어떻게':1,'어떡':1,'되나':1,'되나요':1,'하나':1,'하나요':1,'인가':1,'인가요':1,'있나':1,'있나요':1,'할까':1,'궁금':1,'알려':1,'주세':1,'혹시':1,'그냥':1,'제가':1,'저는':1,'우리':1,'내가':1,'정도':1,'얼마':1,'세금':1,'내야':1,'하는':1,'해야':1,'받을':1,'수있':1};
  var ALTMAP={'부가세':['부가가치세'],'부가가치세':['부가세'],'종소세':['종합소득세'],'종합소득세':['종소세'],'양도세':['양도소득세'],'양도소득세':['양도세'],'상증세':['상속세','증여세'],'종부세':['종합부동산세'],'사대보험':['4대보험'],'4대보험':['사대보험'],'장특':['장기보유특별공제'],'장특공':['장기보유특별공제'],'원천세':['원천징수'],'오시는길':['오시는 길'],'기장료':['기장'],'실수령':['실수령액']};
  function ALT(w){ return ALTMAP[w]||[]; }
  function load(cb){ if(data) return cb(); fetch('/search-index.json').then(function(r){return r.json()}).then(function(j){data=j;cb()}).catch(function(){out.innerHTML='<p class="s-none">검색을 불러오지 못했습니다.</p>'}); }
  function norm(s){return (s||'').toLowerCase().replace(/\s+/g,'');}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  function terms(q){
    var raw=q.toLowerCase().replace(/([여속도득가])새/g,'$1세').replace(/\.(?!\d)|[?!,~·]/g,' ').split(/\s+/).filter(Boolean);
    var words=[];
    raw.forEach(function(w){ var s=w; for(var i=0;i<2;i++){ var t=s.replace(PARTICLE,''); if(t.length>=2) s=t; } if((s.length>=2||/\d/.test(s))&&!STOP[s]) words.push(s); });
    var flat=norm(q).replace(/거주소득/g,'거주 소득'), groups=[];  // '거주소득' 안의 '주소'가 오시는 길로 걸리지 않게(2027-01-01)
    SYN.forEach(function(g){ var m=g[0].filter(function(k){return flat.indexOf(k)>=0}); if(m.length) groups.push(g[1].concat(m)); });
    return {words:words,groups:groups};
  }
  function clear(){ out.innerHTML=''; document.body.classList.remove('searching'); }
  function shut(){ // 검색 결과 닫기(2026-12-28): 결과를 접고 검색창으로 돌아감
    input.value=''; clear(); var h=document.querySelector('header'), t=box.getBoundingClientRect().top;
    if(t<(h?h.offsetHeight:0)) window.scrollBy(0,t-(h?h.offsetHeight:0)-16);
  }
  function bar(q,n){ return '<div class="s-bar"><p><span>‘'+esc(q)+'’</span><i> 검색</i> 결과'+(n?' <b>'+n+'개</b>':'')+'</p><button type="button" class="s-close" aria-label="검색 결과 닫기">닫기<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13"/></svg></button></div>'; }
  function run(){
    var q=input.value.trim();
    if(!q){ clear(); return; }
    document.body.classList.add('searching');
    load(function(){
      var T=terms(q), P=picks(q), near=P.length>0 && P.every(function(h){return h.near}), boost={}, top={};
      P.forEach(function(h){ if(!near&&h.near) return; h.u.forEach(function(u,i){ boost[u]=(boost[u]||0)+60-i*6; if(!i) top[u]=1; }); });
      var res=data.map(function(d){
        var t=norm(d.t), s=norm(d.s), h=norm((d.h||[]).join(' ')), k=norm(d.k), all=t+h+k+s, sc=0, hit=0, ghit=0, strong=0;
        T.words.forEach(function(w){ var m=0, alts=[w].concat(ALT(w)); function has(x){return alts.some(function(a){return x.indexOf(a)>=0})} if(has(t)){sc+=5;m=1;strong=1} if(has(h)){sc+=3;m=1} if(has(k)){sc+=3;m=1;strong=1} if(has(s)){sc+=1;m=1} hit+=m; });
        T.groups.forEach(function(g){ if(g.some(function(x){return all.indexOf(x)>=0})){ghit++;sc+=4;} });
        if(d.c==='계산기' && T.groups.some(function(g){return g[0]==='계산기'})) sc+=12; // '계산' 들어간 검색은 계산기를 맨 위로
        if((d.c==='안내'||d.c==='업무 안내') && T.groups.some(function(g){return g[0]==='오시는'||g[0]==='문의'})) sc+=8;
        var wn=T.words.length, gn=T.groups.length, ok;
        if(gn>=1) ok = ghit>=Math.max(1,Math.ceil(gn*0.6)) || (wn>0 && hit>=Math.ceil(wn*0.6));
        else ok = wn>0 && hit>=(wn<=2?wn:wn-1);
        var bs=boost[d.u]||0;
        if(near) return {d:d,sc:bs,pin:0};
        return {d:d,sc:(ok&&(!P.length||bs||sc>=8)?sc:0)+bs,pin:(ok&&strong&&d.c==='계산기'&&(!P.length||top[d.u]||(bs&&/계산/.test(q))))?1:0};
      }).filter(function(x){return x.sc>0}).sort(function(a,b){return (b.pin-a.pin)||(b.sc-a.sc)}).slice(0,6); // 검색어가 계산기 이름·키워드에 직접 걸리면 계산기를 맨 위로(2026.10.15)
      if(!res.length){
        out.innerHTML=bar(q,0)+'<div class="s-none"><p>아직 이 질문을 다룬 글이 없습니다. 궁금하신 내용을 남겨 주시면 확인 후 연락드리겠습니다.</p><p><a class="btn primary" href="/contact/">문의 남기기</a></p>'+(document.querySelector('.qa-feed')?'<p class="s-back"><button type="button" class="s-reset">← 전체 목록 보기</button></p>':'')+'</div>';
        return;
      }
      out.innerHTML=bar(q,res.length)+(near?'<p class="s-rel">‘'+esc(q)+'’만 따로 다룬 글은 아직 없어, 관련 있는 안내를 먼저 보여 드립니다.</p>':'')+res.map(function(x){var d=x.d, calc=d.c==='계산기';return '<a class="s-item'+(calc?' s-calc':'')+'" href="'+d.u+'"><span class="s-cat">'+esc(d.c)+'</span><b>'+esc(d.t)+'</b><span class="s-sum">'+esc(d.s)+'</span><span class="s-go">'+(calc?'바로 계산해 보기':'자세히 보기')+'</span></a>'}).join('')+
        '<p class="s-note">본인의 상황에 맞추어 확인이 필요하시면 <a href="/contact/">편하게 문의해 주세요</a>. 확인 후 연락드리겠습니다.</p>'+
        (document.querySelector('.qa-feed')?'<p class="s-back"><button type="button" class="s-reset">← 전체 목록 보기</button></p>':'');
    });
  }
  window.__searchTerms=terms;
  btn.addEventListener('click',run);
  document.querySelectorAll('[data-q]').forEach(function(b){ b.addEventListener('click',function(){ input.value=b.getAttribute('data-q'); run(); }); });
  out.addEventListener('click',function(e){ if(e.target.closest('.s-close')){ shut(); return; } if(e.target.closest('.s-reset')){ input.value=''; out.innerHTML=''; document.body.classList.remove('searching'); input.focus(); } });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape'&&!e.isComposing&&out.querySelector('.s-close')) shut(); }); // PC: Esc로도 닫기
  input.addEventListener('input',function(){ if(!input.value.trim()) clear(); });
  input.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();run();}});
})();
