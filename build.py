#!/usr/bin/env python3
"""tax939.com 정적 사이트 생성기.
content/qa/*.md  ->  qa/<slug>/index.html, qa/index.html, index.html, sitemap.xml, feed.xml
그 밖의 고정 페이지(about, calculators, 404)도 같은 머리·꼬리로 만든다.
실행: python3 build.py
"""
import os, re, json, html, glob, datetime
import markdown

SITE = "https://tax939.com"
NAME = "세무회계택"
PERSON = "김태형 세무사"
TEL = "02-6952-6357"
FAX = "02-6952-6359"
EMAIL = "tax939@naver.com"
KAKAO = "https://pf.kakao.com/_TVxdkn/chat"
ADDR1 = "서울특별시 동대문구 왕산로 200"
ADDR2 = "롯데캐슬SKY-L65 섹션오피스 1313호"
ADDR1H = f'<span class="nw">{ADDR1}</span>'  # 화면용: "왕산로 200"이 줄 끝에서 끊기지 않게
BLOG = "https://blog.naver.com/tax939"
YOUTUBE = "https://www.youtube.com/@taxfriends3"
CATS = {"business": "사업자 세금", "life": "생활 세금"}
# 세무 Q&A 분류(종류별 칩). 글 머리의 topic: 값으로 지정. 없으면 기타.
TOPICS = [("biz", "사업자 세금"), ("worker", "근로자·프리랜서"), ("vat", "부가세"), ("capital-gains", "양도소득세"),
          ("gift", "상속·증여세"), ("audit", "경정청구·세무조사"), ("etc", "기타"),
          # 아래는 현재 글이 없어 버튼이 안 보이는 분류(2026-10-14 재구성 때 남겨 둠)
          ("income", "종합소득세"), ("corp", "법인세"), ("payroll", "인건비·4대보험")]
TOPIC_NAME = dict(TOPICS)
TOPIC_SERVICE = {"income": "tax-filing", "biz": "tax-filing", "vat": "tax-filing", "corp": "tax-filing", "payroll": "bookkeeping",
                 "capital-gains": "capital-gains", "gift": "gift-tax", "refund": "refund-claim", "audit": "tax-audit"}
# 업무 페이지에 노출할 관련 Q&A 세목(업무 → Q&A 방향)
SERVICE_TOPICS = {"bookkeeping": ["biz", "vat", "corp"], "tax-filing": ["biz", "vat", "income", "corp"],
                  "capital-gains": ["capital-gains"], "inheritance-tax": ["gift"], "gift-tax": ["gift"], "refund-claim": ["refund"],
                  "tax-audit": ["audit"], "tax-planning": ["capital-gains", "gift"]}

# ---------- Q&A 글 하단 상담 유도(CTA) — 읽는 사람에 따라 갈라 쓴다 ----------
# biz   = 사업자(기장 유도)  / asset = 양도·상속·증여  / person = 근로자·개인  / audit = 세무조사 / etc = 일반
CTA_BY_TOPIC = {"vat": "biz", "corp": "biz", "income": "biz", "biz": "biz", "worker": "person", "payroll": "biz",
                "gift": "asset", "capital-gains": "asset",
                "refund": "person", "audit": "audit", "local": "etc", "etc": "etc"}
# 세목 기본값을 덮어쓰는 예외(근로자·개인이 읽는 글)
CTA_BY_SLUG = {"monthly-rent-tax-credit": "person", "year-end-settlement-prep": "person",
               "year-end-tax-overclaim-amended-return": "person", "retirement-income-tax": "person",
               "eitc-semiannual-application": "person", "lottery-prize-tax": "person",
               "freelancer-withholding-rate-cut": "freelancer",
               "mid-month-resignation-social-insurance": "payroll"}
CTA_TEXT = {
    "biz": ("이런 판단은 신고할 때가 아니라 매달 자료가 쌓이는 동안 갈립니다.<br>"
            "기장을 맡기시면 월 단위로 함께 확인해 드립니다.",
            [("/calculators/bookkeeping-fee/", "기장료 계산해 보기")]),
    "asset": ("같은 질문이라도 가족 관계, 시기, 재산 종류에 따라 결과가 달라집니다.<br>"
              "본인의 상황에 맞추어 확인해 보고 싶으시면 편하게 문의해 주세요.", []),
    "person": ("근로소득은 대부분 회사에서 정산되지만, 놓친 공제는 본인이 챙기셔야 합니다.<br>"
               "이미 낸 세금에서 돌려받을 것이 있는지 확인해 보고 싶으시면 편하게 문의해 주세요.", []),
    "audit": ("소명 요청이나 조사 통지를 받으셨다면 회신 전에 대응 방향부터 정하셔야 합니다.<br>"
              "본인의 상황에 맞추어 확인이 필요하시면 편하게 문의해 주세요.",
              [("/services/tax-audit/", "세무조사 대응 보기")]),
    "payroll": ("직원이 입사·퇴사할 때마다 4대보험 신고와 정산을 직접 챙기고 계신가요?<br>"
                "기장을 맡기시면 급여·4대보험 신고까지 매달 함께 관리해 드립니다.",
                [("/calculators/bookkeeping-fee/", "기장료 계산해 보기")]),
    "freelancer": ("3.3%는 미리 떼는 세금일 뿐, 1년 세금은 다음 해 5월 종합소득세 신고로 정해집니다.<br>"
                   "경비와 공제를 어떻게 잡느냐에 따라 환급액이 달라질 수도 있습니다.<br>"
                   "신고 전에 확인해 보고 싶으시면 편하게 문의해 주세요.",
                   [("/calculators/freelancer-withholding/", "프리랜서 실수령액 계산해 보기")]),
    "etc": ("같은 질문이라도 사실관계에 따라 결과가 달라집니다.<br>"
            "본인의 상황에 맞추어 확인해 보고 싶으시면 편하게 문의해 주세요.", []),
}

SEP = '<span class="sp"> </span>'

def assume_txt(a):  # 2026-12-28 "않습니다을 가정한 금액입니다"처럼 깨지던 문장 정리
    a = a.strip().rstrip(".")
    if a.endswith("다"): return a + ". "
    pre = "예시 금액은 따로 적지 않은 한 "
    if a.endswith("가정함"): return pre + a[:-1] + "했습니다. "
    if a.endswith("금액"): return pre + a + "입니다. "
    return pre + a + "을 가정한 금액입니다. "

def vid_h1(t):  # 영상 제목의 ' | '는 큰 제목 + 작은 제목으로
    for sep in (" | ", "｜"):
        if sep in t:
            a, b = t.split(sep, 1)
            return f'<h1>{_segs(esc(a.strip()))} <span class="h1-sub">{esc(b.strip())}</span></h1>'
    m = re.match(r"^(.+?)\s*\(([^()]{8,})\)$", t)
    if m:
        return f'<h1>{_segs(esc(m.group(1)))} <span class="h1-sub">{esc(m.group(2))}</span></h1>'
    return f"<h1>{esc(t)}</h1>"

def asof(who, d, shot=None):  # 2026-12-28 글·영상 위 기준일 안내 한 줄(지난 글은 고치지 않고 기준일만 알림)
    if shot:
        when = shot if shot.endswith("기준") else shot + " 기준"
    else:
        y, m, dd = d.split("-")
        when = f"{y}년 {int(m)}월 {int(dd)}일 기준"
    return (f'<p class="asof"><span class="ln">{who} {when}입니다.</span> '
            f'<span class="ln">이후 법이 바뀔 수 있으니 신고 전에 확인하세요.</span></p>')

def cta_box(p):
    g = CTA_BY_SLUG.get(p.get("slug"), CTA_BY_TOPIC.get(topic_of(p), "etc"))
    text, extra = CTA_TEXT[g]
    btns = "".join(f'<a class="btn primary" href="{h}">{t} →</a>' for h, t in extra)
    btns += f'<a class="btn kakao" href="/contact/">상담 신청</a>'
    btns += (f'<a class="btn kk" href="{KAKAO}" target="_blank" rel="noopener">'
             '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" '
             'd="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 '
             '5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡 상담</a>')
    return f'<div class="cta-box"><p>{text}</p><div class="btns">{btns}</div></div>'

# 상담 진행 절차(문의 페이지·업무 페이지 공통)
FLOW = [("상담 신청", "전화, 카카오톡, 이메일 또는 상담 신청 양식으로 남겨\u00a0주세요."),
        ("접수 확인", "영업일 기준 1~2일 안에 대표 세무사가 직접\u00a0연락드립니다."),
        ("상황·자료 확인", "현재 상황을 먼저 여쭤보고, 필요한 자료를 안내해\u00a0드립니다."),
        ("상담·업무 진행", "수수료는 기준표에 따라 미리 안내해 드린\u00a0뒤 진행합니다.")]  # 2026-11-25 홈 문구(HOME_FLOW)와 통일
# 홈 전용 상담 흐름(2026-11-23): 번호를 선으로 잇는 4단계. 설명은 두 줄로 끊어 둠(ln 한 칸 = 한 줄)
HOME_FLOW = [("상담 신청", "전화, 카카오톡, 이메일 또는", "상담 신청 양식으로 남겨 주세요."),
             ("접수 확인", "영업일 기준 1~2일 안에", "대표 세무사가 직접 연락드립니다."),
             ("상황·자료 확인", "현재 상황을 먼저 여쭤보고,", "필요한 자료를 안내해 드립니다."),
             ("상담·업무 진행", "수수료는 기준표에 따라", "미리 안내해 드린 뒤 진행합니다.")]
HOME_FLOW_HTML = ('<section class="flow3"><h2 class="sec">상담은 이렇게 진행됩니다</h2><p class="sub">처음 연락부터 업무 진행까지 네 단계입니다.</p><ol>'
                  + "".join(f'<li><span class="dot">{i}</span><b>{a}</b><p><span class="ln">{b}</span><span class="ln">{c}</span></p></li>' for i, (a, b, c) in enumerate(HOME_FLOW, 1))
                  + '</ol></section>')
def flow_html(title="상담은 이렇게 진행됩니다"):
    li = "".join(f'<li><b>{esc(a)}</b><span>{esc(b)}</span></li>' for a, b in FLOW)
    return f'<section class="flow-sec"><h2>{title}</h2><ol class="flow">{li}</ol></section>'

# 글 형식 표시(세목과 별개). 글 머리의 type: 값. case = 업무사례 — 복잡하거나 모호한 사안에 세무사 판단이 들어간 글
TYPES = {"case": "업무사례"}
def type_name(p): return TYPES.get(p.get("type", ""), "")
def topic_of(p):
    t = p.get("topic", "etc")
    t = {"refund": "audit"}.get(t, t)  # 경정청구는 경정청구·세무조사로 합침(2026-10-14)
    # 2026-10-20: 쓰지 않기로 한 분류(종합소득세·법인세·인건비)가 글에 붙으면 칩이 늘어나 줄이 깨짐 → 사업자 세금으로 돌리고 경고
    if t in RETIRED_TOPICS:
        if p.get("slug") not in _TOPIC_WARNED:
            _TOPIC_WARNED.add(p.get("slug")); print(f"  [분류 확인 필요] {p.get('slug')}: topic '{t}'은 쓰지 않는 분류 → '사업자 세금'으로 표시. 글 머리 topic을 biz·worker·vat·capital-gains·gift·audit·etc 중 하나로 고쳐 주세요")
        t = "biz"
    return t if t in TOPIC_NAME else "etc"
RETIRED_TOPICS = {"income", "corp", "payroll", "local"}
_TOPIC_WARNED = set()
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600&display=swap">'
VERIFY = ('<meta name="naver-site-verification" content="e074d43c1aa971b277361693bbff22e6a1cf9253" />\n'
          '<meta name="google-site-verification" content="H_CwM250NOvT-HL7Ky2uBmvKYMq18bXleFuTAcapo3k" />')

def esc(s): return html.escape(s, quote=True)

def org_ld():
    return {"@type": "AccountingService", "@id": SITE + "/#org", "name": NAME, "alternateName": ["세무회계 택", "세무회계택 김태형 세무사"], "url": SITE + "/",
            "logo": SITE + "/assets/icon-512.png", "image": SITE + "/assets/profile.jpg",
            "telephone": "+82-2-6952-6357", "faxNumber": "+82-2-6952-6359", "email": EMAIL,
            "address": {"@type": "PostalAddress", "streetAddress": "왕산로 200, " + ADDR2,
                        "addressLocality": "동대문구", "addressRegion": "서울특별시", "addressCountry": "KR"},
            "geo": {"@type": "GeoCoordinates", "latitude": 37.5797893, "longitude": 127.0464634},  # 네이버 플레이스 등록 위치(2027-01-01)
            "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": a, "closes": b} for a, b in (("10:00", "12:00"), ("13:00", "18:00"))],  # 네이버 플레이스 영업시간과 같게
            "sameAs": [BLOG, YOUTUBE, "https://pf.kakao.com/_TVxdkn", "https://map.naver.com/p/entry/place/2003070557"],
            "founder": {"@id": SITE + "/about/#person"}}

def person_ld():
    return {"@type": "Person", "@id": SITE + "/about/#person", "name": "김태형", "jobTitle": "세무사",
            "worksFor": {"@id": SITE + "/#org"}, "url": SITE + "/about/", "image": SITE + "/assets/profile.jpg",
            "alumniOf": "고려대학교", "sameAs": [BLOG]}

# 링크 카드(og:image) — 페이지별 대표 이미지. 없으면 로고(2026.09.24)
OG_IMAGES = {  # 2026-10-15: 지금 화면으로 다시 찍음(-3.jpg, 1200x630). 파일 이름을 바꿔야 블로그·카톡 미리보기가 새로 받음
    "/calculators/": "/assets/og/og-calculators-3.jpg",
    "/calculators/bookkeeping-fee/": "/assets/og/og-calc-bookkeeping-fee-3.jpg",
    "/calculators/gift-tax/": "/assets/og/og-calc-gift-tax-3.jpg",
    "/calculators/capital-gains/": "/assets/og/og-calc-capital-gains-3.jpg",
    "/calculators/acquisition-tax/": "/assets/og/og-calc-acquisition-tax-3.jpg",
    "/calculators/four-insurance/": "/assets/og/og-calc-four-insurance-4.jpg",
    "/calculators/freelancer-withholding/": "/assets/og/og-calc-freelancer-withholding-3.jpg",
    "/contact/": "/assets/og/og-contact-3.jpg",
    "/location/": "/assets/og/og-location.png",
}
# 세무 Q&A 글: assets/og/qa/<slug>.jpg (글 첫 화면 — 제목·핵심 요약)가 있으면 그것을 씀. 새 글은 게시 후 찍어 넣을 것(없으면 로고)
def og_for(path):
    if path in OG_IMAGES: return OG_IMAGES[path]
    m = re.match(r"^/qa/([^/]+)/$", path)
    if m and os.path.exists(os.path.join(ROOT, "assets", "og", "qa", m.group(1) + ".jpg")):
        return f"/assets/og/qa/{m.group(1)}.jpg"
    if m:  # 새 글인데 미리보기 이미지가 없으면 빌드 때 알림 — 게시(push) 후 'Claude outputs/tools/og_shot_playwright.js'로 찍고 다시 빌드·push
        print(f"  [링크 미리보기 이미지 없음] /qa/{m.group(1)}/ → 로고로 나감")
    return "/assets/og-logo.png"

# 계산기 제안·오류 신고 — 구글폼(939tax@gmail.com '홈페이지 계산기 제안·오류', 응답 알림 메일 켬). 회신 연락처는 받지 않음
FEEDBACK = {"action": "https://docs.google.com/forms/d/e/1FAIpQLSe7TndIZ2Qx9rO_1Eumh5uQlBAxGaGvrXLFDneITC5RKjafqw/formResponse",
            "calc": "entry.1631199236", "body": "entry.16688267"}
def feedback_box(title):
    name = title.split(" | ")[0]
    return (f'<details class="fb fb-top" data-cfg="{esc(json.dumps(dict(FEEDBACK, name=name), ensure_ascii=False))}">'
            '<summary>계산기 제안·오류 신고</summary>'
            '<form onsubmit="return false"><textarea maxlength="1000" aria-label="제안 또는 오류 내용" placeholder="바뀌었으면 하는 점이나 계산이 이상한 부분을 적어 주세요."></textarea>'
            '<div class="fb-row"><button type="submit" class="btn">보내기</button><span class="fb-msg" role="status"></span></div>'
            '<p class="fb-note">계산기 제안이나 오류를 적어 주시면 확인하고 빠르게 수정 반영하겠습니다.<br>감사합니다.</p></form></details>')

def page(title, desc, path, body, active="", ld=None, extra_head=""):
    canon = SITE + path
    if path.startswith("/calculators/") and path != "/calculators/":
        at = '<!--제안신고-->' if '<!--제안신고-->' in body else '</h1>'  # 새 계산기는 맨 아래에(PC에서는 어디에 있든 오른쪽 위에 보임)
        body = body.replace(at, at + feedback_box(title), 1) + '<script src="/feedback.js" defer></script>'
    og_img = SITE + og_for(path)
    graph = [org_ld()] + (ld or [])
    on = ' class="on"'
    def dd(label, key, head, items):
        sub = "".join(f'<a href="{h}">{t}</a>' for h, t in items)
        cls = ' on' if key == active else ''
        return (f'<div class="dd{cls}"><a class="dd-t" href="{head}" aria-haspopup="true">{label}<span class="car" aria-hidden="true"></span></a>'
                f'<div class="dd-m">{sub}</div></div>')
    navh = (dd("사무소 소개", "about", "/about/", [("/about/", "인사말·대표 소개"), ("/fees/", "수수료 안내"), ("/area/dongdaemun/", "동대문구 세무사"), ("/location/", "오시는 길")])
            + dd("주요 서비스", "svc", "/services/", [(f"/services/{k}/", t) for k, t, _ in ALL_SERVICES])
            + "".join(f'<a href="{h}"{on if k == active else ""}>{t}</a>' for h, t, k in [("/qa/", "세무 Q&A", "qa"), ("/calculators/", "세금 계산기", "calc"), ("/location/", "오시는 길", "route")]))
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="color-scheme" content="light">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
{VERIFY}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{og_img}">
<meta property="og:locale" content="ko_KR">
<link rel="icon" href="/favicon.png" sizes="64x64" type="image/png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{NAME} 세무 Q&amp;A" href="/feed.xml">
{FONT}
<link rel="stylesheet" href="/style.css">
{'<script src="/lead.js" defer></script>' if LEAD_ENABLED else ''}
{extra_head}
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>
</head>
<body class="p-{active}">
<header class="top"><div class="wrap">
<a class="brand" href="/"><img src="/assets/logo-h-dark.png" alt="세무회계택 로고" width="154" height="40"></a>
<button class="menu-btn" onclick="document.querySelector('.nav').classList.toggle('open')">메뉴</button>
<nav class="nav">{navh}<a class="cta" href="/contact/">상담 신청</a></nav>
</div></header>
<main>
{body}
</main>
<footer><div class="wrap f-grid">
<div class="f-info">
<img src="/assets/logo-h-dark.png" alt="세무회계택" width="170" height="44">
<p>{NAME}<span class="sp"> </span>{PERSON}<span class="f-br"> </span><span class="f-nw">사업자등록번호 596-42-01252</span></p>
<p>{ADDR1} {ADDR2}</p>
<p>전화 <a href="tel:{TEL}">{TEL}</a><span class="sp"> </span>팩스 {FAX}<span class="f-br"> </span><span class="f-nw">이메일 <a href="mailto:{EMAIL}">{EMAIL}</a></span></p>
<p class="small">{'<a href="/privacy/"><b>개인정보 처리방침</b></a><span class="sp"> </span>' if LEAD_ENABLED else ''}<a href="/disclaimer/">이용 안내 및 면책</a><span class="f-br"> </span><span class="f-nw">© {datetime.date.today().year} {NAME}</span></p>
</div>
<nav class="f-sns" aria-label="세무회계택 채널">
<a href="{KAKAO}" target="_blank" rel="noopener"><span class="m"><img src="/assets/sns-kakao.png" alt="" width="40" height="40"></span><span class="t">카카오톡채널 - 세무회계 택</span></a>
<a href="{BLOG}" target="_blank" rel="noopener"><span class="m"><img class="nv" src="/assets/sns-naver-white.svg" alt="" width="78" height="15"></span><span class="t">네이버 블로그 - 세무회계택</span></a>
<a href="{YOUTUBE}" target="_blank" rel="noopener"><span class="m"><img src="/assets/sns-youtube.png" alt="" width="40" height="28"></span><span class="t">유튜브 - 양도상속 김태형 세무사</span></a>
</nav>
</div></footer>
<nav class="mbar" aria-label="빠른 연락"><a href="tel:{TEL}"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg>전화</a><a class="k" href="{KAKAO}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡</a><a class="p" href="/contact/" data-mlead>상담 신청</a></nav>
<script>(function(){{var f=document.querySelector("form.lead");if(f){{document.querySelectorAll("[data-mlead]").forEach(function(a){{a.addEventListener("click",function(e){{e.preventDefault();f.scrollIntoView({{behavior:"smooth",block:"start"}})}})}})}}}})();</script>
<script>(function(){{function f(){{document.querySelectorAll(".table-wrap").forEach(function(w){{var o=w.scrollWidth>w.clientWidth+4,h=w.previousElementSibling;h=h&&h.className==="tw-hint"?h:null;if(o&&!h){{h=document.createElement("p");h.className="tw-hint";h.textContent="표를 옆으로 밀어서 보세요";w.parentNode.insertBefore(h,w)}}if(h)h.hidden=!o;w.classList.toggle("ov",o)}})}}f();addEventListener("load",f);addEventListener("resize",f)}})();</script>
</body>
</html>
'''

_VER = {}
def asset_ver(text):
    """/xxx.js, /style.css 뒤에 ?v=파일지문 을 붙여 수정 시 방문자 브라우저가 새 파일을 받게 함(캐시 무효화)."""
    import hashlib
    def _v(m):
        name = m.group(2)
        if name not in _VER:
            fp = os.path.join(ROOT, name)
            if not os.path.isfile(fp):
                _VER[name] = None
            else:
                with open(fp, "rb") as f:
                    _VER[name] = hashlib.md5(f.read()).hexdigest()[:8]
        v = _VER[name]
        return m.group(0) if not v else f'{m.group(1)}="/{name}?v={v}"'
    return re.sub(r'(src|href)="/([A-Za-z0-9_.-]+\.(?:js|css))"', _v, text)

# ---------- 줄바꿈 규칙 (2026.10.14) ----------
# R1. 끊기면 안 되는 덩어리는 통째로 다음 줄로 넘긴다 (span.kp = inline-block).
#     화면보다 길면 그 안에서만 줄바꿈되므로 넘침은 없다.
# R2. 제목류는 '질문?' / ' | ' / ' — ' 에서 먼저 끊는다 (span.seg).
#     ' — '는 좁은 화면에서 대시를 숨기고 다음 줄로 내린다.
# R3. 본문 문단은 문장 끝에서 <br>로 끊고 class="ln"을 단다 (좁은 화면에서는 br 해제).
KEEP_PHRASES = ["세무회계택 김태형 세무사", "동대문구·청량리 세무사", "김태형 세무사",
                "롯데캐슬SKY-L65", "섹션오피스 1313호", "세무회계 택"]
_KEEP_RE = re.compile("|".join(map(re.escape, KEEP_PHRASES)) + r"|0\d{1,2}-\d{3,4}-\d{4}|\d[\d,]*억 \d[\d,]*[천백]?만원?")
_SKIP = {"script", "style", "textarea", "select", "option", "title", "svg", "head"}
# R4. 가운뎃점(·)으로 이은 말은 줄 첫머리에 '·'가 오지 않게 한다.
#     짧으면(14자 이하) 통째로 묶고, 길면 '·' 앞에서만 끊기지 않게(WORD JOINER) 한다.
_TOK = r'(?:\d,(?=\d{3})|[^\s·<>()（）,\u2060])+'  # 4,000만원 같은 천 단위 쉼표는 한 덩어리로
_DOT_RE = re.compile(r'(?<![\w,.])' + _TOK + r'(?:·' + _TOK + r')+[,.]?')
def _dot(m):
    t = m.group(0)
    return f'<span class="kp">{t}</span>' if len(t) <= 14 else t.replace("·", "\u2060·")

def _segs(t):
    t2 = t.strip()
    if "<" in t2 or len(t2) < 14:
        return t
    if " — " in t2:
        a, b = t2.split(" — ", 1)
        return f'<span class="seg">{a}</span><span class="dash"> — </span><span class="seg seg2">{b}</span>'
    for sep in (" | ", "｜"):
        if sep in t2:
            parts = t2.split(sep)
            return " ".join(f'<span class="seg">{x}{" |" if i < len(parts)-1 else ""}</span>' for i, x in enumerate(parts))
    m = re.match(r'^(.+?[?？])\s+(.+)$', t2)
    if m:
        return f'<span class="seg">{m.group(1)}</span> <span class="seg">{m.group(2)}</span>'
    return t

def _vsegs(t):
    # 영상 카드 제목: "제목 | 부제목"은 | 없이 두 줄로
    p = [x.strip() for x in re.split(r" \| |｜", t.strip())]
    if len(p) == 2 and "<" not in t:
        return f'<span class="seg">{p[0].replace("사업자등록 전", "사업자등록&nbsp;전")}</span> <span class="vsub">{p[1]}</span>'
    return _segs(t)

def line_rules(html):
    i = html.find("<body")
    if i < 0:
        return html
    head, body = html[:i], html[i:]
    # R2: 제목·글 목록 제목
    body = re.sub(r'(<h[123](?: [^>]*)?>)([^<]+)(</h[123]>)', lambda m: m.group(1) + _segs(m.group(2)) + m.group(3), body)
    body = re.sub(r'(<a class="qcard[^"]*"[^>]*>.*?<b>)([^<]+)(</b>)', lambda m: m.group(1) + _segs(m.group(2)) + m.group(3), body, flags=re.S)
    body = re.sub(r'(<li><a href="/(?:qa|video)/[^"]+/">)([^<]+)(</a></li>)', lambda m: m.group(1) + _segs(m.group(2)) + m.group(3), body)
    body = re.sub(r'(<a class="vbox"[^>]*>.*?<b>)([^<]+)(</b>)', lambda m: m.group(1) + _vsegs(m.group(2)) + m.group(3), body, flags=re.S)
    # R1: 텍스트 노드에만 적용
    out, pos, skip = [], 0, None
    for m in re.finditer(r'<(/?)([a-zA-Z0-9]+)([^>]*)>', body):
        txt = body[pos:m.start()]
        prev = body[max(0, pos-40):pos]
        if skip or not txt.strip() or prev.endswith('<span class="kp">'):
            out.append(txt)
        else:
            txt = _KEEP_RE.sub(lambda k: f'<span class="kp">{k.group(0)}</span>', txt)
            out.append(_DOT_RE.sub(_dot, txt))
        out.append(m.group(0))
        tag = m.group(2).lower()
        if skip:
            if m.group(1) == "/" and tag == skip:
                skip = None
        elif not m.group(1) and tag in _SKIP and not m.group(3).rstrip().endswith("/"):
            skip = tag
        pos = m.end()
    out.append(body[pos:])
    return head + "".join(out)


def write(rel, text):
    if rel.endswith(".html"):
        # 링크·버튼 끝의 '→' 일괄 제거(2026-10-15, 'AI 느낌' 정리). 문장 속 방향 표시(1번 출구 → …)는 그대로 둠
        text = text.replace('<span class="ar" aria-hidden="true">→</span>', '')
        # 움직임 줄이기 설정 사용자는 자바스크립트 부드러운 스크롤도 끔(2026-10-15)
        text = text.replace('behavior:"smooth"', 'behavior:(matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth")')
        text = re.sub(r'\s*→(\s*(?:</b>|</span>)*\s*</(?:a|button)>)', r'\1', text)
        # 짧은 괄호 묶음은 줄이 중간에서 안 꺾이게(2026-10-15): "경정청구 (낸 세금 환급 가능 여부)" → 괄호 앞뒤·안쪽 띄어쓰기를 붙임표 없는 공백으로
        def _paren(seg):
            # 괄호 안 13자 이하: 괄호 묶음 전체를 한 줄로. 앞말에 붙은 짧은 괄호(합 12자 이하)는 앞말까지 함께, 띄운 괄호는 안쪽이 짧으면(≤10) 앞말과도 붙임
            def f(m):
                w, sp, inner = m.group(1) or '', m.group(2), m.group(3)
                pu = m.group(4) or ''
                if w and not sp and len(w) + len(inner) <= 12:
                    return '<span class="nw">' + w + '(' + inner + ')' + pu + '</span>'
                join = '\u00a0' if (sp and len(inner) <= 10) else sp
                return w + join + '<span class="nw">(' + inner + ')' + pu + '</span>'
            seg = re.sub(r'([%)])(?=[가-힣])', '\\1\u2060', seg)
            seg = re.sub(r'(\d[\d,.]*[가-힣㎡%]{0,2}) (이내|이하|이상|초과|미만)(?=[\s,.)]|$)', '\\1\u00a0\\2', seg)  # '3촌 이내'·'60㎡ 이하'는 한 덩어리  # 9.5%를: % 뒤 조사가 다음 줄로 떨어지지 않게
            seg = re.sub(r'((?<![·\w])[^\s()<>·]{1,8})?( ?)\(([^()<>\n]{1,14})\)((?:\u2060[가-힣]{1,3})?[,.]?)', f, seg)  # 괄호 뒤 조사(를·에·로…)도 함께 묶음
            seg = re.sub(r'\((?=[^\s)<])', '(\u2060', seg)  # 여는 괄호 뒤에서 줄이 꺾이지 않게
            return seg.replace(' · ', '\u00a0· ')  # ' · ' 구분점이 줄 첫머리로 가지 않게
        _parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<title\b.*?</title>|<textarea\b.*?</textarea>|<option\b.*?</option>|<svg\b.*?</svg>|<head\b.*?</head>|<[^>]+>)', text, flags=re.S)
        text = ''.join(p if (i % 2 or not p) else _paren(p) for i, p in enumerate(_parts))
        # <strong>총급여의 25%</strong>를 → 굵은 글씨 끝 숫자·%·괄호와 뒤 조사가 다른 줄로 갈리지 않게
        def _tagp(m):
            tg, pre, last, pt = m.group(1), m.group(2), m.group(3), m.group(4)
            head = f'<{tg}>{pre}</{tg}>' if pre else ''
            return head + f'<span class="nw"><{tg}>{last}</{tg}>{pt}</span>'
        text = re.sub(r'<(strong|b|em|mark)>([^<]*?)([^\s<>]*[%)\d])</\1>([가-힣]{1,3})(?=[\s,.!?<])', _tagp, text)
    if rel.endswith(".html"):
        def _jt(mm):
            lab = mm.group(1).replace(" ", "")
            if len(lab) > 4:
                return mm.group(0)
            return '<th><span class="jt">' + "".join(f"<i>{c}</i>" for c in lab) + '</span></th>'
        text = re.sub(r'<table class="info[^"]*">.*?</table>', lambda m: re.sub(r'<th>([가-힣 ]+)</th>', _jt, m.group(0)), text, flags=re.S)
        # 짧은 '목적·기간' 같은 표 항목명은 가운뎃점에서 꺾이지 않게
        text = re.sub(r'<(t[dh])>([^<>\n]{2,10})</t[dh]>', lambda m: '<' + m.group(1) + '>' + m.group(2).replace(' ', '\u00a0') + '</' + m.group(1) + '>', text)
        text = re.sub(r'<th>([가-힣]{1,4}·[가-힣]{1,4})</th>', r'<th><span class="nw">\1</span></th>', text)
    if rel.endswith(".html"):
        text = line_rules(text)
        text = asset_ver(text)
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

# ---------- Q&A ----------
def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    fm, body = m.group(1), m.group(2)
    meta = {"law": []}
    for line in fm.splitlines():
        if ":" not in line: continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if k == "law":
            name, _, url = v.partition("|")
            meta["law"].append((name.strip(), url.strip()))
        else:
            meta[k] = v
    meta["body"] = body
    return meta

def md(text):
    text = re.sub(r"==(.+?)==", r"<mark>\1</mark>", text)
    h = markdown.markdown(text, extensions=["tables", "sane_lists"])
    def _imgwh(m):  # 본문 이미지에 가로·세로 크기를 넣어 불러올 때 글이 밀리지 않게 (2026-11-28)
        tag, src = m.group(0), m.group(1)
        if " width=" in tag or not src.startswith("/assets/"): return tag
        try:
            from PIL import Image
            with Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), src.lstrip("/"))) as im: w, hh = im.size
        except Exception: return tag
        return tag.replace("<img ", f'<img width="{w}" height="{hh}" loading="lazy" ', 1)
    h = re.sub(r'<img [^>]*src="([^"]+)"[^>]*>', _imgwh, h)
    return h.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")

def inline(text):
    return md(text).replace("<p>", "").replace("</p>", "")

def strip_tags(s): return re.sub(r"<[^>]+>", "", s)

# 세무 Q&A → 신고기한 계산기 연결(2026-10-20). 글 주소 → 계산기에서 미리 고를 세목(#값). 없으면 분류로 자동
DEADLINE_POSTS = {"capital-gains-filing-deadline": "cg", "overseas-stock-capital-gains": "stk", "inheritance-filing-schedule": "inh",
                  "inherited-property-appraisal-value": "inh", "inheritance-lump-sum-deduction": "inh", "gift-tax-limit": "gift",
                  "gift-detection-routes": "gift", "holiday-allowance-gift-tax": "gift", "business-registration-document-exemption": "biz",
                  "first-home-acquisition-tax-exemption": "acq", "late-filing-penalty": "", "tax-assessment-period": ""}
DEADLINE_NAMES = {"cg": "양도소득세 신고기한", "stk": "해외주식 양도세 신고기한", "inh": "상속세 신고기한", "gift": "증여세 신고기한", "biz": "사업자등록 신청기한", "acq": "취득세 신고기한", "": "세금 신고기한"}
def deadline_box(p):
    k = DEADLINE_POSTS.get(p["slug"])
    if k is None:
        tp = topic_of(p)
        if tp == "capital-gains":
            k = "cg"
        elif tp == "gift":
            k = "inh" if "상속" in p["title"] else "gift"
        else:
            return ""
    href = "/calculators/filing-deadline/" + (f"#{k}" if k else "")
    return (f'<div class="box"><p class="label">신고기한 계산기</p><p><a href="{href}">{DEADLINE_NAMES[k]}, 내 날짜로 계산해 보기 →</a></p>'
            f'<p style="font-size:14px;color:var(--sub);margin:4px 0 0">주말·공휴일 연기와 기한이 지났을 때의 가산세 감면 구간까지 보여 드립니다.</p></div>')

def build_post(p, posts=()):
    body = p["body"]
    faq_md = ""
    if "## 자주 묻는 질문" in body:
        body, faq_md = body.split("## 자주 묻는 질문", 1)
    faqs = []
    for q, a in re.findall(r"^### (.+?)\n+(.+?)(?=\n### |\Z)", faq_md.strip(), re.S | re.M):
        faqs.append((q.strip(), a.strip()))
    cat = CATS.get(p["category"], "")
    url = f"/qa/{p['slug']}/"
    laws = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(n)}</a></li>' for n, u in p["law"])
    faq_html = ""
    if faqs:
        faq_html = '<section class="faq"><h2>자주 묻는 질문</h2>' + "".join(
            f"<h3>{esc(q)}</h3>{md(a)}" for q, a in faqs) + "</section>"
    calc = ""
    if p.get("calc"):
        _cu, _, _ct = p["calc"].partition("|")
        _cu, _ct = _cu.strip(), _ct.strip() or "증여세 계산기로 본인의 상황에 맞추어 계산해 보세요"
        calc = f'<div class="box"><p class="label">바로 계산해 보기</p><p><a href="{esc(_cu)}">{esc(_ct)} →</a></p></div>' 
    blog = f'<a class="mlink" href="{esc(p["blog"])}" target="_blank" rel="noopener">블로그 원문 보기</a>' if p.get("blog") else ""  # 2026-11-03 가운데 점 대신 간격
    upd = f' (수정 {p["updated"].replace("-", ".")})' if p.get("updated") and p["updated"] != p["date"] else ""
    tp = topic_of(p)
    same = [q for q in posts if q["slug"] != p["slug"] and topic_of(q) == tp][:3]
    if len(same) < 3:
        same += [q for q in posts if q["slug"] != p["slug"] and q not in same][:3 - len(same)]
    rel = "".join(f'<li><a href="/qa/{q["slug"]}/">{esc(q["title"])}</a></li>' for q in same)
    rel_html = f'<div class="rel-col"><p class="label">함께 보면 좋은 글</p><ul>{rel}</ul></div>' if rel else ""
    blog_card = (f'<a class="blog-card" href="{esc(p["blog"])}" target="_blank" rel="noopener"><span class="k">네이버 블로그</span>'
                 f'<b>이 글의 블로그 원문 보기</b><span class="s">처음 올린 네이버 블로그 글로 이동합니다.</span></a>') if p.get("blog") else ""
    svc = TOPIC_SERVICE.get(tp)
    if tp == "gift" and ("상속" in p["title"] or p["slug"].startswith("inherit")): svc = "inheritance-tax"  # 상속세·증여세 페이지 분리(2026-12-29)
    svc_link = f'<p class="rel-svc"><a href="/services/{svc}/">{dict((k, t) for k, t, _ in ALL_SERVICES)[svc]} 업무 안내 →</a></p>' if svc else ""
    more_html = f'<div class="post-more">{blog_card}{rel_html}</div>{svc_link}<p class="rel-back"><a href="/qa/">← 세무 Q&amp;A 목록</a><span class="sp"> </span><a href="{BLOG}" target="_blank" rel="noopener">네이버 블로그 전체 글</a></p>' 
    # 목차(2026-10-11): 본문 소제목(h2)에 id를 붙이고, 3개 이상이면 요약 아래에 목차 표시
    body_html, _heads = md(body), []
    def _hid(m):
        _heads.append(strip_tags(m.group(1)).strip())
        return f'<h2 id="s{len(_heads)}">{m.group(1)}</h2>'
    body_html = re.sub(r"<h2>(.*?)</h2>", _hid, body_html, flags=re.S)
    if faq_html:
        faq_html = faq_html.replace('<section class="faq">', '<section class="faq" id="faq">', 1)
    _items = [(f"s{i}", h) for i, h in enumerate(_heads, 1)] + ([("faq", "자주 묻는 질문")] if faq_html else [])
    toc_html = ('<nav class="toc" aria-label="목차"><p class="label">목차</p><ol>' + "".join(f'<li><a href="#{a}">{esc(h)}</a></li>' for a, h in _items) + '</ol></nav>\n') if len(_heads) >= 3 else ""
    art = f'''<div class="narrow"><article>
<p class="crumb"><a href="/">홈</a> › <a href="/qa/">세무 Q&amp;A</a> › <a href="/qa/#{topic_of(p)}">{TOPIC_NAME[topic_of(p)]}</a></p>
{f'<p class="post-type"><span class="b-case">{type_name(p)}</span></p>' if type_name(p) else ""}<h1>{esc(p["title"])}</h1>
<p class="meta">{PERSON} 작성, {p["date"].replace("-", ".")}{upd}{blog}</p>
{asof("이 글은", p.get("updated") or p["date"])}
<div class="summary"><p class="label">핵심 요약</p>{md(p["summary"])}</div>
{vbox(VBY[VIDEO_OF_POST[p["slug"]]]) if p["slug"] in VIDEO_OF_POST else ""}{toc_html}{body_html}
{deadline_box(p)}
{faq_html}
{calc}
<details class="box fold laws"><summary class="label">근거 법령</summary><ul>{laws}</ul></details>
<div class="box author"><img src="/assets/profile.jpg" alt="김태형 세무사" width="84" height="84"><div><p><b>{PERSON}</b> ({NAME} 대표)</p><p style="color:var(--sub);font-size:15px">서울시 마을세무사(중랑구). 개인사업자·법인사업자 기장, 종합소득세, 양도소득세, <span style="white-space:nowrap">상속·증여세</span>, 경정청구 등의 세무업무를 수행합니다.</p></div></div>
{cta_box(p)}
{more_html}
<p class="fine">{p.get("updated", p["date"])} 기준 법령으로 작성한 일반적인 세법 정보이며, 개별 사안에 따라 결론이 달라질 수 있습니다. {esc(assume_txt(p["assume"])) if p.get("assume") else ""}<a href="/disclaimer/">이용 안내 및 면책</a></p>
</article></div>'''
    ld = [{"@type": "Article", "headline": p["title"], "description": p["description"],
           "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
           "author": {"@id": SITE + "/about/#person"}, "publisher": {"@id": SITE + "/#org"},
           "mainEntityOfPage": SITE + url, "inLanguage": "ko"},
          person_ld(),
          {"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "세무 Q&A", "item": SITE + "/qa/"},
              {"@type": "ListItem", "position": 3, "name": p["title"], "item": SITE + url}]}]
    if faqs:
        ld.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(md(a)).strip()}}
            for q, a in faqs]})
    write(f"qa/{p['slug']}/index.html", page(p["title"] + " | " + NAME, p["description"], url, art, "qa", ld))

def qa_item(p):
    return (f'<li><a href="/qa/{p["slug"]}/"><span class="t">{esc(p["title"])}</span>'
            f'<span class="s">{esc(p["description"])}</span>'
            f'<span class="m">{type_name(p) + SEP if type_name(p) else ""}{TOPIC_NAME[topic_of(p)]}{SEP}{p["date"]}</span></a></li>')


# ---------- 유튜브 영상 연결 (세친구 채널 중 김태형 세무사 단독 촬영분만 — 공동 출연분은 넣지 않음) ----------
# 순서 = 목록·Q&A 상단 노출 순서(앞 4개). 조회수 기준 정렬은 월 1회 확인해 이 순서를 바꿈. slug가 있는 영상만 요약 페이지를 만들고, 없으면 유튜브로 바로 연결
# 영상 데이터: content/video/<번호>-<slug>.json 한 편에 파일 하나 (2026.10.11 build.py에서 분리 — 예약 작업이 새 영상 초안을 파일로만 추가하도록)
#   '링크만' 영상(2026.11.28): points를 []로 두고 lead 한 줄만 — 상세 페이지에 영상 재생·한 줄 설명·상담 버튼만 나옴(목록·검색에는 똑같이 보임). cta 없으면 기본 문구
#   필수 키: k(편 번호 2자리), yt(유튜브 ID), title(유튜브 제목 그대로), card(목록 카드용 짧은 제목 — PC 한 줄(223px)에 맞게 19~20자 이내, 2026-12-29), date(업로드일 YYYY-MM-DD), topic(세무 Q&A 분류 키 — TOPICS 중 하나: biz·worker·vat·capital-gains·gift·audit·etc), slug, shot, lead, points[[소제목, 설명]...], cta, more[주소, 버튼글자](선택)
#   topic2(선택, 2026.12.06): 보조 분류 하나 — 영상 목록 분류 버튼에서 두 분류 모두에 보이고 개수에도 들어감
#   썸네일: assets/yt/v<k>.jpg (640x360)
def load_videos():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "video", "*.json"))):
        with open(f, encoding="utf-8") as fp:
            out.append(json.load(fp))
    out.sort(key=lambda v: (v["date"], v["k"]), reverse=True)
    for v in out:  # 분류가 없거나 틀리면 '기타'로 두고 빌드 때 알림(2026-10-15)
        if v.get("topic") not in TOPIC_NAME:
            print(f'  [영상 분류 확인 필요] {v.get("k")} {v.get("title","")[:30]} — topic {v.get("topic")!r} → etc')
            v["topic"] = "etc"
        if v.get("topic2") and (v["topic2"] not in TOPIC_NAME or v["topic2"] == v["topic"]):  # 보조 분류(2026.12.06) — 두 분류에 다 걸치는 편(예: 13편 증여·상속·매매 → 상속·증여세 + 양도소득세)
            print(f'  [영상 보조 분류 확인 필요] {v.get("k")} topic2 {v.get("topic2")!r} → 무시')
            v.pop("topic2")
        if sum(13 if "가" <= c <= "힣" else 6.2 if c in " ,·" else 8.5 for c in (v.get("card") or v["title"])) > 222:  # 카드 제목은 PC에서 한 줄(2026-12-29) — 넘치면 두 줄이 되므로 card 키로 짧게
            print(f'  [영상 카드 제목 김 — card 키로 20자 안팎으로 줄이기] {v.get("k")} {(v.get("card") or v["title"])[:30]}')
    return out

VIDEOS = load_videos()
VBY = {v["k"]: v for v in VIDEOS}
# 업무 분야 페이지에 붙일 관련 영상(영상이 생기면 여기에 추가)
SERVICE_VIDEO = {"bookkeeping": "04", "tax-filing": "05", "tax-planning": "02"}
VIDEO_OF_POST = {"simplified-taxpayer-tax-invoice": "03", "gift-tax-limit": "01", "input-vat-non-deduction": "05"}

def v_href(v):
    if v.get("slug"): return f'/video/{v["slug"]}/', ""
    return f'https://youtu.be/{v["yt"]}', ' target="_blank" rel="noopener"'

def vcard(v):
    h, t = v_href(v)
    return (f'<a class="vcard" href="{h}"{t} data-t="{v.get("topic", "etc")}{(" " + v["topic2"]) if v.get("topic2") else ""}"><span class="vth"><img src="/assets/yt/v{v["k"]}.jpg" alt="" loading="lazy" width="640" height="360"><i></i></span>'
            f'<b>{esc(v.get("card") or v["title"])}</b><span class="vd"><span class="vt">{TOPIC_NAME[v["topic"]]}</span>{SEP}{v["date"].replace("-", ".")}</span></a>')

def vstrip():
    return ('<section class="vstrip" aria-label="영상으로 보는 세무 Q&amp;A"><div class="vhead"><h2>영상으로 보는 세무 Q&amp;A</h2><a href="/video/">전체 보기 →</a></div>'
            '<div class="vgrid">' + "".join(vcard(v) for v in VIDEOS) + '</div></section>')

def vbox(v, label="▶ 영상으로 보기"):
    h, t = v_href(v)
    go = "영상과 요약 보기" if v.get("slug") else "유튜브에서 보기"
    return (f'<a class="vbox" href="{h}"{t}><span class="vth"><img src="/assets/yt/v{v["k"]}.jpg" alt="" loading="lazy" width="640" height="360"><i></i></span>'
            f'<span><span class="k">{label}</span><b>{esc(v["title"])}</b><span class="g">{go} →</span></span></a>')

VPLAYER_JS = """<script>document.querySelectorAll('.vplayer').forEach(function(el){function go(){el.innerHTML='<iframe src="https://www.youtube-nocookie.com/embed/'+el.dataset.yt+'?autoplay=1&rel=0" title="유튜브 영상" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';el.classList.add('on');}el.addEventListener('click',go);el.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go();}});});</script>"""

# ---------- 쇼츠 연결 (2026-12-06) ----------
# 데이터: content/shorts.json — _tools/shorts_sync.py 가 유튜브 업로드 관리표 '2. 쇼츠' 표에서 만든다(업로드 O·공개일 지남·원본 롱폼 요약 페이지 있음만).
#   손으로 고치는 곳은 exclude(쇼츠 번호: 사유) 뿐 — 시기가 지난 쇼츠를 뺄 때 쓴다.
# 표시: 영상 목록 위 '핵심만 콕' 줄(최신순, 분류 버튼과 같이 걸러짐) + 각 롱폼 요약 페이지 영상 아래 그 편 쇼츠 줄. 누르면 세로 팝업으로 재생(쇼츠별 페이지는 만들지 않음)
def load_shorts():
    f = os.path.join(ROOT, "content", "shorts.json")
    if not os.path.isfile(f): return []
    with open(f, encoding="utf-8") as fp: d = json.load(fp)
    ex = d.get("exclude", {})
    return [x for x in d.get("items", []) if x.get("k") in VBY and VBY[x["k"]].get("slug") and x.get("code") not in ex]
SHORTS = load_shorts()

def scard(x, line=False):
    v = VBY[x["k"]]
    t = v["topic"] + ((" " + v["topic2"]) if v.get("topic2") else "")
    pt = v.get("card") or v["title"]
    sub = f'<span class="sdesc">{esc(x["line"])}</span>' if line else f'<span class="sfrom">{esc(pt)}</span>'
    return (f'<button type="button" class="scard" data-yt="{x["yt"]}" data-t="{t}" data-href="/video/{v["slug"]}/" data-ptitle="{esc(pt)}" '
            f'data-title="{esc(x["title"])}" data-desc="{esc(x["line"])}"><span class="sth"><img src="https://i.ytimg.com/vi/{x["yt"]}/oar2.jpg" '
            f'onerror="this.onerror=null;this.src=\'https://i.ytimg.com/vi/{x["yt"]}/hqdefault.jpg\'" alt="" loading="lazy" width="150" height="267"><i></i></span>'
            f'<b>{esc(x["title"])}</b>{sub}</button>')

SHORTS_JS = """<div class="smodal" hidden><div class="sbox" role="dialog" aria-modal="true" aria-label="쇼츠 영상"><button type="button" class="sx" aria-label="닫기">×</button><div class="sframe"></div><div class="sinfo"><b></b><p></p><div class="sbtns"><a class="go" href="#"></a><a class="yt" href="#" target="_blank" rel="noopener">유튜브에서 보기</a></div></div></div></div>
<script>(function(){var m=document.querySelector('.smodal');if(!m)return;var fr=m.querySelector('.sframe'),go=m.querySelector('.go'),yt=m.querySelector('.yt'),last=null;
function open(c){last=c;fr.innerHTML='<iframe src="https://www.youtube-nocookie.com/embed/'+c.dataset.yt+'?autoplay=1&rel=0&playsinline=1" title="쇼츠 영상" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';
m.querySelector('b').textContent=c.dataset.title;m.querySelector('p').textContent=c.dataset.desc;
if(location.pathname===c.dataset.href){go.hidden=true}else{go.hidden=false;go.href=c.dataset.href;go.textContent='풀버전: '+c.dataset.ptitle+' →'}
yt.href='https://youtube.com/shorts/'+c.dataset.yt;m.hidden=false;document.documentElement.style.overflow='hidden';m.querySelector('.sx').focus();}
function close(){m.hidden=true;fr.innerHTML='';document.documentElement.style.overflow='';if(last)last.focus();}
document.querySelectorAll('.scard').forEach(function(c){c.addEventListener('click',function(){open(c)})});
m.addEventListener('click',function(e){if(e.target===m)close()});m.querySelector('.sx').addEventListener('click',close);
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!m.hidden)close()});
var mo=document.querySelector('.smore');if(mo)mo.addEventListener('click',function(){var s=mo.closest('.sstrip');s.classList.toggle('open');mo.textContent=s.classList.contains('open')?'접기':mo.dataset.l;});
function flt(){var b=document.querySelector('.vchips button.on');if(!b)return;var f=b.dataset.f,n=0;document.querySelectorAll('.sstrip .scard').forEach(function(c){var ok=f==='all'||(' '+c.dataset.t+' ').indexOf(' '+f+' ')>=0;c.hidden=!ok;if(ok)n++;});var s=document.querySelector('.vlist .sstrip');if(s)s.hidden=n===0;}
document.querySelectorAll('.vchips button').forEach(function(b){b.addEventListener('click',flt)});flt();
})();</script>"""

def build_videos():
    cards = "".join(vcard(v) for v in VIDEOS)
    vc = {}
    for v in VIDEOS:
        for t in [v["topic"]] + ([v["topic2"]] if v.get("topic2") else []): vc[t] = vc.get(t, 0) + 1
    sstrip_list = (f'<section class="sstrip" aria-label="핵심만 콕 — 쇼츠"><div class="shead"><h2>▶ 핵심만 콕</h2><span>쇼츠 {len(SHORTS)}개, 누르면 바로 재생</span>'
                   f'<button type="button" class="smore" data-l="전체 보기 ({len(SHORTS)})">전체 보기 ({len(SHORTS)})</button></div>'
                   f'<div class="srow">{"".join(scard(x) for x in SHORTS)}</div></section>') if SHORTS else ""
    vsech = '<div class="shead vsech"><h2>▶ 풀버전으로 끝까지</h2><span>전체 영상과 핵심 요약까지 한 페이지에서</span></div>\n' if SHORTS else ""
    vchips = (f'<div class="qchips vchips" role="group" aria-label="분류별 보기"><button class="on" data-f="all">전체 <em>{len(VIDEOS)}</em></button>'
              + "".join(f'<button data-f="{k}">{t} <em>{vc[k]}</em></button>' for k, t in TOPICS if vc.get(k)) + '</div>')
    body = f'''<div class="wrap" style="padding-top:36px">
<p class="crumb"><a href="/">홈</a> › <a href="/qa/">세무 Q&amp;A</a> › 영상으로 보는 세무 Q&amp;A</p>
<h1 style="color:var(--green);margin:6px 0 6px">영상으로 보는 세무 Q&amp;A</h1>
<p class="lead" style="margin:0 0 22px">김태형 세무사가 직접 설명하는 세금 영상입니다. 영상은 촬영 시점의 법령을 기준으로 합니다.</p>
{vchips}
<div class="vlist">{sstrip_list}</div>
{vsech}<div class="vgrid vall">{cards}</div>
<p class="rel-back" style="margin:28px 0 48px"><a href="/qa/">← 세무 Q&amp;A 목록</a><span class="sp"> </span><a href="{YOUTUBE}" target="_blank" rel="noopener">유튜브 채널 바로가기</a></p>
</div>'''
    vjs = """<script>(function(){var bs=document.querySelectorAll('.vchips button'),cs=document.querySelectorAll('.vall .vcard');function go(f){bs.forEach(function(b){b.classList.toggle('on',b.dataset.f===f)});cs.forEach(function(c){c.hidden=!(f==='all'||(' '+c.dataset.t+' ').indexOf(' '+f+' ')>=0)});}
bs.forEach(function(b){b.addEventListener('click',function(){go(b.dataset.f);history.replaceState(null,'',b.dataset.f==='all'?location.pathname:'#'+b.dataset.f);})});var h=location.hash.slice(1);if(h&&document.querySelector('.vchips button[data-f="'+h+'"]'))go(h);})();</script>"""
    write("video/index.html", page(f"영상으로 보는 세무 Q&A | {NAME}", "세무회계택 김태형 세무사가 직접 설명하는 세금 영상 모음입니다.", "/video/", body + vjs + (SHORTS_JS if SHORTS else ""), "qa"))
    for v in VIDEOS:
        if not v.get("slug"): continue
        pts = v.get("points") or []  # 2026.11.28 '링크만' 영상(보도자료·개정안·마감 안내처럼 시한형)은 points 없이 lead 한 줄만 — 내용 정리 칸을 뺌
        li = "".join(f"<li><b>{esc(a)}</b>{esc(b)}</li>" for a, b in pts)
        vlist = f'<h2>영상 내용 정리</h2>\n<ol class="vpts">{li}</ol>\n' if pts else ""
        vcta = v.get("cta") or "본인의 상황에 맞추어 확인이 필요하시면<br>편하게 문의해 주세요."
        more = f'<a class="btn ghost" href="{v["more"][0]}">{v["more"][1]}</a>' if v.get("more") else ""
        url = f'/video/{v["slug"]}/'
        mine = sorted([x for x in SHORTS if x["k"] == v["k"]], key=lambda x: x["code"])
        sin = (f'<section class="sstrip sin" aria-label="이 영상의 쇼츠"><div class="shead"><strong class="sh">▶ 핵심만 콕</strong><span>이 영상의 쇼츠 {len(mine)}개</span></div>'
               f'<div class="srow">{"".join(scard(x, True) for x in mine)}</div></section>\n') if mine else ""
        art = f'''<div class="narrow"><article>
<p class="crumb"><a href="/">홈</a> › <a href="/qa/">세무 Q&amp;A</a> › <a href="/video/">영상으로 보는 세무 Q&amp;A</a></p>
{vid_h1(v["title"])}
<p class="meta"><a class="b-t" href="/qa/#{v["topic"]}">{TOPIC_NAME[v["topic"]]}</a>{(' <a class="b-t" href="/qa/#' + v["topic2"] + '">' + TOPIC_NAME[v["topic2"]] + '</a>') if v.get("topic2") else ""} {PERSON} 직접 설명, {v["date"].replace("-", ".")} 유튜브 업로드{(' <span class="kp">(' + v["shot"] + ')</span>') if v.get("shot") else ""}<a class="mlink" href="https://youtu.be/{v["yt"]}" target="_blank" rel="noopener">유튜브에서 보기</a></p>
{asof("이 영상은", v["date"], v.get("shot"))}
<div class="vplayer" data-yt="{v["yt"]}" role="button" tabindex="0" aria-label="영상 재생"><img src="/assets/yt/v{v["k"]}.jpg" alt="영상 썸네일" width="640" height="360"><i></i></div>
{sin}<div class="summary"><p class="label">이 영상의 핵심 요약</p><p>{v["lead"]}</p></div>
{vlist}<div class="cta-box"><p>{vcta}</p><div class="btns"><a class="btn kakao" href="/contact/">상담 신청</a>{more}</div></div>
<p class="rel-back"><a href="/video/">← 영상 목록</a><span class="sp"> </span><a href="/qa/">세무 Q&amp;A 목록</a></p>
<p class="fine">영상 촬영 시점의 법령을 기준으로 한 일반적인 세법 정보이며, 개별 사안에 따라 결론이 달라질 수 있습니다. <a href="/disclaimer/">이용 안내 및 면책</a></p>
</article></div>
{VPLAYER_JS}{SHORTS_JS if mine else ""}'''
        ld = [{"@type": "VideoObject", "name": v["title"], "description": re.sub("<[^>]+>", "", v["lead"]),
               "thumbnailUrl": f'{SITE}/assets/yt/v{v["k"]}.jpg', "uploadDate": (v["date"] if "T" in v["date"] else v["date"] + "T00:00:00+09:00"),  # 시간대 포함(서치콘솔 동영상 경고, 2026-11-09)
              
               "embedUrl": f'https://www.youtube.com/embed/{v["yt"]}', "contentUrl": f'https://www.youtube.com/watch?v={v["yt"]}'}]
        write(f"video/{v['slug']}/index.html", page(v["title"] if len(v["title"]) + len(NAME) + 3 > 60 else f'{v["title"]} | {NAME}',  # 검색 결과에서 잘리지 않게 긴 제목은 상호 생략 (2026-11-28)
           re.sub("<[^>]+>", "", v["lead"]), url, art, "qa", ld))

def date_tag(p):
    return '<span class="d">' + p["date"].replace("-", ".") + '</span>'

def tp2_tag(p):
    """애매한 글은 보조 분류 태그를 하나 더 표시(필터는 주 분류 기준). 태그 2개인 카드는 날짜를 빼서 줄 맞춤 — 2026-10-14"""
    t2 = p.get("topic2")
    return f'<span class="b-t b-t2">{TOPIC_NAME[t2]}</span>' if t2 in TOPIC_NAME and t2 != topic_of(p) else ""

def qa_card(p, big=False):
    tp = topic_of(p)
    badge = '<span class="b-new">최신 글</span>' if big else ""
    if type_name(p): badge += f'<span class="b-case">{type_name(p)}</span>'
    if p["slug"] in VIDEO_OF_POST: badge += '<span class="b-vid">▶ 영상</span>'
    return (f'<a class="qcard{" big" if big else ""}" href="/qa/{p["slug"]}/" data-t="{tp}">'
            f'<span class="qm">{badge}<span class="b-t">{TOPIC_NAME[tp]}</span>{tp2_tag(p) or date_tag(p)}</span>'
            f'<b>{esc(p["title"])}</b><span class="qs">{esc(p["description"])}</span><span class="go">자세히 보기 →</span></a>')

def build_qa_index(posts):
    counts = {}
    for p in posts:
        counts[topic_of(p)] = counts.get(topic_of(p), 0) + 1
    chips = f'<button class="on" data-f="all">전체 <em>{len(posts)}</em></button>' + "".join(
        f'<button data-f="{k}">{t} <em>{counts[k]}</em></button>'
        # 2026-10-20: 글이 많은 분류부터, '기타'는 맨 뒤 (분류가 늘어도 순서가 흐트러지지 않게)
        for k, t in sorted([(k, t) for k, t in TOPICS if counts.get(k)], key=lambda x: (x[0] == "etc", -counts[x[0]])))
    big = qa_card(posts[0], True) if posts else '<p class="lead">준비 중입니다.</p>'
    cards = "".join(qa_card(p) for p in posts[1:])
    body = f'''<div class="wrap qa-page" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 6px">세무 Q&amp;A</h1>
<p class="lead" style="margin:0 0 20px">자주 묻는 세금 질문을 근거 조문과 함께 정리했습니다.<br>궁금하신 내용을 편하게 검색해 보세요.</p>
{SEARCH_BOX}
<div class="qchips" role="group" aria-label="종류별 보기">{chips}</div>
{vstrip()}
<div class="qa-feed">{big}<div class="qgrid">{cards}</div></div>
<p class="qa-none" hidden></p>
<div class="qa-more-wrap"><button class="qa-more" hidden></button></div>
<div class="blog-band"><div><span class="k">네이버 블로그</span><b>블로그에는 세금 소식을 먼저 올리고 있습니다</b></div><a class="btn ghost" href="{BLOG}" target="_blank" rel="noopener">블로그 전체 글 보기 →</a></div>
</div>
<script src="/qa.js" defer></script>'''
    write("qa/index.html", page("세무 Q&A | " + NAME, "종합소득세, 양도소득세, 상속세, 증여세, 부가가치세, 원천세 등 자주 묻는 세금 질문을 세무사가 조문 근거와 함께 분류별로 정리했습니다. 서울 동대문구 청량리 세무회계택 김태형 세무사.", "/qa/", body, "qa"))

# ---------- 고정 페이지 ----------
# 홈·기장 서비스 페이지 공통 — 세무회계택의 기준(특장점)
WHY = [
    ("세무사 직접 응대",
     "상담부터 신고서 최종 검토까지 대표 세무사가 직접 진행합니다.\n어떤 방법으로 연락하셔도 대표 세무사가 직접 확인합니다."),
    ("수수료 공개",
     "기장료와 신고 수수료를 미리 공개해 두었습니다.\n직원 없는 1인 사업자의 월 기장료는 70,000원부터입니다(간이과세 기준, 부가세 별도)."),
    ("기장 거래처 수수료 할인",
     "기장 거래처는 양도·상속·증여세 같은 다른 업무 수수료를 20% 할인해 드립니다."),
    ("기장 거래처 보조금 정보 제공",
     "해당될 만한 지원사업·보조금 공고를 골라 알려 드립니다.\n신청 요건은 공고 기관에서 직접 확인하셔야 합니다.", "준비 중"),
]

def why_cards(items=None):
    src = WHY if items is None else items
    out = []
    for i, it in enumerate(src, 1):
        soon = it[2] if len(it) > 2 else ""
        cls = "card svc soon" if soon else "card svc"
        em = f"<em>{esc(soon)}</em>" if soon else ""
        out.append(f'<div class="{cls}"><i>{i:02d}</i><b>{esc(it[0])}</b><span>{esc(it[1]).replace(chr(10), "<br>")}</span>{em}</div>')
    return "".join(out)

SERVICES = [
    ("bookkeeping", "세무기장", "개인사업자·법인사업자의 장부를 작성하고 매달 세무 업무를 관리해 드립니다."),
    ("tax-filing", "세금 신고대리", "부가가치세·종합소득세·법인세·원천세 등을 신고해 드립니다."),
    ("capital-gains", "양도소득세", "주택·토지 등을 팔기 전 세액 검토와 매도 후 신고를 해 드립니다."),
    ("inheritance-tax", "상속세", "예상 상속세 계산과 재산 평가, 상속세 신고를 해 드립니다."),
    ("gift-tax", "증여세", "증여 전 방법별 세액 비교와 증여세 신고를 해 드립니다."),
    ("refund-claim", "경정청구", "이미 납부한 세금에서 누락된 공제·감면을 확인해 환급을 청구해 드립니다."),
]
PLANNING = ("tax-planning", "절세상담", "신고·거래 전에 선택지별 세금을 미리 비교해 드립니다.")
AUDIT = ("tax-audit", "세무조사 대응", "세무조사·소명 요청에 필요한 자료를 준비하고 대응해 드립니다.")  # 소수 업무라 첫 화면에서 빼고 목록 맨 뒤로(2026-12-29 대표님)
ALL_SERVICES = SERVICES + [PLANNING, AUDIT]

# 서비스별 상세 — 사실 확인이 필요한 수치·기한·조문은 넣지 않음(개별 Q&A 글에서 조문과 함께 다룸)
SERVICE_DETAIL = {
    "bookkeeping": {
        "intro": "개인사업자·법인사업자의 매출·매입 자료를 매달 정리해 장부를 작성하고, 세금 신고까지 진행합니다.",
        "do": ["매출·매입 증빙 정리와 장부 작성", "부가가치세, 종합소득세 또는 법인세 신고", "직원·프리랜서 인건비에 대한 원천세 신고", "신고 전 예상 세액 안내"],
        "for": ["사업을 시작해 장부를 처음 맡기시는 분", "매출이 늘어 장부 작성이 부담되시는 분", "직접 신고하다가 누락이 걱정되시는 분"],
        "calc": ("/calculators/bookkeeping-fee/", "기장료 계산기로 월 기장료 확인해 보기"),
    },
    "tax-filing": {
        "intro": "기장은 맡기지 않고 세금 신고만 필요하신 사업자의 신고를 대리합니다.",
        "do": ["부가가치세 신고", "종합소득세 신고", "법인세 신고", "원천세 신고"],
        "for": ["신고 시기에만 도움이 필요하신 분", "지난 신고 내용을 한 번 점검받고 싶으신 분"],
    },
    "capital-gains": {
        "intro": "주택·토지·상가를 양도하기 전에 세액을 먼저 검토하고, 양도 후에는 양도소득세 신고를 진행합니다.",
        "do": ["팔기 전 예상 양도소득세 계산", "비과세·감면 적용 여부 검토", "취득가액·필요경비 자료 확인", "양도소득세 신고"],
        "for": ["매도 시기나 방법을 정하기 전이신 분", "비과세 적용 여부를 확인하고 싶으신 분", "이미 계약을 마치고 신고를 앞두신 분"],
        "calc": ("/calculators/capital-gains/", "양도소득세 계산기로 먼저 확인해 보기"),
    },
    "inheritance-tax": {
        "intro": "예상 상속세 계산과 재산 평가부터 상속세 신고까지 함께 진행합니다.",
        "do": ["예상 상속세 계산", "상속 재산 파악과 평가", "상속세 신고"],
        "for": ["가족이 돌아가신 뒤 상속 절차를 앞두신 분", "상속세가 나올지 미리 확인하고 싶으신 분"],
    },
    "gift-tax": {
        "intro": "증여하기 전에 방법별 세액을 비교하고, 증여세 신고까지 함께 진행합니다.",
        "do": ["예상 증여세 계산", "증여 전 방법·시기별 세액 비교", "증여세 신고"],
        "for": ["자녀에게 자금·부동산 증여를 계획하시는 분", "가족에게 이미 재산을 받아 신고를 앞두신 분"],
    },
    "refund-claim": {
        "intro": "이미 신고한 세금에서 누락된 공제·감면을 확인하고, 경정청구로 환급을 청구합니다.",
        "do": ["지난 신고서 검토", "누락된 세액공제·감면 확인", "경정청구서 작성과 제출", "환급 진행 상황 확인"],
        "for": ["직원을 채용했거나 창업한 뒤 공제·감면을 받지 않으신 분", "지난 신고가 정확한지 점검이 필요하신 분"],
        "note": "경정청구는 청구할 수 있는 기간이 정해져 있어, 해당 연도가 기간 안에 있는지부터 확인합니다.",
    },
    "tax-audit": {
        "intro": "세무조사 통지나 소명 요청을 받았을 때 필요한 자료를 준비하고 과정 전반에 대응합니다.",
        "do": ["조사·소명 요청 내용 검토", "제출 자료 준비", "소명서 작성", "조사 진행 과정 대응", "조세불복 대리 (이의신청·심사청구·심판청구)"],
        "for": ["세무서에서 소명 요청이나 해명 안내를 받으신 분", "세무조사 사전통지를 받으신 분", "세금 고지를 받았는데 결과에 동의하기 어려우신 분"],
    },
    "tax-planning": {
        "intro": "사업 시작, 부동산 매매, 증여·상속처럼 세금이 크게 달라지는 결정을 하기 전에 선택지별 세금을 비교해 드립니다.",
        "do": ["상황별 선택지 정리", "선택지별 예상 세액 비교", "필요한 서류와 일정 안내"],
        "for": ["개인사업자와 법인사업자 중 고민하시는 분", "부동산 매매·증여 방법을 정하기 전이신 분"],
    },
}

SEARCH_BOX = """<div class="search" data-search>
<label for="q" class="search-label">세금 궁금한 점, 단어나 문장으로 편하게 검색해 보세요</label>
<div class="search-row"><input id="q" type="search" placeholder="예: 증여세 한도 / 부모님께 1억 받으면 세금 내나요?" autocomplete="off"><button type="button">검색</button></div>
<div class="search-out" aria-live="polite"></div>
</div>
<script src="/search.js" defer></script>"""

# 업무 안내 페이지 검색어(2026.10.14) — 줄임말·일상어 포함
SVC_KW = {
 "bookkeeping": "세무기장 기장 장부 기장료 기장 맡기기 세무사 사무실 개인사업자 법인사업자 매출 매입 정리 월 기장료",
 "tax-filing": "신고대리 세금 신고 대행 부가세 부가가치세 종소세 종합소득세 법인세 원천세 사업장현황신고 면세사업자",
 "capital-gains": "양도세 양도소득세 집 팔 때 주택 매도 상가 토지 1세대 1주택 비과세 다주택 중과 장특 장기보유특별공제",
 "inheritance-tax": "상속세 상증세 상속 부모님 재산 물려받기 유산 상속재산 상속 신고",
 "gift-tax": "증여세 상증세 증여 부모님 자녀 재산 물려주기 사전증여 증여 신고",
 "refund-claim": "경정청구 환급 돌려받기 더 낸 세금 잘못 낸 세금 빠뜨린 공제 감면 누락 5년",
 "tax-audit": "세무조사 소명 해명 자료 요청 통지 조세불복 이의신청 심사청구 심판청구 국세청",
 "tax-planning": "절세 절세상담 세금 줄이기 미리 상담 세무 상담 상담료 사전 검토",
}
# 검색에 함께 걸리게 할 도구·안내 페이지(2026.10.13)
SEARCH_TOOLS = [
 ("기장료 계산기", "/calculators/bookkeeping-fee/", "계산기",
  "매출액을 넣으면 수수료 기준표에 따른 월 기장료가 바로 산출됩니다. 1인 사업자 20% 할인도 반영됩니다.",
  "기장료 기장 수수료 보수 세무대리 비용 얼마 간이과세 일반과세 법인"),
 ("경정청구 확인 계산기", "/calculators/amended-return/", "계산기",
  "2021~2025년분 누락된 창업감면·중소기업 특별세액감면·통합고용세액공제, 근로자 부양가족·월세 공제를 돌려받을 수 있는지 범위로 확인하고 1차 무료 검토를 접수합니다.",
  "경정청구 환급 돌려받기 놓친 세금 창업감면 창업중소기업 세액감면 생계형 청년 군복무 중소기업 특별세액감면 통합고용세액공제 고용증대 부양가족 월세 세액공제 5년"),
 ("증여세 계산기", "/calculators/gift-tax/", "계산기",
  "관계별 공제, 10년 합산, 혼인·출산 공제를 반영한 예상 증여세를 계산합니다.",
  "증여세 증여 계산 공제 한도 부모 부모님 조부모 할머니 할아버지 배우자 자녀 아들 딸 손주 혼인 출산 결혼자금 전세자금 용돈 돈 받으면"),
 ("양도소득세 계산기", "/calculators/capital-gains/", "계산기",
  "주택(비과세·과세·다주택 중과)과 상가·토지(비사업용 토지 포함)를 나눠 보유·거주 기간별 예상 양도세를 계산합니다. 참고용입니다.",
  "양도세 양도소득세 집 팔 때 주택 매도 1주택 비과세 12억 고가주택 장기보유특별공제 다주택 중과 2주택 3주택 상가 토지 비사업용"),
 ("1주택 양도세 연도별 비교 계산기", "/calculators/one-house-capital-gains/", "계산기",
  "12억원이 넘는 1세대 1주택을 2027년, 2028년, 2029년부터 팔 때의 세금을 나란히 비교합니다.",
  "1주택 양도세 양도소득세 고가주택 12억 장기보유특별공제 장기거주 소득공제 거주기간 보유기간 2028년 2029년 개편"),
 ("상속세 간단 계산기", "/calculators/inheritance-tax/", "계산기",
  "배우자와 자녀 수, 상속재산과 채무를 넣으면 상속세가 나올지와 예상 금액 범위를 계산합니다. 참고용입니다.",
  "상속세 상속 계산 부모님 돌아가시면 면제한도 10억 5억 일괄공제 배우자 상속공제 자녀 재산 물려받기"),
 ("비사업용 토지 양도세 계산기", "/calculators/non-business-land/", "계산기",
  "비사업용 토지를 2027년까지 팔 때와 2028년부터 팔 때의 양도세를 나란히 비교합니다.",
  "비사업용 토지 땅 시골 땅 농지 밭 논 임야 산 나대지 양도세 양도소득세 2028년 장기보유특별공제 배제 중과 10% 20%"),
 ("1주택 취득세 계산기", "/calculators/acquisition-tax/", "계산기",
  "주택 1채를 살 때 취득세·지방교육세·농어촌특별세를 생애최초 감면 적용 여부별로 계산합니다.",
  "취득세 지방세 생애최초 감면 집 매수 아파트 지방교육세 농어촌특별세"),
 ("신고기한 계산기", "/calculators/filing-deadline/", "계산기",
  "양도소득세 예정신고·증여세·상속세·취득세·해외주식 양도세·사업자등록 기한을 주말·공휴일 연기까지 반영해 계산합니다.",
  "신고기한 신고기간 언제까지 마감 기한 양도세 신고기한 증여세 신고기한 상속세 신고기한 취득세 60일 사업자등록 20일 해외주식 양도세 5월 가산세 기한 후 신고 공휴일"),
 ("급여 실수령액·4대보험 계산기", "/calculators/four-insurance/", "계산기",
  "월 급여를 넣으면 4대보험과 소득세를 뺀 실수령액이, 세후 금액을 넣으면 필요한 세전 급여가 산출됩니다.",
  "4대보험 사대보험 실수령액 월급 급여 국민연금 건강보험 고용보험 소득세 원천징수"),
 ("프리랜서 3.3%·2.2% 계산기", "/calculators/freelancer-withholding/", "계산기",
  "지급액을 넣으면 3.3%(2027년 지급분부터 2.2%)를 원천징수한 실제 지급액이, 세후 금액을 넣으면 계약해야 할 지급액이 산출됩니다.",
  "프리랜서 3.3 삼점삼 원천징수 2.2 인적용역 사업소득 지급액"),
 ("오시는 길", "/location/", "안내",
  "청량리역 4번 출구 도보 1~2분, 롯데캐슬SKY-L65 섹션오피스 13층 1313호. 1호선·기차·버스·자차별 사진 안내.",
  "오시는길 오는 길 위치 주소 지도 주차 찾아가는 길 청량리역 사무실 방문 길찾기"),
 ("상담 신청", "/contact/", "안내",
  "전화·카카오톡·이메일·상담 신청 양식으로 문의하실 수 있습니다.",
  "문의 상담 신청 연락처 전화번호 카톡 카카오톡 이메일 메일 예약 상담 예약"),
 ("사무소 소개", "/about/", "안내",
  "세무회계택 김태형 세무사의 이력과 업무 분야, 오시는 길 안내입니다.",
  "소개 세무사 김태형 대표 경력 이력 사무소"),
 ("수수료 안내", "/fees/", "안내",
  "기장료·신고대리·양도·상속·증여·상담 수수료를 구간별로 공개하고 있습니다.",
  "보수 수수료 기장료 신고 대리 비용 가격 얼마 상담료 견적"),
]

def build_search_index(posts):
    items = []
    for p in posts:
        faq_md = p["body"].split("## 자주 묻는 질문", 1)[1] if "## 자주 묻는 질문" in p["body"] else ""
        qs = re.findall(r"^### (.+)$", faq_md, re.M)
        heads = re.findall(r"^## (.+)$", p["body"].split("## 자주 묻는 질문", 1)[0], re.M)
        items.append({"t": p["title"], "u": f"/qa/{p['slug']}/", "c": TOPIC_NAME[topic_of(p)],
                      "s": strip_tags(md(p["summary"])).strip(), "h": heads + qs, "k": p.get("keywords", "")})
    for v in VIDEOS:  # 영상 요약 페이지도 검색에 걸리게(2026.10.11)
        if not v.get("slug"): continue
        items.append({"t": v["title"], "u": f"/video/{v['slug']}/", "c": "영상",
                      "s": re.sub("<[^>]+>", "", v["lead"]), "h": [a for a, b in (v.get("points") or [])],
                      "k": " ".join(b for a, b in (v.get("points") or []))})
    for k, t, d in ALL_SERVICES:  # 업무 안내 페이지도 검색에 걸리게(2026.10.14)
        items.append({"t": t + " 안내", "u": f"/services/{k}/", "c": "업무 안내", "s": d, "h": [], "k": SVC_KW.get(k, t)})
    for t, u, c, sm, kw in SEARCH_TOOLS:  # 계산기·수수료 안내도 검색에 걸리게(2026.10.13)
        items.append({"t": t, "u": u, "c": c, "s": sm, "h": [], "k": kw})
    write("search-index.json", json.dumps(items, ensure_ascii=False))

def build_home(posts):
    svc = "".join(f'<a class="card svc" href="/services/{k}/"><b>{t}</b><span>{d}</span></a>' for k, t, d in SERVICES)  # 홈 업무 분야: 순서 의미 없어 번호 뺌(2026.10.11)
    latest = "".join(qa_item(p) for p in posts[:5]) or '<li><p class="lead">준비 중입니다.</p></li>'
    body = f'''<div class="hero hero-c1"><div class="hero-img d" role="img" aria-label="조세법전과 연잎이 담긴 그릇이 놓인 책상"></div><div class="wrap">
<div class="copy">
<p class="eyebrow"><span class="rule"></span>서울 동대문구 청량리, {NAME} {PERSON}</p>
<h1>근거는 정확하게,<br>마음은 편안하게</h1>
<p>개인사업자·법인사업자 기장, 종합소득세, 양도소득세, <span style="white-space:nowrap">상속·증여세</span>, 경정청구 등의 세무업무를 수행합니다.</p>
<div class="btns"><a class="btn kakao" href="/contact/">상담 신청</a><a class="btn kk" href="{KAKAO}" target="_blank" rel="noopener"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡 상담</a><a class="btn ghost" href="/location/">오시는 길</a></div>
</div>
<div class="hero-img m" aria-hidden="true"></div>
<a class="ccard" href="/calculators/gift-tax/"><span class="t">세금 계산기</span><b>증여세, 1분 만에 계산해 보기 →</b></a>
<a class="pcard" href="/about/"><img src="/assets/profile-avatar.webp" alt="" width="56" height="56"><span><b>{PERSON}</b><span class="g">소개 보기 →</span></span></a>
</div></div>
<div class="wrap">
<section class="block search-block">{SEARCH_BOX}</section>
</div><section class="block alt"><div class="wrap"><h2 class="sec">업무 분야</h2><div class="grid svc-grid">{svc}</div>
<div class="band"><div><b>절세상담</b><span>어느 분야든 신고·거래 전에 먼저 확인해 보면 선택지가 넓어집니다.</span></div><a class="btn primary" href="/services/tax-planning/">자세히 보기</a></div></div></section><div class="wrap">
<section class="block"><h2 class="sec">세무회계택의 특징</h2><div class="grid why-grid">{why_cards()}</div></section>
{('<section class="block lead-block" id="lead"><div class="lead-duo">' + lead_form(None, "lh") + check_card() + '</div></section>') if LEAD_ENABLED else ""}
<section class="block"><h2 class="sec">최근 올라온 세금 Q&amp;A</h2><ul class="qa-list">{latest}</ul><p style="margin-top:16px;font-family:var(--sans)"><a href="/qa/">전체 보기 →</a></p></section>
</div><section class="block alt"><div class="wrap"><h2 class="sec">세금 계산기</h2><p class="lead">조문을 기준으로 만든 간편 세금 계산기입니다. 결과는 참고용으로 활용해 주세요.</p><div class="grid calc-grid">{calc_cards(True)}</div><p style="margin-top:16px;font-family:var(--sans)"><a href="/calculators/">계산기 전체 보기 →</a></p></div></section><div class="wrap">
<section class="block"><h2 class="sec">문의 안내</h2>
<div class="contact-row"><a href="tel:{TEL}"><span>전화</span><b>{TEL}</b></a><a href="#lead"><span>온라인 문의</span><b>상담 신청 →</b></a><a href="{KAKAO}" target="_blank" rel="noopener"><span>카카오톡</span><b>카카오톡채널 - 세무회계택</b></a><a href="mailto:{EMAIL}"><span>이메일</span><b>{EMAIL}</b></a><a href="/location/"><span>오시는 길</span><b>동대문구 왕산로 200 →</b></a></div>
<p class="note">외근·상담 중에는 통화 연결이 어려울 수 있습니다. 카카오톡 채널이나 이메일로 남겨 주시면 확인 후 연락드리겠습니다.</p>
</section></div>'''
    write("index.html", page(f"{NAME} {PERSON} | 청량리·동대문 양도·상속·기장",
                             "청량리역 4번 출구 세무회계택. 양도소득세·상속세·증여세 신고, 경정청구, 개인사업자·법인사업자 기장을 대표 세무사가 직접 진행합니다.",
                             "/", body, "home", [person_ld()]))


# 홈 첫 화면 업무 분야 짧은 설명(2026-12-27)
HOME_SVC_SUB = {"bookkeeping": "매달 장부 작성과 관리", "tax-filing": "부가세, 종합소득세 등", "capital-gains": "팔기 전 검토부터 신고까지",
                "inheritance-tax": "재산 평가부터 신고까지", "gift-tax": "방법별 비교부터 신고까지", "refund-claim": "더 낸 세금 환급 청구"}

def build_home_v2(posts, out="index.html"):
    """홈 구조 개편 시안(2026-10-14): 첫 화면 → 대표 세무사 → 업무 분야 → 수수료 → 진행 → 더 알아보기 → 연락."""
    svc = "".join(f'<a class="card svc" href="/services/{k}/"><b>{t}</b><span>{d}</span></a>' for k, t, d in SERVICES)
    qa3 = "".join(f'<li><a href="/qa/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in posts[:3])
    assert all(u in CALC_SHORT for _, _, _, L in CALC_GROUPS for u, _ in L), "CALC_SHORT에 짧은 이름이 없는 계산기가 있습니다"
    calcs = "".join(f'<a href="{u}">{CALC_SHORT[u]}</a>' for _, _, _, L in CALC_GROUPS for u, _ in L)  # 목록 묶음에서 자동으로(2026-12-29)
    kk_ic = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>'
    hsvc = '<nav class="hf-svc sA" aria-label="업무 분야"><div class="h"><b class="t">업무 분야</b><a href="/services/tax-planning/">신고 전 절세상담도 가능합니다</a></div><div class="g">' + "".join(f'<a href="/services/{k}/"><span>{t}<small>{HOME_SVC_SUB[k]}</small></span></a>' for k, t, d in SERVICES) + '</div><a class="hf-fee" href="/fees/"><span>업무별 수수료 보기<small>기장부터 상속·증여까지</small></span></a></nav>'
    n_calc = sum(1 for x in SEARCH_TOOLS if x[2] == "계산기"); n_vid = sum(1 for v in VIDEOS if v.get("slug"))
    chips = "".join(f'<button type="button" data-q="{q}"{c}>{q}</button>' for q, c in (("증여세", ""), ("양도세", ""), ("상속세", ""), ("부가세", ""), ("종합소득세", ' class="hf-pc"'), ("기장료", "")))
    body = f'''<div class="hf hb"><div class="wrap"><div class="hf-top"><div class="hf-l">
<h1 class="hf-h1">궁금한 세금, 먼저 검색해 보세요</h1>
<p class="hf-sub"><span class="hf-pc">단어 하나만 넣으셔도 </span>글과 영상, 계산기를 함께 찾아 드립니다.</p>
</div>
<div class="hf-arc">
<a href="/qa/"><b><i class="hf-pc">글로 보는 </i>세무 Q&amp;A</b><em>{len(posts)}<small>편</small></em></a>
<a href="/video/"><b><i class="hf-pc">영상으로 보는 세무 Q&amp;A</i><i class="hf-mo">영상 Q&amp;A</i></b><em>{n_vid}<small>편</small></em></a>
<a href="/calculators/"><b><i class="hf-pc">바로 쓰는 </i>세금 계산기</b><em>{n_calc}<small>개</small></em></a>
</div>
<div class="hf-find" data-search><div class="hf-s"><input id="q" type="search" aria-label="세금 검색" placeholder="예: 부모님께 1억 받으면?" autocomplete="off"><button type="button">검색</button></div>
<p class="hf-ch"><span>자주 찾는 검색어</span>{chips}</p>
<div class="search-out" aria-live="polite"></div></div>
</div>
{hsvc}
<div class="hf-act act4"><a class="p" href="/contact/"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" d="M6 3h9l4 4v14H6zM9.5 11h6M9.5 15h6"/></svg><b>상담 신청</b></a>
<a class="k" href="{KAKAO}" target="_blank" rel="noopener">{kk_ic}<b>카카오톡<i class="hf-pc"> 상담</i></b></a>
<a class="l" href="/location/"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 2a7.5 7.5 0 0 0-7.5 7.5C4.500 15 12 22 12 22s7.500-7 7.500-12.500A7.500 7.500 0 0 0 12 2zm0 10.300a2.800 2.800 0 1 1 0-5.600 2.800 2.800 0 0 1 0 5.600z"/></svg><b>오시는 길</b></a>
<a class="t" href="tel:{TEL}"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.800c1.400 2.800 3.700 5 6.500 6.500l2.200-2.200c.3-.3.7-.4 1-.2 1.100.4 2.300.6 3.600.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.600 21 3 13.400 3 4c0-.6.4-1 1-1h3.500c.6 0 1 .4 1 1 0 1.200.2 2.400.6 3.600.1.4 0 .7-.2 1z"/></svg><b>{TEL}</b></a></div>
</div></div>
<script src="/search.js" defer></script>
<script>(function(){{var a=document.querySelector(".hf-act");if(!a||!window.IntersectionObserver)return;new IntersectionObserver(function(e){{document.body.classList.toggle("act-in",e[0].isIntersecting)}}).observe(a)}})();</script>
<section class="h2-rep"><div class="wrap h2-rep-in">
<div class="h2-rep-ph"><img src="/assets/profile-upper.webp" alt="{PERSON}" width="520" height="525" loading="lazy"></div>
<div class="h2-rep-tx">
<h2>김태형 <span>세무사</span></h2>
<a class="h2-more" href="/about/">소개 자세히 보기 →</a>
<p class="h2-rep-q">법령과 자료를 근거로 먼저 검토하고, 결과를 명확하게 설명드립니다.</p>
<dl class="h2-cv"><dt>학력</dt><dd>고려대학교 공과대학 졸업</dd><dt>경력</dt><dd>現 서울시 마을세무사 (중랑구)<br>前 윤택스<br>前 포스코건설</dd><dt>활동</dt><dd class="h2-act"><a class="act" href="{BLOG}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="5" fill="#03C75A"/><path fill="#fff" d="M13.6 12.4 10.2 7.5H7.4v9h3v-4.9l3.4 4.9h2.8v-9h-3z"/></svg>네이버 블로그 <span>세금 소식·업무 사례</span></a><a class="act" href="{YOUTUBE}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="4.5" width="22" height="15" rx="4.5" fill="#FF0000"/><path fill="#fff" d="M10 8.8v6.4l5.5-3.2z"/></svg>유튜브 채널 <span>영상으로 보는 세금</span></a></dd></dl>
</div></div><div class="wrap hb-pts"><div class="hf-pts">
<div><b>대표 세무사가 직접 진행합니다</b><p>상담부터 신고서 최종 검토까지 맡습니다.</p></div>
<div><b>수수료를 미리 공개합니다</b><p>1인 사업자 기장료는 월 70,000원부터입니다.</p></div>
<div><b>기장 거래처는 20% 할인됩니다</b><p>양도·상속·증여세 등 다른 업무에 적용합니다.</p></div>
</div></div>
</section>
<section class="block alt hf-flow"><div class="wrap">{HOME_FLOW_HTML}</div></section>
<div class="wrap"><section class="block">
<div class="fee-hd"><h2 class="sec">세무 수수료, <span class="kp">먼저 확인해 보세요</span></h2><p class="ab-more"><a href="/fees/">수수료 안내 전체 보기 →</a><span class="lk-sep"> </span><a href="/calculators/bookkeeping-fee/">매출액으로 기장료 계산해 보기 →</a></p></div>
<p class="ln">아래는 월 기장료(부가세 별도)이며, <span class="kp">신고 대리·양도·상속·증여</span> 수수료도 <span class="kp">수수료 안내에</span> 모두 공개해 두었습니다.</p>
<div class="area-fee"><div><span>개인사업자 (간이과세자)</span><b>70,000원~</b></div><div><span>개인사업자 (일반과세자)</span><b>80,000원~</b></div><div><span>법인사업자</span><b>120,000원~</b></div></div>
<p class="note" style="margin-top:10px">* 4대보험 근로자가 없는 1인 사업자에 한해 할인가가 적용된 금액입니다. 기장 거래처는 양도·상속·증여 등 기장 외 업무 수수료도 할인됩니다.</p>
<p class="ab-more m-only" style="margin-top:14px"><a href="/fees/">수수료 안내 전체 보기 →</a><span class="lk-sep"> </span><a href="/calculators/bookkeeping-fee/">매출액으로 기장료 계산해 보기 →</a></p>
</section>
</div>
<section class="block alt"><div class="wrap"><h2 class="sec">상담 전에 미리 확인해 보세요</h2>
<div class="h2-learn">
<div class="h2-lc"><p class="h2-k">세무 Q&amp;A<a class="h2-more" href="/qa/">Q&amp;A 전체 보기 →</a></p><b>자주 묻는 세금 질문을 조문 근거와 함께 정리했습니다</b><ul>{qa3}</ul></div>
<div class="h2-lc"><p class="h2-k">세금 계산기<a class="h2-more" href="/calculators/">계산기 전체 보기 →</a></p><b>조문 기준으로 만든 간편 계산기입니다</b><div class="h2-chips">{calcs}</div></div>
</div></div></section>
<div class="wrap"><section class="block h2-cta cta-photo">
<h2>세금 고민, 먼저 편하게 남겨 주세요</h2>
<p>신청 확인과 첫 연락은 무료입니다.<br>비용이 발생하는 업무는 먼저 안내해 드립니다.</p>
<div class="hf-act act4"><a class="p" href="/contact/"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" d="M6 3h9l4 4v14H6zM9.5 11h6M9.5 15h6"/></svg><b>상담 신청</b></a><a class="k" href="{KAKAO}" target="_blank" rel="noopener">{kk_ic}<b>카카오톡<i class="pc-only"> 상담</i></b></a><a class="l" href="/location/"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 2a7.5 7.5 0 0 0-7.5 7.5C4.500 15 12 22 12 22s7.500-7 7.500-12.500A7.500 7.500 0 0 0 12 2zm0 10.300a2.800 2.800 0 1 1 0-5.600 2.800 2.800 0 0 1 0 5.600z"/></svg><b>오시는 길</b></a><a class="t" href="tel:{TEL}"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M6.6 10.800c1.400 2.800 3.700 5 6.500 6.500l2.200-2.200c.3-.3.7-.4 1-.2 1.100.4 2.300.6 3.600.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.600 21 3 13.400 3 4c0-.6.4-1 1-1h3.500c.6 0 1 .4 1 1 0 1.200.2 2.400.6 3.600.1.4 0 .7-.2 1z"/></svg><b>{TEL}</b></a></div>
<p class="h2-sub">이메일 <a href="mailto:{EMAIL}">{EMAIL}</a><br>청량리역 4번 출구 도보 1~2분</p>
<p class="note">외근·상담 중에는 통화 연결이 어려울 수 있습니다. 카카오톡 채널이나 이메일로 남겨 주시면 확인 후 연락드리겠습니다.</p>
</section></div>'''
    write(out, page(f"{NAME} {PERSON} | 청량리·동대문 양도·상속·기장",
                    "청량리역 4번 출구 세무회계택. 양도소득세·상속세·증여세 신고, 경정청구, 개인사업자·법인사업자 기장을 대표 세무사가 직접 진행합니다.",
                    "/", body, "home", [person_ld()]))



# 오시는 길 — 출발점 아이콘을 누르면 그 경로 사진만 표시 (2026-10-14). 주소 #go-line1 / #go-gyeongui / #go-car 로 바로 열림 (2026-10-23 1호선·버스 합침, #go-bus 는 #go-line1 로)
ROUTE_SETS = {
    "line1": ("1호선·버스·도보", '<span style="white-space:nowrap">청량리역 4번 출구</span> <span style="white-space:nowrap">(버스환승센터 앞)</span>', ["c-01","c-02","c-04","c-05b","c-06","c-07","c-08","c-09"]),
    "gyeongui": ("기차·경의중앙선", '<span style="white-space:nowrap">1번 출구로 나와</span> <span style="white-space:nowrap">청량리역 4번 출구</span>', ["gy-01","gy-02","gy-03","g-04","g-05","g-07","c-05b","g-08","g-09","g-10","g-11"]),
    "car": ("자차", '<span style="white-space:nowrap">지하4층만 주차 가능</span> <span style="white-space:nowrap">(2시간 무료)</span>', ["car-note","car-02b","car-03b","car-01","car-04","car-05","car-06b","car-07b"]),
}
ROUTE_ICONS = {
    "line1": '<rect x="14" y="6" width="36" height="42" rx="9"/><path d="M14 30h36M22 56l6-8M42 56l-6-8"/><circle cx="23" cy="39" r="2.5" fill="currentColor"/><circle cx="41" cy="39" r="2.5" fill="currentColor"/>',
    "gyeongui": '<path d="M10 44V20c0-6 5-10 11-10h22c6 0 11 4 11 10v24z"/><path d="M10 30h44"/><circle cx="20" cy="38" r="2.5" fill="currentColor"/><circle cx="44" cy="38" r="2.5" fill="currentColor"/><path d="M6 54h52M18 44l-4 10M46 44l4 10"/>',
    "bus": '<rect x="12" y="8" width="40" height="42" rx="7"/><path d="M12 32h40M20 16h24"/><circle cx="21" cy="41" r="2.5" fill="currentColor"/><circle cx="43" cy="41" r="2.5" fill="currentColor"/><path d="M18 50v6M46 50v6"/>',
    "car": '<path d="M8 40v-8l6-14h36l6 14v8z"/><path d="M8 32h48"/><circle cx="19" cy="44" r="5"/><circle cx="45" cy="44" r="5"/>',
}
import urllib.parse as _up
NPLACE = "https://map.naver.com/p/entry/place/2003070557"  # 네이버 플레이스 '세무회계택 김태형 세무사'(2026-10-15, 대표님이 준 naver.me/FoXv10nW 의 실제 주소)
ROUTE_NMAP = NPLACE
ROUTE_NOTE = ('<div class="rt-note"><b class="rt-note-h">차로 오시는 분 안내</b>'
              '<p><span>1</span><em>내비에 <b>‘동대문구 왕산로 200’</b> 검색 후</em></p>'
              '<p><span>2</span><em>주차는 <b class="red">꼭 지하 4층</b>에 해 주세요</em></p>'
              '<p><span>3</span><em>최대 <b>2시간 무료</b> 주차 가능하며, <b>차량번호</b>를 꼭 말씀해 주세요</em></p></div>')
ROUTE_JOIN = {"c-05b"}  # 앞 장(입구 두 개)과 한 화면에 나란히
ROUTE_SIDE = set()  # 이쪽 아님 사진: 연속이면 한 장(슬라이드)에 나란히
ROUTE_INTRO = {
    "car": "내비에 <b>‘동대문구 왕산로 200’</b> 검색 후 → <b>지하 4층</b> 주차 (2시간 무료, 차량번호를 알려 주세요)<br><b style=\"color:#C00000\">꼭 지하 4층에 주차해 주세요.</b>",
    "gyeongui": "1번 출구 → 청량리역 4번 출구 앞 → 이후 1호선과 같은 길",
    "line1": "1호선 4번 출구, 또는 버스환승센터 하차 → 4번 출구 앞에서 도보 1~2분",
}
ROUTE_CAP = {
    "gy-01": "‘나가는 곳’ 따라 이동",
    "gy-02": "1번 출구로 나가기",
    "gy-03": "왼쪽 엘리베이터 또는 계단으로 내려가기",
    "c-01": "청량리역 4번 출구 (버스는 바로 앞 환승센터 하차)",
    "c-02": "출구에서 나와서<br>오른쪽 오르막길로",
    "c-03": "오른쪽 보도로 올라가기",
    "c-04": "두 번째 입구(섹션오피스)로",
    "c-05b": "오피스텔 입구는 지나쳐 주세요",
    "c-06": "섹션오피스로 들어가기",
    "c-07": "게이트를 지나 엘리베이터로 이동",
    "c-08": "13층, 유리벽 지나 왼쪽",
    "c-09": "1313호 도착",
    "car-01": "지하 4층 주차 후 ‘업무시설’ 표지 따라가기",
    "car-note": "차로 오시는 분 안내",
    "car-02b": "상가·병의원 엘리베이터는 지나쳐 주세요",
    "car-03b": "오피스텔 엘리베이터도 지나쳐 주세요",
    "car-02": "상가·오피스텔 엘리베이터 X",
    "car-03": "상가·오피스텔 엘리베이터 X",
    "car-04": "업무시설 문으로 들어가기",
    "car-05": "엘리베이터 타고 13층",
    "car-06b": "13층, 유리벽 지나 왼쪽",
    "car-07b": "1313호 도착",
}
for _g, _c in {"g-04":"c-01","g-05":"c-02","g-06":"c-03","g-07":"c-04","g-08":"c-06","g-09":"c-07","g-10":"c-08","g-11":"c-09"}.items():
    ROUTE_CAP[_g] = ROUTE_CAP[_c]
def route_html():
    def pp(t): return t + ("으로" if t in ("1호선", "경의중앙선", "기차·경의중앙선") else "로")
    btns = "".join(f'<button type="button" class="rt-btn" data-k="{k}" aria-controls="rt-{k}"><svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round" aria-hidden="true">{ROUTE_ICONS[k]}</svg><b>{t}</b><small>{d}</small><i class="rt-go">눌러서 보기 ›</i></button>' for k, (t, d, _) in ROUTE_SETS.items())
    sets = ""
    for k, (t, d, imgs) in ROUTE_SETS.items():
        slides, grp = [], []
        for f in imgs:
            if f in ROUTE_SIDE:
                grp.append(f); continue
            if grp: slides.append(grp); grp = []
            if f in ROUTE_JOIN and slides:
                slides[-1].append(f); continue
            slides.append([f])
        if grp: slides.append(grp)
        n = len(slides)
        sl = ""
        for i, g in enumerate(slides, 1):
            side = g[0] in ROUTE_SIDE or "car-note" in g
            pair = len(g) > 1 and not side
            imgh = "".join((ROUTE_NOTE if f == "car-note" else f'<img src="/assets/route/{f}.webp" alt="{pp(t)} 오시는 길 {i}단계" loading="lazy" width="900">') for f in g)
            cap = ROUTE_CAP.get(g[0], "") + (", 오피스텔 입구는 지나쳐 주세요" if pair else "")
            sl += f'<figure class="rt-slide{" side" if side else ""}{" pair" if pair else ""}" data-i="{i}"><figcaption>{cap}</figcaption><div class="rt-imgs">{imgh}</div></figure>'
        dots = "".join(f'<i data-i="{i}"></i>' for i in range(1, n + 1))
        sets += (f'<div class="rt-set" id="rt-{k}" hidden><h3>{pp(t)} 오시는 길</h3><p class="rt-lead">{ROUTE_INTRO.get(k, "")}</p>'
                 f'<div class="rt-nav"><button type="button" class="rt-prev">‹ 이전</button><span class="rt-cnt">1 / {n}</span><button type="button" class="rt-next">다음 ›</button></div>'
                 f'<div class="rt-dots">{dots}</div>'
                 f'<div class="rt-view">{sl}</div><div class="rt-help"><a class="rt-map" href="{ROUTE_NMAP}" target="_blank" rel="noopener">네이버 지도에서 보기</a><a class="rt-tel" href="tel:{TEL}">길이 어려우시면 {TEL}로 전화 주세요</a></div><button type="button" class="rt-top">다른 방법 보기 ↑</button></div>')
    css = ('<style>.rt-intro{margin:18px 0 12px;padding:12px 16px;border-left:4px solid var(--green);background:var(--tint,#EBF1ED);border-radius:6px;color:var(--green)}.rt-intro b{display:block;font-size:18px}.rt-intro span{display:block;font-size:14.5px;margin-top:2px;opacity:.85}.rt-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}'
           '.rt-btn{border:2px solid var(--line);background:var(--surface);color:var(--green);border-radius:14px;padding:16px 6px 12px;display:flex;flex-direction:column;align-items:center;gap:6px;cursor:pointer;font:inherit}.rt-btn svg{width:52px;height:52px}.rt-btn b{font-size:17px}.rt-btn small{font-size:15px;opacity:.8;line-height:1.35;text-align:center}.rt-btn{box-shadow:0 2px 6px rgba(0,0,0,.08);transition:transform .12s,box-shadow .12s}.rt-btn:hover{transform:translateY(-2px);box-shadow:0 6px 14px rgba(0,0,0,.12)}.rt-go{font-style:normal;font-size:13px;font-weight:600;margin-top:4px;padding:4px 10px;border-radius:14px;background:var(--green);color:#fff}.rt-btn.on .rt-go{background:var(--surface);color:var(--green);border:1px solid var(--green)}.rt-btn.on{border-color:var(--green);background:var(--tint,#EBF1ED)}'
           '.rt-set{margin-top:18px;scroll-margin-top:84px;max-width:560px}#route{scroll-margin-top:84px}.rt-set h3{color:var(--green);margin:0 0 6px}.rt-lead{margin:0 0 12px;line-height:1.6}'
           '.rt-view{touch-action:pan-y}.rt-slide{margin:0;display:none}.rt-slide.on{display:block}.rt-imgs{display:flex;gap:8px}.rt-imgs img{display:block;flex:1;min-width:0;width:100%;height:auto;border-radius:12px;border:1px solid var(--line)}.rt-slide.side .rt-imgs{flex-direction:column}.rt-slide.pair .rt-imgs{position:relative;display:block}.rt-slide.pair .rt-imgs img+img{position:absolute;right:10px;bottom:10px;width:38%;border:3px solid #fff;box-shadow:0 2px 10px rgba(0,0,0,.35)}'
           '.rt-slide figcaption{margin:0 0 10px;padding:10px 14px;border-left:4px solid var(--green);background:var(--tint,#EBF1ED);border-radius:6px;font-size:17px;line-height:1.5;font-weight:600;color:var(--green)}'
           '.rt-nav{display:flex;align-items:center;justify-content:space-between;margin:12px 0 8px}.rt-nav button{border:1.5px solid var(--green);background:var(--surface);color:var(--green);border-radius:22px;padding:9px 18px;font:inherit;font-weight:600;cursor:pointer;min-width:96px}.rt-nav button:disabled{opacity:.35;cursor:default}.rt-cnt{font-weight:600;color:var(--green)}'
           '.rt-dots{display:flex;justify-content:center;gap:7px;margin:4px 0 14px}.rt-dots i{width:8px;height:8px;border-radius:50%;background:var(--line);cursor:pointer}.rt-dots i.on{background:var(--green)}'
           '.rt-view{margin-bottom:14px}@media(min-width:860px){.rt-set{max-width:980px}.rt-view{display:flex;gap:16px;align-items:flex-start}.rt-slide.on{flex:0 0 calc(50% - 8px);min-width:0}}.rt-note{aspect-ratio:4/3;display:flex;flex-direction:column;justify-content:center;gap:12px;padding:18px 22px;border:2px solid var(--green);border-radius:12px;background:var(--surface);color:var(--green)}.rt-note-h{font-size:clamp(18px,2.2vw,22px)}.rt-note em{font-style:normal}.rt-note p{margin:0;font-size:clamp(16px,1.9vw,19px);line-height:1.45;display:flex;gap:10px;align-items:flex-start}.rt-note p span{flex:none;width:26px;height:26px;border-radius:50%;background:var(--green);color:#fff;font-weight:600;font-size:14px;display:flex;align-items:center;justify-content:center;margin-top:1px}.rt-note .red{color:#C00000}.rt-help{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}.rt-help a{flex:1 1 200px;text-align:center;padding:11px 10px;border-radius:10px;font-weight:600;text-decoration:none}.rt-map{border:1.5px solid var(--green);color:var(--green)}.rt-tel{background:var(--green);color:#fff}.rt-top{border:1px solid var(--line);background:var(--surface);color:inherit;border-radius:20px;padding:7px 16px;font:inherit;font-size:14px;cursor:pointer}@media(max-width:640px){.rt-grid{grid-template-columns:1fr;gap:8px}.rt-btn{display:grid;grid-template-columns:42px 1fr auto;column-gap:12px;row-gap:2px;align-items:center;text-align:left;padding:12px 14px}.rt-btn svg{grid-column:1;grid-row:1/3;width:40px;height:40px}.rt-btn b{grid-column:2;grid-row:1;font-size:16px}.rt-btn small{grid-column:2;grid-row:2;font-size:14px;text-align:left}.rt-go{grid-column:3;grid-row:1/3;margin:0}}</style>')
    js = ('<script>(function(){var B=document.querySelectorAll(".rt-btn"),S=document.querySelectorAll(".rt-set");'
          'function stp(){return window.matchMedia("(min-width:860px)").matches?2:1}'
          'function go(set,i){var sl=set.querySelectorAll(".rt-slide"),n=sl.length,k=stp(),pg=Math.ceil(n/k);i=Math.max(1,Math.min(pg,i));set._i=i;var a=(i-1)*k;'
          'sl.forEach(function(s,j){s.classList.toggle("on",j>=a&&j<a+k)});'
          'var D=set.querySelector(".rt-dots");if(D.children.length!==pg){D.innerHTML="";for(var q=1;q<=pg;q++){var d=document.createElement("i");d.dataset.i=q;d.onclick=function(){go(set,+this.dataset.i)};D.appendChild(d)}}'
          'D.querySelectorAll("i").forEach(function(d,j){d.classList.toggle("on",j===i-1)});'
          'set.querySelector(".rt-cnt").textContent=(k>1&&a+2<=n?(a+1)+"–"+(a+2):(a+1))+" / "+n;set.querySelector(".rt-prev").disabled=i===1;set.querySelector(".rt-next").disabled=i===pg;'
          'for(var z=a+k;z<a+2*k&&z<n;z++)sl[z].querySelectorAll("img").forEach(function(m){m.loading="eager"});}'
          'window.addEventListener("resize",function(){S.forEach(function(set){if(set._k!==stp()){set._k=stp();go(set,1)}})});'
          'S.forEach(function(set){set._k=stp();go(set,1);set.querySelector(".rt-prev").onclick=function(){go(set,set._i-1)};set.querySelector(".rt-next").onclick=function(){go(set,set._i+1)};'
                    'var v=set.querySelector(".rt-view"),x0=null;v.addEventListener("touchstart",function(e){x0=e.touches[0].clientX},{passive:true});'
          'v.addEventListener("touchend",function(e){if(x0===null)return;var dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40)go(set,set._i+(dx<0?1:-1));x0=null});'
          'set.querySelector(".rt-top").onclick=function(){document.getElementById("route").scrollIntoView({behavior:"smooth"})};});'
          'function show(k,sc){B.forEach(function(b){b.classList.toggle("on",b.dataset.k===k);b.setAttribute("aria-expanded",b.dataset.k===k)});'
          'S.forEach(function(s){s.hidden=s.id!=="rt-"+k});var t=document.getElementById("rt-"+k);if(t){go(t,1);if(sc)t.scrollIntoView({behavior:"smooth",block:"start"});}}'
          'B.forEach(function(b){b.addEventListener("click",function(){if(b.classList.contains("on")){b.classList.remove("on");b.setAttribute("aria-expanded",false);S.forEach(function(s){s.hidden=true});history.replaceState(null,"",location.pathname+"#route");return;}show(b.dataset.k,true);history.replaceState(null,"","#go-"+b.dataset.k)})});'
          'var m=location.hash.replace("#go-bus","#go-line1").match(/^#go-(\\w+)$/);if(m&&document.getElementById("rt-"+m[1])){show(m[1],false);setTimeout(function(){document.getElementById("rt-"+m[1]).scrollIntoView({block:"start"})},60)}})();</script>')
    return f'<div id="route">{css}<p class="rt-intro"><b>아래에서 오시는 방법을 눌러 주세요.</b><span>누르면 그 길만 사진으로 순서대로 보여 드립니다.</span></p><div class="rt-grid">{btns}</div>{sets}</div>{js}'

AB2 = os.environ.get("AB2_PREVIEW")  # 소개 페이지 정리 시안 — 설정 시 _preview/ 에만 출력
def build_about():
    q = "왕산로 200 롯데캐슬SKY-L65"
    import urllib.parse as up
    nmap = NPLACE
    kmap = "https://map.kakao.com/?q=" + up.quote(q)
    CH_HTML = f'''<section class="block ch-sec"><div class="wrap"><h2 class="sec">블로그와 유튜브</h2>
<div class="ch-grid">
<a class="ch lite" href="{BLOG}" target="_blank" rel="noopener"><span class="k nb"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect width="24" height="24" rx="6" fill="#03C75A"/><path fill="#fff" d="M13.6 12.4 10.2 7.5H7.4v9h3v-4.9l3.4 4.9h2.8v-9h-3z"/></svg>네이버 블로그</span><span class="d">세금 소식과 업무 사례</span><span class="ar" aria-hidden="true">→</span></a>
<a class="ch lite" href="{YOUTUBE}" target="_blank" rel="noopener"><span class="k yt"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="4.5" width="22" height="15" rx="4.5" fill="#FF0000"/><path fill="#fff" d="M10 8.8v6.4l5.5-3.2z"/></svg>유튜브 채널</span><span class="d">영상으로 보는 세금 이야기</span><span class="ar" aria-hidden="true">→</span></a>
</div></div></section>'''
    svc = "".join(f'<a class="card svc" href="/services/{k}/"><i>{i:02d}</i><b>{t}</b><span>{d}</span></a>' for i, (k, t, d) in enumerate(SERVICES, 1))
    body = f'''<div class="wrap about-page{" v2" if AB2 else ""}" style="padding-top:36px">
<p class="crumb"><a href="/">홈</a> › 사무소 소개</p>
<section class="ab-hero">
<div class="ab-photo"><picture><source media="(max-width:760px)" srcset="/assets/profile-cut.webp"><img src="/assets/profile-about.webp" alt="{PERSON}" width="640" height="960"></picture></div>  <!-- 폰은 2번 사진(기존), PC는 1번 사진 — 2026-10-14 -->
<div class="ab-text">
<div class="ab-head"><div>
<p class="ab-eyebrow">{NAME}</p>
<h1>김태형 <span>세무사</span></h1>
</div><div class="ab-btns"><a class="btn lc sm" href="/contact/#f-lc">상담 신청</a><a class="btn kk sm" href="{KAKAO}" target="_blank" rel="noopener"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡 상담</a></div></div>
<p class="ab-motto">법령과 자료를 근거로 정확하게 검토합니다</p>
<div class="ab-greet">
<p>세무회계택은 동대문구 청량리에서 개인사업자·법인사업자 기장, 종합소득세, 양도소득세, <span style="white-space:nowrap">상속·증여세</span>, 경정청구 등의 세무업무를 수행합니다.</p>
<p>세금은 같은 사안이라도 사실관계에 따라 결론이 달라집니다. 관련 법령과 자료를 근거로 먼저 검토하고, 그 결과를 명확하게 설명드리겠습니다.</p>
</div>
<dl class="ab-cv">
<dt>학력</dt><dd>고려대학교 공과대학 졸업</dd>
<dt>경력</dt><dd>現 서울시 마을세무사 (중랑구)<br>前 윤택스<br>前 포스코건설</dd>
{(f'<dt>활동</dt><dd><a href="{BLOG}" target="_blank" rel="noopener">네이버 블로그</a><span class="sp"> </span><a href="{YOUTUBE}" target="_blank" rel="noopener">유튜브 채널</a></dd>') if AB2 else ""}
</dl>
</div>
</section>
</div>
{"" if AB2 else CH_HTML}
<div class="wrap"><section class="block ab-svc"><h2 class="sec">업무 분야</h2><div class="band"><div><span>사업자 기장부터 양도·상속·증여, 경정청구까지 맡고 있습니다.</span></div><div class="ab-svc-btns"><a class="btn ghost" href="/fees/">수수료 안내</a><a class="btn primary" href="/services/">업무 분야 보기</a></div></div></section></div>
<div class="wrap"><section class="block"><h2 class="sec">이렇게 일합니다</h2><div class="grid why-grid">{why_cards()}</div></section></div>
<div class="wrap">
<section class="block" id="location"><h2 class="sec">오시는 길</h2>
<div class="addr-card"><span class="pin" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z" fill="currentColor"/></svg></span><div class="ac-t"><b>{NAME} {PERSON}</b><div class="ac-line"><button type="button" class="ac-copy" data-copy="{ADDR1} {ADDR2}">주소 복사</button><span>{ADDR1H} {ADDR2}</span></div></div></div>
<script>document.querySelectorAll('.ac-copy').forEach(function(b){{b.addEventListener('click',function(){{var t=b.getAttribute('data-copy');function ok(){{b.textContent='복사됨';setTimeout(function(){{b.textContent='주소 복사';}},1500);}}if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(t).then(ok,function(){{fb();}});}}else{{fb();}}function fb(){{var x=document.createElement('textarea');x.value=t;document.body.appendChild(x);x.select();try{{document.execCommand('copy');ok();}}catch(e){{}}document.body.removeChild(x);}}}});}});</script>
{route_html()}
<img class="loc-map" style="margin:18px 0 14px" src="/assets/map-location.svg" width="1600" height="905" alt="세무회계택 약도 — 청량리역 1호선과 청량리역·롯데백화점 사이, 청량리롯데캐슬 L65" loading="lazy">
<table class="info">
<tr><th>지도</th><td><span style="white-space:nowrap"><a href="{nmap}" target="_blank" rel="noopener">네이버 지도</a>, <a href="{kmap}" target="_blank" rel="noopener">카카오맵</a>에서 보기</span></td></tr>
<tr><th>전화</th><td><span class="nw"><a href="tel:{TEL}">{TEL}</a></span> <span class="nw">(팩스 {FAX})</span></td></tr>
<tr><th>지역</th><td><a href="/area/dongdaemun/">동대문구 세무사 안내 보기 →</a></td></tr>
</table>


<script>(function(){{var h=location.hash;if(/^#(go-\\w+|route)$/.test(h))location.replace("/location/"+(h==="#route"?"":h));}})();</script>
</section></div>'''
    write(("_preview/" if AB2 else "") + "about/index.html", page(f"사무소 소개 | {NAME} {PERSON}", "동대문구 청량리 세무회계택 김태형 세무사입니다. 기장, 양도·상속·증여세, 경정청구를 상담부터 신고서 최종 검토까지 대표 세무사가 직접 진행합니다. 현재 서울시 마을세무사(중랑구)로 활동하며, 고려대학교 공과대학을 졸업하고 윤택스와 포스코건설에서 일했습니다.", "/about/", body, "about", [person_ld()]))

def build_location():
    q = "동대문구 왕산로 200 롯데캐슬SKY-L65"
    import urllib.parse as up
    nmap = NPLACE
    kmap = "https://map.kakao.com/?q=" + up.quote(q)
    body = f'''<div class="wrap loc-page" style="padding-top:36px">
<p class="crumb"><a href="/">홈</a> › <a href="/about/">사무소 소개</a> › 오시는 길</p>
<h1 style="color:var(--green)">오시는 길</h1>
<section class="block" id="location">
<div class="addr-card"><span class="pin" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z" fill="currentColor"/></svg></span><div class="ac-t"><b>{NAME} {PERSON}</b><div class="ac-line"><button type="button" class="ac-copy" data-copy="{ADDR1} {ADDR2}">주소 복사</button><span>{ADDR1H} {ADDR2}</span></div></div></div>
<script>document.querySelectorAll('.ac-copy').forEach(function(b){{b.addEventListener('click',function(){{var t=b.getAttribute('data-copy');function ok(){{b.textContent='복사됨';setTimeout(function(){{b.textContent='주소 복사';}},1500);}}if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(t).then(ok,function(){{fb();}});}}else{{fb();}}function fb(){{var x=document.createElement('textarea');x.value=t;document.body.appendChild(x);x.select();try{{document.execCommand('copy');ok();}}catch(e){{}}document.body.removeChild(x);}}}});}});</script>
{route_html()}
<img class="loc-map" style="margin:18px 0 14px" src="/assets/map-location.svg" width="1600" height="905" alt="세무회계택 약도 — 청량리역 1호선과 청량리역·롯데백화점 사이, 청량리롯데캐슬 L65" loading="lazy">
<table class="info">
<tr><th>지도</th><td><span style="white-space:nowrap"><a href="{nmap}" target="_blank" rel="noopener">네이버 지도</a>, <a href="{kmap}" target="_blank" rel="noopener">카카오맵</a>에서 보기</span></td></tr>
<tr><th>전화</th><td><span class="nw"><a href="tel:{TEL}">{TEL}</a></span> <span class="nw">(팩스 {FAX})</span></td></tr>
<tr><th>지역</th><td><a href="/area/dongdaemun/">동대문구 세무사 안내 보기 →</a></td></tr>
</table>


</section></div>'''
    write("location/index.html", page(f"찾아오는 길 | {NAME} {PERSON}", "청량리역 4번 출구 도보 1~2분, 롯데캐슬SKY-L65 섹션오피스 13층 1313호. 1호선·버스·기차·경의중앙선·자차(지하 4층 주차, 2시간 무료)별로 사진으로 안내합니다.", "/location/", body, "about", [{"@type": "WebPage", "@id": SITE + "/location/", "name": "세무회계택 오시는 길", "description": "청량리역 4번 출구에서 도보 약 1~2분. 1호선·버스(청량리역 버스환승센터)는 4번 출구, 기차·경의중앙선은 1번 출구로 나와 4번 출구 앞으로. 롯데캐슬SKY-L65 섹션오피스 입구로 들어와 13층 1313호. 자차는 내비에 동대문구 왕산로 200 검색 후 지하 4층 주차(업무시설 엘리베이터 이용, 2시간 무료 등록).", "url": SITE + "/location/"}]))

CALCS = [
    ("경정청구", "경정청구 확인 계산기", "2021~2025년분 누락된 감면·공제 확인, <span class=\"nw\">1차 무료 검토</span>", "/calculators/amended-return/"),
    ("증여세", "증여세 계산기", "관계별 공제·10년 합산·혼인출산 공제를 반영한 예상 증여세", "/calculators/gift-tax/"),
    ("양도소득세", "양도소득세 계산기", "주택·상가·토지를 나눠 <span class=\"nw\">보유·거주 기간별로</span> 계산한 예상 양도세", "/calculators/capital-gains/"),
    ("양도소득세", "1주택 양도세 연도별 비교 계산기", "12억원 넘는 1주택, <span class=\"nw\">2027·2028·2029년에</span> 팔 때 세금 비교", "/calculators/one-house-capital-gains/"),
    ("양도소득세", "비사업용 토지 양도세 계산기", "2027년까지 팔 때와 <span class=\"nw\">2028년부터 팔 때</span> 양도세 비교", "/calculators/non-business-land/"),
    ("상속세", "상속세 간단 계산기", "배우자·자녀 수와 재산만 넣어 보는 <span class=\"nw\">예상 상속세 범위</span>", "/calculators/inheritance-tax/"),
    ("취득세", "1주택 취득세 계산기", "1주택 취득세·지방교육세·농어촌특별세, 생애최초 감면 반영", "/calculators/acquisition-tax/"),
    ("신고기한", "신고기한 계산기", "양도·증여·상속·취득세 등 신고기한, <span class=\"nw\">주말·공휴일까지</span> 반영", "/calculators/filing-deadline/"),
    # ("가산세", "가산세 계산기", "신고·납부가 늦었을 때 붙는 가산세"),  # 2026-10-20 숨김(준비 중 카드)
    ("원천세·인건비", "급여 실수령액·4대보험 계산기", "4대보험·소득세를 뺀 실수령액, <span class=\"nw\">세후 금액으로</span> 세전 급여 역산", "/calculators/four-insurance/"),
    ("원천세·인건비", "프리랜서 3.3%·2.2% 계산기", "원천징수 후 실제 지급액, <span class=\"nw\">세후 금액으로</span> 계약 금액 역산", "/calculators/freelancer-withholding/"),
    ("기장료", "기장료 계산기", "매출액별 수수료 기준표에 따른 월 기장료, <span class=\"nw\">1인 사업자 할인</span> 반영", "/calculators/bookkeeping-fee/"),
]

def calc_cards(hide_soon=False):
    out = []
    for c in CALCS:
        t, n, d = c[0], c[1], c[2]
        if hide_soon and len(c) <= 3:
            continue  # 홈에서는 준비 중 카드 숨김(2026-10-11)
        if len(c) > 3:
            out.append(f'<a class="card" href="{c[3]}"><span class="tag">{t}</span><b>{n}</b><span>{d}</span></a>')
        else:
            out.append(f'<div class="card soon"><span class="tag">{t}</span><b>{n}</b><span>{d}</span><em>준비 중</em></div>')
    return "".join(out)

# 계산기 목록 묶음(2026-12-29): 상황별로 나눔. 새 계산기는 여기에도 한 줄 넣을 것(빠지면 빌드가 멈춤)
CALC_GROUPS = [  # (id, 묶음 이름, 어떤 때, 계산기) — 세금 이름 + 상황 형식으로 통일(2026-12-29)
    ("re", "양도소득세와 취득세", "부동산을 사고팔 때", [("/calculators/capital-gains/", "부동산을 팔 때 내는 세금 계산"), ("/calculators/one-house-capital-gains/", "12억원 넘는 집의 양도 연도별 세금 비교"), ("/calculators/non-business-land/", "2028년 전후 양도 시기별 세금 비교"), ("/calculators/acquisition-tax/", "집을 살 때 내는 세금 계산")]),
    ("gift", "상속세와 증여세", "재산을 물려주고 받을 때", [("/calculators/gift-tax/", "재산을 증여받을 때 내는 세금 계산"), ("/calculators/inheritance-tax/", "재산을 상속받을 때 내는 세금 계산")]),
    ("biz", "사업자 세금과 4대보험", "급여를 주고받을 때", [("/calculators/four-insurance/", "세금과 보험료를 뺀 월급 계산"), ("/calculators/freelancer-withholding/", "원천징수 후 실제 수령액 계산")]),
    ("etc", "세금 환급과 신고기한", "미리 확인할 때", [("/calculators/amended-return/", "더 낸 세금의 환급 가능성 확인"), ("/calculators/filing-deadline/", "세금별 신고 마감일 확인")]),
    ("fee", "기타", "세무기장을 맡기실 때", [("/calculators/bookkeeping-fee/", "매출액에 따른 월 기장료 확인")]),
]
CALC_SHORT = {  # 첫 화면 '세금 계산기' 칸에 쓰는 짧은 이름
    "/calculators/capital-gains/": "양도소득세", "/calculators/one-house-capital-gains/": "1주택 연도별 비교", "/calculators/non-business-land/": "비사업용 토지", "/calculators/acquisition-tax/": "취득세",
    "/calculators/gift-tax/": "증여세", "/calculators/inheritance-tax/": "상속세", "/calculators/four-insurance/": "4대보험·실수령액", "/calculators/freelancer-withholding/": "프리랜서 3.3%",
    "/calculators/amended-return/": "경정청구", "/calculators/filing-deadline/": "신고기한", "/calculators/bookkeeping-fee/": "기장료",
}
def build_calc_index():
    names = {c[3]: c[1] for c in CALCS if len(c) > 3}
    used = [u for _, _, _, L in CALC_GROUPS for u, _ in L]
    assert sorted(used) == sorted(names), "CALC_GROUPS에 빠진 계산기가 있습니다"
    sec = "".join(f'<section id="{k}"><h2>{g} <small>{w}</small></h2><ul>' + "".join(f'<li><a href="{u}"><b>{names[u]}</b><span>{d}</span></a></li>' for u, d in L) + "</ul></section>" for k, g, w, L in CALC_GROUPS)
    body = f'''<div class="wrap calc-idx" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 6px">세금 계산기</h1>
<p class="lead" style="margin:0 0 24px">조문을 기준으로 만든 간편 세금 계산기 모음입니다. 결과는 참고용이며 실제 세액은 개별 사정에 따라 달라질 수 있습니다.</p>
{sec}</div>'''
    write("calculators/index.html", page(f"세금 계산기 | {NAME}", "양도소득세, 취득세, 상속세, 증여세, 급여 실수령액, 프리랜서 3.3%, 기장료, 경정청구, 신고기한 계산기를 상황별로 모았습니다. 조문을 기준으로 만든 참고용 계산기로, 실제 세액은 개별 사정에 따라 달라질 수 있습니다.", "/calculators/", body, "calc"))

def build_gift_calc():
    tpl = open(os.path.join(ROOT, "_src", "gift-tax-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "증여세 계산기", "url": SITE + "/calculators/gift-tax/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/gift-tax/index.html",
          page(f"증여세 계산기 2027 | {NAME}",
               "부모·배우자·자녀에게 받은 금액을 넣으면 증여재산공제, 10년 합산, 혼인·출산 공제, 세대생략 할증, 신고세액공제를 반영한 예상 증여세를 계산합니다.",
               "/calculators/gift-tax/", tpl, "calc", ld))

def build_fee_calc():
    tpl = open(os.path.join(ROOT, "_src", "bookkeeping-fee-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "기장료 계산기", "url": SITE + "/calculators/bookkeeping-fee/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/bookkeeping-fee/index.html",
          page(f"기장료 계산기 | {NAME}",
               "개인사업자·법인사업자의 1년 매출액을 넣으면 세무회계택 수수료 기준표에 따른 월 기장료가 산출됩니다. 1인 사업자 기준 금액 반영.",
               "/calculators/bookkeeping-fee/", tpl, "calc", ld))

def build_acq_calc():
    tpl = open(os.path.join(ROOT, "_src", "acq-tax-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "1주택 취득세 계산기", "url": SITE + "/calculators/acquisition-tax/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/acquisition-tax/index.html",
          page(f"1주택 취득세 계산기 2027 | {NAME}",
               "주택 1채를 사서 1주택이 되는 경우 매매가격과 전용면적을 넣으면 취득세·지방교육세·농어촌특별세를 계산합니다. 생애최초 감면 적용 여부별 계산.",
               "/calculators/acquisition-tax/", tpl, "calc", ld))

def build_cg_calc():  # 양도소득세 계산기(2026.10.14) — 주택/상가·토지, 참고용 동의 체크 후 사용
    tpl = open(os.path.join(ROOT, "_src", "capital-gains-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "양도소득세 계산기", "url": SITE + "/calculators/capital-gains/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/capital-gains/index.html",
          page(f"양도소득세 계산기 2026·2027 (주택·상가·토지) | {NAME}",
               "주택(1세대 1주택 비과세·과세·다주택 중과)과 상가·토지(비사업용 토지 포함)를 나눠 보유·거주 기간별 예상 양도소득세와 지방소득세를 계산하는 참고용 계산기입니다.",
               "/calculators/capital-gains/", tpl, "calc", ld))

def build_land_calc():  # 비사업용 토지 양도세 계산기(2026.12.29) — 2027년까지/2028년부터 비교. 세율은 calc-cg.js, 화면은 calc-cmp.js(1주택 비교와 함께 씀)
    tpl = open(os.path.join(ROOT, "_src", "land-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "비사업용 토지 양도세 계산기", "url": SITE + "/calculators/non-business-land/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/non-business-land/index.html",
          page(f"비사업용 토지 양도세 계산기 (2027년·2028년 비교) | {NAME}",
               "비사업용 토지를 2027년까지 팔 때와 2028년부터 팔 때의 양도소득세를 나란히 계산합니다. 2028년부터 세율 20% 추가, 장기보유특별공제 배제를 반영한 참고용 계산기입니다.",
               "/calculators/non-business-land/", tpl, "calc", ld))

def build_deadline_calc():  # 신고기한 계산기(2026.10.20) — 양도·증여·상속·취득세·사업자등록, 주말·공휴일 연기 반영
    tpl = open(os.path.join(ROOT, "_src", "filing-deadline-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "신고기한 계산기", "url": SITE + "/calculators/filing-deadline/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    _faq = tpl.split('<section class="calc-read faq-dl">', 1)[1].split("</section>", 1)[0] if 'class="calc-read faq-dl"' in tpl else ""
    _qs = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", _faq, re.S)
    if _qs:
        ld.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": strip_tags(q), "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in _qs]})
    write("calculators/filing-deadline/index.html",
          page(f"세금 신고기한 계산기 (양도세·증여세·상속세·취득세) | {NAME}",
               "양도소득세 예정신고, 증여세, 상속세, 취득세, 해외주식 양도세, 사업자등록 기한을 기준일만 넣으면 주말·공휴일 연기까지 반영해 계산합니다. 기한이 지났다면 가산세 안내도 함께 보여 줍니다.",
               "/calculators/filing-deadline/", tpl, "calc", ld))

def build_4ins_calc():
    tpl = open(os.path.join(ROOT, "_src", "four-insurance-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "급여 실수령액·4대보험 계산기", "url": SITE + "/calculators/four-insurance/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/four-insurance/index.html",
          page(f"급여 실수령액·4대보험 계산기 2026·2027 | {NAME}",
               "월 급여와 부양가족 수를 넣으면 4대보험과 근로소득 간이세액표에 따른 소득세를 빼고 월 실수령액을 계산합니다. 세후 금액을 넣으면 필요한 세전 급여도 계산합니다.",
               "/calculators/four-insurance/", tpl, "calc", ld))

def build_free_calc():
    tpl = open(os.path.join(ROOT, "_src", "freelancer-withholding-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "프리랜서 3.3%·2.2% 계산기", "url": SITE + "/calculators/freelancer-withholding/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/freelancer-withholding/index.html",
          page(f"프리랜서 3.3%·2.2% 계산기 (2026·2027년 지급분) | {NAME}",
               "지급액을 넣으면 3.3%(2027년 지급분부터 2.2%)를 원천징수한 실제 지급액이, 세후 금액을 넣으면 계약해야 할 지급액이 산출됩니다.",
               "/calculators/freelancer-withholding/", tpl, "calc", ld))

def build_claim_calc():   # 2026.10.22 09편 경정청구 확인 계산기(1차 무료 검토 신청)
    tpl = open(os.path.join(ROOT, "_src", "amended-return-calc.html"), encoding="utf-8").read()
    tpl = tpl.replace("__LEAD__", esc(json.dumps(dict(LEAD, tag="[계산기 무료검토] "), ensure_ascii=False))).replace("__KEEP__", PRIVACY_KEEP)
    # 2026.11.01 '잘 모르겠으면 계산 없이 바로 신청' — 무료 확인 폼(경정청구 미리 선택)을 계산기 맨 위에 펼침식으로
    quick = lead_form("refund-claim", "lq", "check").replace("[무료 확인] ", "[경정청구 계산기 · 바로 신청] ")
    tpl = tpl.replace("__QUICK__", quick)
    ld = [{"@type": "WebApplication", "name": "경정청구 확인 계산기", "url": SITE + "/calculators/amended-return/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/amended-return/index.html",
          page(f"경정청구 확인 계산기 (창업감면·고용공제·부양가족·월세) | {NAME}",
               "2021~2025년분 누락된 창업감면, 중소기업 특별세액감면, 통합고용세액공제와 근로자 부양가족·월세 공제를 연도별로 넣으면 돌려받을 수 있는 세금 범위를 보여 주고, 1차 무료 검토를 접수합니다.",
               "/calculators/amended-return/", tpl, "calc", ld))

def build_one_calc():  # 1주택 양도세 연도별 비교 계산기(2026.12.29) — 2027/2028/2029년부터. 세율·공제율은 calc-cg.js, 화면은 calc-cmp.js(비사업용 토지와 함께 씀)
    tpl = open(os.path.join(ROOT, "_src", "one-house-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "1주택 양도세 연도별 비교 계산기", "url": SITE + "/calculators/one-house-capital-gains/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/one-house-capital-gains/index.html",
          page(f"1주택 양도세 계산기 (2027·2028·2029년 비교) | {NAME}",
               "12억원이 넘는 1세대 1주택을 2027년, 2028년, 2029년 이후에 팔 때의 양도소득세를 나란히 계산합니다. 거주기간 중심으로 바뀌는 장기보유특별공제 개편을 반영한 참고용 계산기입니다.",
               "/calculators/one-house-capital-gains/", tpl, "calc", ld))

def build_inh_calc():  # 상속세 간단 계산기(2026.12.29) — 화면 _src/inheritance-tax-calc.html, 계산 calc-inh.js
    tpl = open(os.path.join(ROOT, "_src", "inheritance-tax-calc.html"), encoding="utf-8").read()
    ld = [{"@type": "WebApplication", "name": "상속세 간단 계산기", "url": SITE + "/calculators/inheritance-tax/",
           "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "inLanguage": "ko",
           "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}, "provider": {"@id": SITE + "/#org"}}]
    write("calculators/inheritance-tax/index.html",
          page(f"상속세 계산기 (배우자·자녀 수로 보는 예상 상속세) | {NAME}",
               "배우자와 자녀 수, 상속재산과 채무만 넣으면 상속세가 나올지와 예상 금액 범위를 보여 줍니다. 일괄공제와 배우자 상속공제를 반영한 참고용 계산기입니다.",
               "/calculators/inheritance-tax/", tpl, "calc", ld))

FORM_URL = ""  # 구글 폼 주소가 정해지면 넣는다

# ---------- 1:1 상담 신청 폼 ----------
# 구글폼 연결값: action = https://docs.google.com/forms/d/e/<ID>/formResponse, 나머지는 entry.숫자
LEAD = {"action": "https://docs.google.com/forms/d/e/1FAIpQLSc_2XhlImW6OV6sCAvE4LV3rXaB6eaTJceSpR2-JH-PTYe1VA/formResponse",
        "service": "entry.1235054183", "name": "entry.1767689992", "phone": "entry.1909499942", "time": "entry.404254547", "memo": "entry.21609242", "agree": "entry.31240237"}
LEAD_ENABLED = bool(LEAD["action"]) or bool(os.environ.get("LEAD_PREVIEW"))
LEAD_SERVICES = [("refund-claim", "경정청구 (낸 세금 환급 검토)"), ("property", "양도·상속·증여세"),
                 ("tax-planning", "절세상담"), ("bookkeeping", "세무기장·신고대리"), ("tax-audit", "세무조사·조세불복"), ("etc", "기타 세무상담")]
SVC_TO_LEAD = {"bookkeeping": "bookkeeping", "tax-filing": "bookkeeping", "capital-gains": "property", "inheritance-tax": "property", "gift-tax": "property",
               "refund-claim": "refund-claim", "tax-audit": "tax-audit", "tax-planning": "tax-planning"}
PRIVACY_KEEP = "상담 종료 후 1년"

CHECK_SERVICES = [("refund-claim", "경정청구 (낸 세금 환급 가능 여부)"), ("property", "양도·상속·증여세 절세 가능 여부"),
                  ("bookkeeping", "사업자 세금 (기장·신고) 절세 점검"), ("etc", "기타 세금")]

def check_card():
    """홈 전용: 무료 확인 폼 대신 문의 페이지의 무료 확인 폼으로 보내는 요약 카드(2026-10-11)"""
    items = "".join(f"<li>{t}</li>" for _, t in CHECK_SERVICES if _ != "etc")
    return f'''<aside class="check-card"><h2>환급·절세 가능 여부 무료 확인</h2>
<p>돌려받을 세금이나 줄일 수 있는 세금이 있는지<br>먼저 확인해 연락드립니다.</p>
<ul>{items}</ul>
<a class="btn primary" href="/contact/#f-lc">무료 확인 신청하기 →</a>
<p class="cc-foot">가능 여부 확인은 최대한 무료로 진행합니다.<br>복잡한 사안은 비용이 발생할 수도 있으며, 미리 안내해 드립니다.</p></aside>'''

def lead_form(pre=None, uid="lf", kind="consult", sub=None, foot=None, head=True):
    if not LEAD_ENABLED:
        return ""
    sub_, foot_ = sub, foot
    chk = kind == "check"
    lst = CHECK_SERVICES if chk else LEAD_SERVICES
    opts = "".join(f'<label class="lf-opt"><input type="radio" name="{uid}-svc" value="{t}"{" checked" if k == pre else ""}><span>{t.replace("낸 세금", "납부한 세금")}</span><i></i></label>' for k, t in lst)  # 보이는 글자만 바꿈: value는 구글 설문 선택지와 같아야 함
    cfg = dict(LEAD, tag="[무료 확인] " if chk else "[상담 신청] ")
    data = esc(json.dumps(cfg, ensure_ascii=False))
    title = "환급·절세 가능 여부 무료 확인" if chk else "1:1 상담 신청"
    sub = "돌려받을 세금이나 줄일 수 있는 세금이 있는지<br>먼저 확인해 연락드립니다." if chk else "상담 분야를 고르고 연락처를 남겨 주세요."
    ph = "예: 2023년에 직원을 새로 뽑았습니다" if chk else "예: 작년 종합소득세 공제를 빠뜨린 것 같습니다"
    btn = "무료 확인 신청하기 →" if chk else "상담 신청 →"
    foot = "가능 여부 확인은 최대한 무료로 진행합니다.<br>복잡한 사안은 비용이 발생할 수도 있으며, 미리 안내해 드립니다." if chk else "신청 확인과 첫 연락은 무료입니다.<br>비용이 발생하는 업무는 먼저 안내해 드립니다."
    sub, foot = sub_ or sub, foot_ or foot
    return f'''<form id="f-{uid}" class="lead{" check" if chk else ""}" data-cfg="{data}" novalidate>
{f"<h2>{title}</h2>" if head else ""}
<p class="lf-sub">{sub}</p>
<div class="lf-opts">{opts}</div>
<div class="lf-fields">
<label>성함 <input name="name" autocomplete="name" maxlength="20" placeholder="예: 홍길동 (호칭도 가능)"></label>
<label><span>연락처 <span class="opt">(전화 또는 이메일)</span></span><input name="phone" autocomplete="tel" maxlength="60" placeholder="전화번호 또는 이메일"></label>
<label>연락 가능한 시간 <select name="time"><option value="">상관없음</option><option>오전 (9~12시)</option><option>오후 (13~18시)</option><option>저녁 (18시 이후)</option></select></label>
<label class="wide"><span>간단한 내용 <span class="opt">(선택)</span></span><textarea name="memo" rows="2" maxlength="300" placeholder="{ph}"></textarea></label>
</div>
<div class="lf-agree">
<label class="lf-all"><input type="checkbox" data-all><span><b>[필수]</b> 개인정보 수집·이용·보관 동의</span></label>
<p class="lf-note">상담 연락에만 쓰며, 다른 곳에 제공하거나 판매하지 않습니다.</p>
<details class="lf-more"><summary>동의 항목 자세히 보기 (2개)</summary>
<div class="lf-items">
<label><input type="checkbox" name="a1"><span><b>[필수]</b> 개인정보 수집·이용 동의</span></label>
<details><summary>내용 보기</summary><table>
<tr><th>수집 항목</th><td>성함, 연락처(전화번호 또는 이메일), 상담 분야, 연락 가능한 시간, 문의 내용(선택)</td></tr>
<tr><th>이용 목적</th><td>상담 신청 확인 및 연락</td></tr>
<tr><th>보유 기간</th><td>{PRIVACY_KEEP} 후 파기<br>상담으로 이어지지 않으면 <span class="nw">신청일부터 1년</span> 후 파기</td></tr>
<tr><th>거부 권리</th><td>동의를 거부할 수 있으며, 거부하시면 이 양식으로는 신청할 수 없습니다. 전화·카카오톡으로는 문의하실 수 있습니다.</td></tr>
</table></details>
<label><input type="checkbox" name="a2"><span><b>[필수]</b> 개인정보 국외 보관 동의 <small>(신청 내용을 Google 서버에 저장)</small></span></label>
<details><summary>내용 보기</summary><table>
<tr><th>저장 항목</th><td>위 수집 항목 전부</td></tr>
<tr><th>저장 국가·시기·방법</th><td>미국 등 Google 데이터센터 소재 국가 / 신청 버튼을 누를 때 / 암호화 통신으로 전송</td></tr>
<tr><th>저장 서비스 제공업체</th><td>Google LLC (설문지·스프레드시트)<br>문의 googlekrsupport<wbr>@google.com</td></tr>
<tr><th>목적·기간</th><td>상담 신청 내용 보관<br>{PRIVACY_KEEP}<br>상담으로 이어지지 않으면 <span class="nw">신청일부터 1년</span></td></tr>
<tr><th>거부 방법·효과</th><td>체크하지 않으시면 됩니다. 이 경우 이 양식으로는 신청할 수 없으며, 전화·카카오톡으로 문의하실 수 있습니다.</td></tr>
</table></details>
</div>
</details>
<p class="lf-pp"><a href="/privacy/">개인정보 처리방침 전문 보기</a></p>
</div>
<button type="submit" class="lf-btn">{btn}</button>
<p class="lf-msg" aria-live="polite"></p>
<p class="lf-foot">{foot}</p>
</form>'''

def build_privacy():
    if not LEAD_ENABLED:
        return
    body = f'''<div class="narrow privacy" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 6px">개인정보 처리방침</h1>
<p class="lead">{NAME}(이하 "사무소")⁠은 상담 신청 과정에서 받는 개인정보를 아래와 같이 처리합니다.</p>
<h2>1. 처리 목적</h2><p>상담 신청 확인 및 연락, 경정청구 확인 계산기를 통한 경정청구 1차 무료 검토 및 연락. 이 목적 외의 용도로 쓰지 않습니다.</p>
<h2>2. 처리 항목</h2><p>상담 신청: 성함, 연락처(전화번호 또는 이메일), 상담 분야, 연락 가능한 시간, 문의 내용(선택).</p><p>경정청구 확인 계산기: 성함, 연락처, 계산기에 입력한 내용(나이·병역 기간, 사업장 정보, 신고·납부 내역, 직원 수, 연말정산·취업 정보)과 계산 결과. 자세한 항목은 동의 화면에서 확인하실 수 있습니다.</p><p>주민등록번호 등 고유식별정보는 받지 않습니다.</p>
<h2>3. 보유 기간과 파기</h2><p>{PRIVACY_KEEP} 보관한 뒤 파기합니다. 상담으로 이어지지 않은 신청은 신청일부터 1년이 지나면 파기합니다. 세무대리 계약을 맺은 경우 그 계약에 따른 자료는 계약과 관련 법령에서 정한 기간 동안 따로 보관합니다. 전자 파일은 복구할 수 없는 방법으로 삭제합니다.</p>
<h2>4. 제3자 제공</h2><p>정보주체의 동의나 법령에 따른 경우가 아니면 제3자에게 제공하지 않습니다.</p>
<h2>5. 국외 이전(보관)</h2>
<p>신청 내용은 Google 설문지·스프레드시트에 저장되며, 이 과정에서 해외 서버에 보관됩니다. 저장 목적 외에 제공하거나 판매하지 않습니다.</p>
<table class="info"><tr><th>저장 서비스 제공업체</th><td>Google LLC<br>문의 googlekrsupport<wbr>@google.com</td></tr><tr><th>국가</th><td>미국 등 Google 데이터센터 소재 국가</td></tr><tr><th>시기·방법</th><td>신청 시 인터넷 전송(암호화 통신)</td></tr><tr><th>항목</th><td>위 2번 항목 전부</td></tr><tr><th>목적·기간</th><td>신청 내용 보관 / 위 3번과 같음</td></tr><tr><th>거부</th><td>해외 서버 저장에 동의하지 않으시면 양식 신청은 할 수 없고, 전화·카카오톡으로 문의하실 수 있습니다.</td></tr></table>
<h2>6. 정보주체의 권리</h2><p>언제든지 본인 정보의 열람, 정정, 삭제, 처리 정지를 요청할 수 있습니다. 아래 연락처로 요청하시면 지체 없이 처리합니다.</p>
<h2>7. 안전성 확보 조치</h2><p>신청 내용은 접근 권한을 대표 세무사로 한정한 계정에 보관하고, 2단계 인증을 사용합니다.</p>
<h2>8. 개인정보 보호책임자</h2><table class="info"><tr><th>책임자</th><td>{PERSON} (대표 세무사)</td></tr><tr><th>연락처</th><td><a href="tel:{TEL}">{TEL}</a><span class="sp"> </span><a href="mailto:{EMAIL}">{EMAIL}</a></td></tr></table>
<p class="note" style="margin-top:24px">시행일: 2026년 9월 20일<br>개정: 2026년 10월 23일 (경정청구 항목 추가)<br>개정: 2026년 12월 30일 (취업자 감면 항목 추가)</p>
</div>'''
    write("privacy/index.html", page(f"개인정보 처리방침 | {NAME}", "세무회계택 상담 신청 개인정보 처리방침입니다.", "/privacy/", body, "privacy"))

def build_contact():
    if LEAD_ENABLED:
        form = lead_form(None, "lc", sub="분야를 고르고 연락처를 남겨 주세요.<br>환급·절세가 가능한지도 먼저 확인합니다.", head=False,
                         foot="가능 여부 확인은 최대한 무료로 진행합니다.<br>비용이 드는 사안은 미리 안내해 드립니다.")
    elif FORM_URL:
        form = f'<div class="form-wrap"><iframe src="{FORM_URL}?embedded=true" title="상담 신청" loading="lazy"></iframe></div>'
    else:
        form = '<div class="placeholder">온라인 문의 접수 양식을 준비 중입니다. 그동안은 카카오톡 채널이나 이메일로 남겨 주세요.</div>'
    body = f'''<div class="narrow" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 6px">상담 신청</h1>
<p class="lead" style="margin:0 0 22px">신청해 주시면 영업일 기준 1~2일 안에 대표 세무사가 직접 연락드립니다.</p>
<div class="lf-pre">
<b>신청 전에 확인해 주세요</b>
<p>주민등록번호, 계좌번호, 비밀번호는 적지 마세요.</p>
<p>접수만으로 세무대리 계약이 되지는 않습니다.</p>
</div>
{form}
<h2 class="sec" style="margin-top:40px">다른 연락 방법</h2>
<table class="info">
<tr><th>카카오톡</th><td><a href="{KAKAO}" target="_blank" rel="noopener">카카오톡채널 - 세무회계 택</a></td></tr>
<tr><th>이메일</th><td><a href="mailto:{EMAIL}">{EMAIL}</a></td></tr>
<tr><th>전화</th><td><a href="tel:{TEL}">{TEL}</a></td></tr>
<tr><th>주소</th><td>{ADDR1H} {ADDR2}<br><a class="more" href="/location/">오시는 길 보기 →</a> <span class="lk-sep">·</span> <a class="more" href="{NPLACE}" target="_blank" rel="noopener">네이버 지도에서 보기 →</a></td></tr>
</table>
<h2 class="sec" style="margin-top:40px">상담 방법</h2>
<table class="info area">
<tr><th>비대면</th><td>모든 업무는 지역에 상관없이 비대면으로 진행\u00a0가능합니다.<br>전화, 카카오톡, 이메일로 편하게 연락\u00a0주세요.</td></tr>
<tr><th>대면</th><td>필요에 따라 사무실에서 직접 만나 상담하실 수\u00a0있습니다.<br>외부 미팅은 일정과 장소를 협의해 진행\u00a0가능합니다.</td></tr>
</table>
<div style="margin-top:44px">{flow_html()}</div>
<section class="block search-block" style="padding-top:0">{SEARCH_BOX}</section>
</div>'''
    write("contact/index.html", page(f"상담 신청 | {NAME}", "세무회계택 김태형 세무사 상담 신청 페이지입니다. 경정청구, 양도·상속·증여세, 세무기장과 세금 신고대리, 세무조사 대응 등 분야를 고르고 연락처를 남기시면 영업일 기준 1~2일 이내에 연락드립니다.", "/contact/", body, "contact"))

def build_disclaimer():
    body = f'''<div class="narrow" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 20px">이용 안내 및 면책</h1>
<article>
<h2>1. 제공하는 정보의 성격</h2>
<p>이 사이트의 세무 Q&amp;A, 검색 답변, 세금 계산기는 세법에 대한 일반적인 정보를 제공하기 위한 것입니다. 특정인의 개별 사안에 대한 세무 자문이나 세무대리가 아니며, 이 사이트를 이용하는 것만으로 세무대리 계약이 이루어지지 않습니다.</p>
<h2>2. 정보의 기준 시점</h2>
<p>각 글과 계산기에는 작성·수정 기준일이 적혀 있습니다. 세법은 자주 개정되므로 기준일 이후 바뀐 내용이 반영되지 않았을 수 있습니다.</p>
<h2>3. 계산기</h2>
<p>계산기는 이용자가 입력한 값과 기준일 현재 법령을 바탕으로 한 참고용 산출 결과를 보여 줍니다. 재산 평가, 거래 시기, 이전 거래 이력, 가족 관계 등 개별 사정이나 입력 오류, 계산기 자체의 오류로 실제 세액과 다를 수 있으며, 산출 결과가 신고 세액이나 과세관청의 결정을 보장하지 않습니다. 계산기에 입력한 내용은 상담이나 무료 검토를 신청하실 때만 함께 전송됩니다.</p>
<h2>4. 검색 답변</h2>
<p>검색 답변은 {PERSON}가 작성·검수한 Q&amp;A 글 가운데 입력한 질문과 맞는 글의 요약을 보여 주는 것이며, 질문 내용에 맞춘 새로운 답변을 만들어 내는 기능이 아닙니다.</p>
<h2>5. 책임의 한계</h2>
<p>이 사이트의 정보만을 근거로 한 판단이나 신고로 생긴 손해에 대하여 {NAME}은 관련 법령이 허용하는 범위에서 책임을 지지 않습니다. 실제 신고·거래 전에는 반드시 세무 전문가와 상담하시기 바랍니다.</p>
<h2>6. 문의 접수</h2>
<p>문의를 남기실 때 주민등록번호, 계좌번호, 홈택스 비밀번호 같은 정보는 적지 마세요. 접수된 문의는 확인한 뒤 순서대로 연락드리며, 접수만으로 상담이나 세무대리 계약이 성립하지 않습니다.</p>
<p class="disclaimer">시행일: 2026년 9월 20일<br>개정: 2026년 12월 30일 (계산기 안내 수정)</p>
</article></div>'''
    write("disclaimer/index.html", page(f"이용 안내 및 면책 | {NAME}", "세무회계택 홈페이지의 글·검색·계산기 이용 안내와 면책 사항입니다.", "/disclaimer/", body))

def build_404():
    body = '<div class="narrow" style="padding:60px 20px"><h1 style="color:var(--green)">페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 삭제된 페이지입니다.</p><div class="btns"><a class="btn primary" href="/">첫 화면으로</a><a class="btn ghost" href="/qa/">세무 Q&amp;A</a></div></div>'
    write("404.html", page("페이지를 찾을 수 없습니다 | " + NAME, "", "/404.html", body).replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1))

# 서비스 페이지 첫 화면 수수료 한 줄 — /fees/ 공개 금액과 같게 유지할 것(2026-10-14)
SVC_PRICE = {
    "bookkeeping": '월 70,000원~ <small>(1인 사업자 할인 적용, 부가세 별도)</small>',
    "tax-filing": '<span class="kp">부가가치세 150,000원~</span>, <span class="kp">종합소득세 200,000원~</span> <small>(부가세 별도)</small>',
    "capital-gains": '500,000원~ <small>(양도가액 5억원 초과분 0.1% 추가, 부가세 별도)</small>',
    "inheritance-tax": '<span class="kp">간단 신고 2,000,000원~</span>, <span class="kp">일반 신고 3,000,000원~</span> <small>(부가세 별도)</small>',
    "gift-tax": '300,000원~ <small>(증여가액 3억원 초과분 0.1% 추가, 부가세 별도)</small>',
    "refund-claim": '환급세액의 20% <small>(최소 500,000원, 부가세 별도)</small><br><small>가능 여부 확인은 최대한 무료로 진행합니다</small>',
    "tax-audit": '<span class="kp">세무조사 대응 1,500,000원~</span>, <span class="kp">불복 감액세액의 20%~</span> <small>(부가세 별도)</small>',
    "tax-planning": '상담 30분 100,000원~ <small>(사전 서류 검토 200,000원~, 부가세 별도)</small>',
}

# 상속세·증여세 페이지: 고민별 입구와 상담 전 준비물(2026-12-29, 같은 날 두 페이지로 나눔). 답은 이미 올린 글과 영상 내용만 씀
INH_ASK = [
    ("상속세가 나올지 궁금합니다", "배우자와 자녀가 있으면 10억원, 자녀만 있으면 5억원까지는 보통 상속세가 없습니다. 사전증여 재산이 있으면 달라질 수도 있습니다.",
     [("간단 계산기", "상속세 예상 세액 확인", "/calculators/inheritance-tax/"), ("영상", "서울 집 한 채도 상속세 대상입니다", "/video/seoul-one-house-inheritance-tax/"), ("Q&amp;A", "상속세 일괄공제는 얼마인가요?", "/qa/inheritance-lump-sum-deduction/")]),
    ("상속세가 0원인데 신고해야 하나요?", "부동산을 상속받으셨다면 신고를 검토하시는 것이 좋습니다. 상속 당시 평가한 가액이 나중에 양도할 때 취득가액이 되기 때문입니다.",
     [("영상", "상속세 0원이어도 신고하는 이유", "/video/inheritance-zero-tax-appraisal/"), ("Q&amp;A", "감정평가에 따른 양도세 차이", "/qa/inherited-property-appraisal-value/")]),
    ("부모님 집, 증여와 상속 중에 고민입니다", "세금 비교에 앞서 부모님의 노후자금이 충분한지부터 확인하셔야 합니다. 미리 증여하면 상속공제 한도가 줄어들 수도 있습니다.",
     [("영상", "부모님 집, 증여·상속·매매 비교", "/video/parent-house-gift-inherit-sale/"), ("Q&amp;A", "미리 증여하면 면제한도가 줄어드는 이유", "/qa/inheritance-tax-exemption-prior-gift/")]),
    ("자녀에게 미리 증여하고 싶습니다", "10년간 성인 자녀는 5천만원, 미성년 자녀는 2천만원까지 증여세가 없습니다. 부모·조부모에게 받은 금액은 합산합니다.",
     [("간단 계산기", "증여세 예상 세액 확인", "/calculators/gift-tax/"), ("영상", "자녀 증여 방법 세 가지 비교", "/video/child-gift-methods/"), ("Q&amp;A", "가족별 증여세 한도", "/qa/gift-tax-limit/")]),
    ("상속세는 언제까지 신고해야 하나요?", "사망일이 속하는 달의 말일부터 6개월 이내에 신고합니다.",
     [("간단 계산기", "상속 신고기한 확인", "/calculators/filing-deadline/#inh"), ("Q&amp;A", "사망 후 세금 일정 정리", "/qa/inheritance-filing-schedule/")]),
    ("증여세는 언제까지 신고해야 하나요?", "증여일이 속하는 달의 말일부터 3개월 이내에 신고합니다.",
     [("간단 계산기", "증여세 신고기한 확인", "/calculators/filing-deadline/")]),
]
# 서류는 대표님 '세무회계택 서류 안내' 아티팩트(상속 간단 유형 2026.10.23, 증여)와 상증법 시행령 제64조②·제65조② 기준
INH_LATER = [("재산 조회", "안심상속 원스톱서비스 조회 결과"), ("고인 서류", "가족관계증명서, 기본증명서, 말소자 초본 (주민센터 발급)"), ("상속인 서류", "신분증"), ("부동산", "등기부등본, 임대차계약서 (임대 중인 경우)"), ("예금·주식", "사망일 기준 잔액증명서, 사망 전 10년간 거래내역 (해지 계좌 포함)"), ("보험금·퇴직금", "지급 내역서"), ("채무", "대출 잔액증명서, 전세계약서, 차용증"), ("공과금·병원비", "사망 후 납부한 세금·카드대금·병원비 영수증"), ("장례비", "장례식장 영수증, 봉안시설 계약서"), ("사전증여 재산", "당시 증여세 신고서"), ("유언·재산 분할", "유언장, 상속재산분할협의서 (상담 후 작성 가능)")]
GIFT_LATER = [("기본 서류", "가족관계증명서, 수증자(받는 분) 신분증"), ("현금", "계좌이체 내역, 증여계약서"), ("부동산", "증여계약서, 등기부등본, 임대차계약서 (임대 중인 경우), 감정평가서 (있는 경우)"), ("주식", "증권사 잔고증명서, 거래내역"), ("부담부증여", "대출 잔액증명서, 전세계약서, 증여자(주시는 분) 취득계약서"), ("10년 이내 사전증여", "당시 증여세 신고서 (아버지·어머니 증여는 합산)"), ("혼인·출산 공제", "혼인관계증명서, 자녀 기본증명서")]
INH_ASK_OF = {"inheritance-tax": [0, 1, 2, 4], "gift-tax": [3, 2, 5]}  # 위 목록의 순번
def inh_ask(k):
    r = "".join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p><ul>' + "".join(f'<li><a href="{u}"><span>{c}</span>{esc(t)}</a></li>' for c, t, u in L) + "</ul></details>" for q, a, L in (INH_ASK[i] for i in INH_ASK_OF[k]))
    return f'<section class="inh-ask"><h2>어떤 점이 고민이신가요?</h2>{r}<p class="rel-svc"><a href="/qa/#gift">상속·증여세 Q&amp;A 더 보기 →</a></p></section>'
INH_FIRST_OF = {"inheritance-tax": ["안심상속 원스톱서비스 조회 결과", "고인의 가족관계증명서", "재산 목록 (부동산, 예금 등)"],
                "gift-tax": ["증여자와 수증자의 관계", "증여할 재산과 금액", "10년 이내 증여 내역"]}
def inh_ready(k):
    T, n = (INH_LATER, "상속세") if k == "inheritance-tax" else (GIFT_LATER, "증여세")
    tbl = "<table>" + "".join(f"<tr><th scope=\"row\">{a}</th><td>" + " ".join(f"<span class=\"it\">{x}</span>" for x in b.replace(", ", ",|").replace(" (", "|(").split("|")) + "</td></tr>" for a, b in T) + "</table>"
    li = "".join(f"<li>{x}</li>" for x in INH_FIRST_OF[k])
    return f'''<section class="inh-ready"><h2>처음 상담은 이것만 있으면 됩니다</h2>
<ul class="ticks inh-first">{li}</ul>
<p class="inh-easy">다 준비하지 못하셨어도 먼저 연락 주세요. 나머지는 상황에 맞춰 하나씩 안내해 드립니다.</p>
<details class="box fold"><summary class="label">{n} 신고 필요서류</summary>{tbl}</details>
<p class="inh-note">해당하는 항목만 준비하시면 됩니다.</p></section>'''

# 주요 서비스 목록(2026-12-29). 서류 안내는 대표님 검토 전이라 '준비 중'만 표시
SVC_GROUPS = [  # (묶음 이름, 어떤 때, [(서비스 키, 한 줄 설명)])
    ("사업자 세금", "사업을 하고 계실 때", [("bookkeeping", "장부 작성과 매달 세무 관리"), ("tax-filing", "부가가치세, 종합소득세, 법인세 신고")]),
    ("양도·상속·증여세", "재산을 팔거나 물려줄 때", [("capital-gains", "팔기 전 세액 검토와 양도 후 신고"), ("inheritance-tax", "재산 평가와 상속세 신고"), ("gift-tax", "방법별 세액 비교와 증여세 신고")]),
    ("세금 환급", "더 낸 세금이 있을 때", [("refund-claim", "누락된 공제·감면 확인과 환급 청구")]),
    ("기타", "미리 확인하거나 대응할 때", [("tax-planning", "선택지별 세금 비교"), ("tax-audit", "소명 자료 준비와 조사 대응")]),
]

SVC2 = True  # 서비스 페이지 정리 적용(2026-10-14) — False로 바꾸면 이전 배치로 돌아감
def build_services(posts):
    names = {k: t for k, t, _ in ALL_SERVICES}
    assert sorted(k for _, _, L in SVC_GROUPS for k, _ in L) == sorted(names), "SVC_GROUPS에 빠진 서비스가 있습니다"
    sec = "".join(f'<section><h2>{g} <small>{w}</small></h2><ul>' + "".join(f'<li><a href="/services/{k}/"><b>{names[k]}</b><span>{d}</span></a></li>' for k, d in L) + "</ul></section>" for g, w, L in SVC_GROUPS)
    body = f'''<div class="wrap calc-idx svc-idx" style="padding-top:36px">
<h1 style="color:var(--green);margin:0 0 6px">주요 서비스</h1>
<p class="lead" style="margin:0 0 24px">개인사업자·법인사업자 세무부터 부동산·가족 간 세금까지, 세무회계택이 수행하는 업무입니다.</p>
{sec}<section id="docs"><h2>서류 안내 <small>신고를 맡기실 때</small></h2><p class="doc-soon">준비 중</p></section></div>'''
    write("services/index.html", page(f"주요 서비스 | {NAME} {PERSON}", "세무회계택 김태형 세무사의 수행 업무 — 세무기장, 세금 신고대리, 양도소득세, 상속·증여세, 경정청구, 세무조사·조세불복, 절세상담.", "/services/", body, "svc"))
    # 예전 주소(상속·증여세 한 페이지): 검색과 지난 글에서 들어오는 분을 두 페이지로 안내(2026-12-29)
    write("services/inheritance-gift/index.html", page(f"상속·증여세 | {NAME} {PERSON}", "상속세와 증여세 업무 안내입니다. 세무회계택 김태형 세무사가 예상 세액 계산부터 신고까지 진행합니다.", "/services/inheritance-gift/",
        f'''<div class="wrap calc-idx svc-idx" style="padding-top:28px">
<p class="crumb"><a href="/">홈</a> › <a href="/services/">주요 서비스</a> › 상속·증여세</p>
<h1 style="color:var(--green);margin:0 0 6px">상속·증여세</h1>
<p class="lead" style="margin:0 0 24px">필요하신 업무를 골라 주세요.</p>
<section><h2>상속·증여세 <small>재산을 물려주고 받을 때</small></h2><ul><li><a href="/services/inheritance-tax/"><b>상속세</b><span>재산 평가와 상속세 신고</span></a></li><li><a href="/services/gift-tax/"><b>증여세</b><span>방법별 세액 비교와 증여세 신고</span></a></li></ul></section></div>''', "svc"))
    for k, t, d in ALL_SERVICES:
        x = SERVICE_DETAIL[k]
        do = "".join(f"<li>{esc(v)}</li>" for v in x["do"])
        fr = "".join(f"<li>{esc(v)}</li>" for v in x["for"])
        note = f'<p class="note">{esc(x["note"])}</p>' if x.get("note") else ""
        calc = f'<p style="font-family:var(--sans);margin-top:14px"><a class="more" href="{x["calc"][0]}">{x["calc"][1]} →</a></p>' if x.get("calc") else ""
        others = "".join(f'<a href="/services/{k2}/">{t2}</a>' for k2, t2, _ in ALL_SERVICES if k2 != k)
        wb = [("수수료 할인", "기장 거래처는 양도소득세·상속세·증여세 등 기장 외 업무 수수료에 20% 할인이 적용됩니다."), ("보조금 정보 제공", "해당 가능성이 있는 지원사업·보조금 정보를 정리해 전달드립니다. 신청 요건은 공고 기관에서 직접 확인하셔야 합니다.", WHY[3][2])]  # 기장 서비스 페이지 문구는 그대로(소개 페이지 문구만 2026-11-24 수정)
        tps = SERVICE_TOPICS.get(k, [])
        biz = k in ("bookkeeping", "tax-filing")  # 사업자 업무는 사업자 세금(category: business) 글만
        rq = [p for p in posts if topic_of(p) in tps and (not biz or p.get("category") == "business")][:(3 if SVC2 else 5)]
        rel_q = ""
        if rq:
            items = "".join(f'<li><a href="/qa/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in rq)
            first = tps[0]
            rel_q = f'<section class="svc-qa"><h2>관련 세무 Q&amp;A</h2><ul>{items}</ul><p class="rel-svc"><a href="/qa/#{first}">{TOPIC_NAME[first]} Q&amp;A 더 보기 →</a></p></section>'
        _vk = SERVICE_VIDEO.get(k)
        vid_b = (f'<section class="svc-vid"><h2>영상으로 먼저 보기</h2>{vbox(VBY[_vk], "▶ 김태형 세무사 직접 설명")}</section>' if _vk and _vk in VBY else "")
        why_b = (f'<section class="why-svc"><h2>기장 거래처 혜택</h2><div class="grid why-grid">{why_cards(wb)}</div></section>' if k == "bookkeeping" else "")
        ask_b = ready_b = ""
        if k in INH_ASK_OF:  # 고민별 입구가 관련 글·영상·계산기 링크를 대신함
            ask_b, ready_b, calc, rel_q, vid_b = inh_ask(k), inh_ready(k), "", "", ""
        body = f'''<div class="wrap svc-page{" v2" if SVC2 else ""}" style="padding-top:28px">
<p class="crumb"><a href="/">홈</a> › <a href="/services/">주요 서비스</a> › {t}</p>
<h1>{t}</h1>
<p class="lead">{esc(x["intro"])}</p>
<div class="svc-top"><p class="svc-price"><span class="lb">수수료</span><span class="v">{SVC_PRICE.get(k, "")}</span><a href="/fees/">수수료 안내 전체 →</a></p><div class="btns"><a class="btn primary" href="/contact/" data-mlead>상담 신청</a><a class="btn kk" href="{KAKAO}" target="_blank" rel="noopener"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡 상담</a><a class="btn ghost" href="tel:{TEL}">전화 {TEL}</a></div></div>
<div class="svc-cols">
<section><h2>수행 업무</h2><ul class="ticks">{do}</ul></section>
<section><h2>이런 분께 필요합니다</h2><ul class="ticks">{fr}</ul></section>
</div>{note}{calc}{rel_q}{vid_b}{why_b}{ask_b}{ready_b}
{flow_html()}
{"" if SVC2 else '<p class="rel-svc"><a href="/fees/">수수료 안내 보기 →</a></p>'}
{lead_form(SVC_TO_LEAD.get(k), "ls")}
<nav class="svc-others"><span>다른 서비스</span>{others}</nav>
</div>'''
        ld = [{"@type": "Service", "name": t, "description": x["intro"], "provider": {"@id": SITE + "/#org"}, "areaServed": "대한민국", "url": f"{SITE}/services/{k}/"},
              {"@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
                  {"@type": "ListItem", "position": 2, "name": "주요 서비스", "item": SITE + "/services/"},
                  {"@type": "ListItem", "position": 3, "name": t, "item": f"{SITE}/services/{k}/"}]}]
        write(f"services/{k}/index.html", page(f"{t} | {NAME} {PERSON}", f"{x['intro']} 서울 동대문구 청량리 세무회계택 김태형 세무사.", f"/services/{k}/", body, "svc", ld))

# 수수료 안내 — 기준: 09. 서식\00. 업무 필수자료(자체제작)\01. 세무대리수수료(세무회계택,2027.01.01,V7).xlsx
FEES = [
    ("세무기장", [("개인사업자", "간이과세", "월 70,000원 ~"), ("개인사업자", "일반과세", "월 80,000원 ~"), ("법인사업자", "", "월 120,000원 ~")],
     ["1인 사업자 특별 할인을 적용한 최저 금액입니다.", "매출·자산 규모에 따라 달라지며, 세무조정료는 별도입니다."]),
    ("세금 신고대리", [("부가가치세", "", "150,000원 ~"), ("종합소득세", "", "200,000원 ~"), ("사업장현황신고", "면세사업자", "200,000원 ~")], []),
    ("양도·상속·증여", [("양도소득세", "", "500,000원 ~"), ("증여세", "", "300,000원 ~"),
                         ("상속세", "간단 신고", "2,000,000원 ~"), ("상속세", "일반 신고", "3,000,000원 ~"), ("신고 전 세액 계산", "", "200,000원 ~")],
     ["양도가액 5억원·증여가액 3억원 초과분은 0.1%를 더합니다.", "상속세 간단 신고: 상속재산이 자녀만 있으면 5억원, 배우자도 있으면 10억원보다 적은 것이 명확한 경우", "상속세 일반 신고: 난이도에 따라 총 상속재산의 0.3~0.4% (최소 3,000,000원)", "상속세 신고 후 세무서의 자료 요청에 대한 답변은 수수료에 포함되며, 정식 세무조사 대응은 별도입니다.", "계산 후 신고까지 맡기시면 계산 수수료는 신고 수수료에서 전액 차감합니다."]),
    ("세무상담·기타", [("세무 상담", "사전 검토 없음", "30분 100,000원 ~"), ("세무 상담", "사전 서류 검토", "200,000원 ~"), ("세무조사 대응", "", "1,500,000원 ~"), ("경정청구", "세금 환급", "환급세액의 20% <small>(최소 500,000원)</small>"),
                     
                      ("불복", "이의신청·심사·심판", "감액세액의 20% ~")], ["경정청구·불복은 1억원 초과분에 15%를 적용합니다.", "상담은 전화·대면·이메일·메신저 채팅 모두 가능합니다."]),
]

AREA_DONG = ["청량리동", "전농동", "회기동", "제기동", "답십리동",
             "휘경동", "이문동", "용두동", "장안동", "신설동"]

def build_area():
    import urllib.parse as up
    q = "왕산로 200 롯데캐슬SKY-L65"
    nmap = NPLACE
    kmap = "https://map.kakao.com/?q=" + up.quote(q)
    chips = "".join(f'<span>{d}</span>' for d in AREA_DONG)
    others = "".join(f'<a href="/services/{k}/">{t}</a>' for k, t, d in SERVICES if k != "bookkeeping")
    body = f'''<div class="wrap" style="padding-top:28px">
<p class="crumb"><a href="/">홈</a> › 동대문구 세무사</p>
<h1 class="area-h1">동대문구·청량리 세무사 — 세무회계택 김태형 세무사</h1>
<p class="lead">세무회계택은 서울 동대문구 <span class="nw">왕산로 200(전농동)</span> 롯데캐슬SKY-L65에 있는 세무사 사무소입니다.<br>
청량리역 바로 인근이라 지하철·버스 어느 쪽으로도 찾아오시기 편합니다.</p>
<p class="ln">{PERSON}가 상담부터 신고서 최종 검토까지 직접 진행합니다.<br>
전화, 카카오톡, 이메일 모두 대표 세무사가 직접 확인합니다.</p>
<p class="area-cred">현재 서울시 마을세무사(중랑구)로도 활동하고 있습니다.</p>
<div class="btns" style="margin:18px 0 6px"><a class="btn primary" href="/contact/#f-lc">상담 신청</a><a class="btn kk" href="{KAKAO}" target="_blank" rel="noopener"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 3.2c-5.3 0-9.6 3.4-9.6 7.6 0 2.7 1.8 5.1 4.5 6.4l-.9 3.4c-.1.3.3.6.6.4l4-2.6c.5.1.9.1 1.4.1 5.3 0 9.6-3.4 9.6-7.7S17.3 3.2 12 3.2z"/></svg>카카오톡 상담</a></div>
</div>

<section class="block alt"><div class="wrap">
<h2 class="sec">동대문구 사업자 세무기장</h2>
<div class="area-bk">
<p class="t">개인사업자·법인사업자의 장부를 작성하고 매달 세무 업무를 관리해 드립니다.</p>
<ul class="ticks"><li>사업을 시작해 장부를 처음 맡기시는 분</li><li>매출이 늘어 장부 작성이 부담되시는 분</li><li>직접 신고하다가 누락이 걱정되시는 분</li></ul>
<div class="btns" style="margin-top:16px"><a class="btn primary" href="/services/bookkeeping/">세무기장 자세히 보기 →</a><a class="btn ghost" href="/calculators/bookkeeping-fee/">기장료 계산해 보기</a></div>
</div>
<p class="area-other"><b>그 밖의 업무</b>{others}</p>
</div></section>

<div class="wrap"><section class="block">
<h2 class="sec">기장료를 공개하고 있습니다</h2>
<p class="ln">세무회계택은 기장료와 신고 수수료를 매출 구간별로 공개합니다.<br>
아래는 월 기장료입니다(부가세 별도).</p>
<div class="area-fee"><div><span>개인사업자 (간이과세자)</span><b>70,000원~</b></div><div><span>개인사업자 (일반과세자)</span><b>80,000원~</b></div><div><span>법인사업자</span><b>120,000원~</b></div></div>
<p class="note" style="margin-top:10px">* 4대보험 근로자가 없는 1인 사업자에 한해 할인가가 적용된 금액입니다.</p>
<p class="ab-more" style="margin-top:14px"><a href="/calculators/bookkeeping-fee/">매출액으로 기장료 계산해 보기 →</a><span class="lk-sep"> </span><a href="/fees/">수수료 안내 전체 보기 →</a></p>
</section></div>

<section class="block alt"><div class="wrap">
<h2 class="sec">동대문구에서 창업을 준비하고 계시면</h2>
<p class="ln">간이과세자와 일반과세자 중 무엇으로 시작할지, 업종코드를 무엇으로 할지는 사업자등록 때 정하게 됩니다.<br>
등록 전에 아래 영상으로 먼저 확인해 보시고, 본인 업종에 맞는 선택이 궁금하시면 상담 신청을 남겨 주세요.</p>
<div class="area-vids">{vbox(VBY["02"], "▶ 김태형 세무사 직접 설명")}{vbox(VBY["03"], "▶ 김태형 세무사 직접 설명")}</div>
</div></section>

<div class="wrap"><section class="block">
<h2 class="sec">가까운 동네</h2>
<div class="area-chips">{chips}</div>
<p class="note ln" style="margin-top:14px">청량리역 일대는 전통시장과 상가가 모여 있고, 고려대학교·경희대학교·서울시립대학교·한국외국어대학교가 가까운 지역입니다.<br>
다른 지역에 계셔도 모든 업무는 비대면으로 진행 가능합니다.</p>
</section></div>

<section class="block alt"><div class="wrap">
<h2 class="sec">오시는 길</h2>
<p class="ln">청량리역은 KTX와 지하철 1호선·수인분당선·경의중앙선·경춘선이 만나는 서울 동북권 철도 거점입니다.<br>
지방에서 KTX로 올라오시거나 경기 동북부에서 오시는 경우에도 역에서 걸어오실 수 있습니다.<br>
앞으로 GTX-B·C 노선도 청량리역에서 교차할 예정입니다.</p>
<table class="info">
<tr><th>주소</th><td>{ADDR1H} {ADDR2}</td></tr>
<tr><th>지도</th><td><span style="white-space:nowrap"><a href="{nmap}" target="_blank" rel="noopener">네이버 지도</a>, <a href="{kmap}" target="_blank" rel="noopener">카카오맵</a>에서 보기</span></td></tr>
<tr><th>전화</th><td><span class="nw"><a href="tel:{TEL}">{TEL}</a></span> <span class="nw">(팩스 {FAX})</span></td></tr>
<tr><th>이메일</th><td><a href="mailto:{EMAIL}">{EMAIL}</a></td></tr>
</table>
<img class="loc-map" style="margin:14px 0 0" src="/assets/map-location.svg" width="1600" height="905" alt="세무회계택 약도 — 청량리역과 롯데백화점 사이 왕산로 200 롯데캐슬SKY-L65" loading="lazy">
<p class="note">외근·상담 중에는 통화 연결이 어려울 수 있습니다. 카카오톡 채널이나 이메일로 남겨 주시면 확인 후 연락드리겠습니다.
방문 상담은 미리 연락 주시면 시간을 맞춰 드립니다.</p>
</div></section>

<div class="wrap">
{lead_form(None, "la")}
</div>'''
    ld = [{"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "동대문구 세무사", "item": SITE + "/area/dongdaemun/"}]}]
    write("area/dongdaemun/index.html",
          page(f"동대문구 세무사 | 청량리·회기동 세무기장 — {NAME}",
               "서울 동대문구 왕산로 200, 청량리 세무회계택 김태형 세무사. 청량리동·전농동·회기동·제기동 등 동대문구 개인사업자·법인사업자의 세무기장과 세금 신고를 수행합니다. 기장료 공개.",
               "/area/dongdaemun/", body, "", ld, extra_head='<meta name="robots" content="max-image-preview:none">'))

def build_fees():
    def sec(t, rows, notes):
        r = "".join(f'<div class="row"><span>{a}{f" <small>({b})</small>" if b else ""}</span><span>{c}</span></div>' for a, b, c in rows)
        n = "".join(f"<p class=\"note\">* {x}</p>" for x in notes)
        return f'<section class="fee-sec"><h2 class="fh"><b>{t}</b></h2>{r}{n}</section>'
    grid = "".join(sec(*f) for f in FEES)
    body = f'''<div class="wrap fee-page" style="padding-top:36px">
<p class="crumb"><a href="/">홈</a> › <a href="/about/">사무소 소개</a> › 수수료 안내</p>
<h1>세무 수수료 안내</h1>
<p class="fee-sub">기본 수수료 기준이며, 부가가치세는 별도입니다</p>
<a class="ccard fee-calc" href="/calculators/bookkeeping-fee/"><span class="t">기장료 계산기</span><b>매출액 넣고 월 기장료 계산하기 →</b></a>
<div class="fee-grid">{grid}</div>
<section class="fee-disc"><h2 class="fh"><b>특별 할인 안내</b></h2>
<div class="pair"><div class="it"><p>1인 사업자 <small>(4대보험 가입 직원 없음)</small></p><b>기장료 20% 할인</b></div>
<div class="it"><p>기장 거래처</p><b>양도·상속·증여 등 20% 할인</b></div></div>
<p class="note c">수수료표는 4대보험 가입 직원이 있는 사업자를 기준으로 작성했습니다. <span class="kp">기장료 기준 금액은</span> <span class="kp">개인사업자(간이과세) 월 87,500원</span>, <span class="kp">개인사업자(일반과세) 월 100,000원</span>, <span class="kp">법인사업자 월 150,000원</span>입니다.</p></section>
<p class="fee-foot">위 금액은 기본 수수료이며, 신고 난이도와 상황에 따라 달라질 수 있습니다.<br>업무에 따라 착수 전 착수금이 발생할 수 있습니다.</p>
{lead_form(None, "lfe")}
<p class="rel-svc" style="margin:18px 0 48px"><a href="/assets/fee-guide-a4.pdf" target="_blank" rel="noopener">인쇄용 PDF(A4) 내려받기</a><span class="lk-sep"> </span><a href="/calculators/bookkeeping-fee/">기장료 계산기 →</a><span class="lk-sep"> </span><a href="/services/bookkeeping/">기장 서비스 안내 →</a></p>
</div>'''
    ld = [{"@type": "WebPage", "name": "세무 수수료 안내", "url": SITE + "/fees/", "about": {"@id": SITE + "/#org"}},
          {"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": "수수료 안내", "item": SITE + "/fees/"}]}]
    write("fees/index.html", page(f"세무 수수료 안내 | {NAME} {PERSON}", "세무회계택 기장료·신고대리·양도세·상속세·증여세·상담 수수료 안내. 간이과세 개인사업자 월 70,000원부터(1인 사업자 할인 적용, 부가세 별도).", "/fees/", body, "about", ld))

def build_sitemap(posts):
    today = datetime.date.today().isoformat()
    urls = [("/", today), ("/qa/", today), ("/about/", today), ("/location/", today), ("/calculators/", today), ("/calculators/gift-tax/", today), ("/calculators/inheritance-tax/", today), ("/calculators/bookkeeping-fee/", today), ("/calculators/acquisition-tax/", today), ("/calculators/capital-gains/", today), ("/calculators/one-house-capital-gains/", today), ("/calculators/non-business-land/", today), ("/calculators/filing-deadline/", today), ("/calculators/four-insurance/", today), ("/calculators/freelancer-withholding/", today), ("/calculators/amended-return/", today), ("/contact/", today), ("/disclaimer/", today), ("/services/", today), ("/fees/", today)] + ([("/privacy/", today)] if LEAD_ENABLED else []) + [(f"/services/{k}/", today) for k, _, _ in ALL_SERVICES]
    urls += [(f"/qa/{p['slug']}/", p.get("updated", p["date"])) for p in posts]
    urls += [("/area/dongdaemun/", today)]
    urls += [("/video/", today)] + [(f'/video/{v["slug"]}/', v["date"]) for v in VIDEOS if v.get("slug")]
    x = "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{x}</urlset>\n')

def build_llms(posts):  # AI 수집기용 사이트 안내 (2026-11-28). 정식 표준은 아님 — 사이트 소개·주요 페이지·Q&A 목록만 담는다
    strip = lambda t: re.sub(r"<[^>]+>", "", t)
    L = [f"# {NAME} ({PERSON})", "",
         f"> 서울 동대문구 청량리에 있는 세무사 사무소입니다. 개인사업자·법인사업자 기장, 종합소득세, 양도소득세, 상속·증여세, 경정청구 등의 세무업무를 수행합니다.", "",
         f"- 주소: {ADDR1} {ADDR2}", f"- 전화: {TEL}", f"- 이메일: {EMAIL}", f"- 상담 신청: {SITE}/contact/", "",
         "## 사무소 안내", f"- [사무소 소개]({SITE}/about/)", f"- [세무 수수료 안내]({SITE}/fees/)", f"- [찾아오는 길]({SITE}/location/)", f"- [주요 서비스]({SITE}/services/)"]
    L += [f"- [{t}]({SITE}/services/{k}/): {d}" for k, t, d in ALL_SERVICES]
    L += ["", "## 세금 계산기"] + [f"- [{t}]({SITE}{u}): {strip(d)}" for _, t, d, u in CALCS]
    L += ["", "## 세무 Q&A"] + [f"- [{p['title']}]({SITE}/qa/{p['slug']}/): {p['description']}" for p in posts]
    vids = [v for v in VIDEOS if v.get("slug")]
    if vids: L += ["", "## 영상으로 보는 세무 Q&A"] + [f"- [{v['title']}]({SITE}/video/{v['slug']}/)" for v in vids]
    L += ["", "## 안내", f"- 게시된 내용은 일반적인 세무 정보이며, 개별 사안은 사실관계에 따라 결론이 달라질 수 있습니다. [이용 안내 및 면책]({SITE}/disclaimer/)"]
    write("llms.txt", "\n".join(L) + "\n")

def build_feed(posts):
    def rfc(d):
        return datetime.datetime.strptime(d, "%Y-%m-%d").strftime("%a, %d %b %Y 09:00:00 +0900")
    items = "".join(f'''<item><title>{esc(p["title"])}</title><link>{SITE}/qa/{p["slug"]}/</link><guid>{SITE}/qa/{p["slug"]}/</guid><pubDate>{rfc(p["date"])}</pubDate><description>{esc(p["description"])}</description></item>
''' for p in posts[:30])
    write("feed.xml", f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{NAME} 세무 Q&amp;A</title><link>{SITE}/qa/</link><description>{PERSON}의 세무 Q&amp;A</description><language>ko</language>
{items}</channel></rss>
''')

def check_js():
    """빌드 끝에 자바스크립트 문법 검사(2026-12-06) — qa.js 주석 한 줄이 코드를 삼켜 Q&A 목록이 통째로 멈춘 채 올라간 일 재발 방지.
    루트의 *.js 파일과, 만들어진 페이지 안의 <script> 블록(같은 내용은 한 번만)을 node --check로 본다. node가 없으면 건너뛴다."""
    import shutil, subprocess, tempfile, hashlib, sys
    node = shutil.which("node")
    if not node:
        print("[JS 검사] node가 없어 건너뜀"); return
    bad = []
    def chk(path, label):
        r = subprocess.run([node, "--check", path], capture_output=True, text=True)
        if r.returncode: bad.append((label, (r.stderr or r.stdout).strip().splitlines()))
    for f in sorted(glob.glob(os.path.join(ROOT, "*.js"))): chk(f, os.path.basename(f))
    seen = {}
    for f in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        rel = os.path.relpath(f, ROOT)
        if rel.split(os.sep)[0] in ("_preview", "Claude outputs", "99. 백업", "_삭제대기", "node_modules"): continue
        for m in re.finditer(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", open(f, encoding="utf-8").read(), re.S):
            if "json" in m.group(1) or not m.group(2).strip(): continue
            h = hashlib.md5(m.group(2).encode()).hexdigest()
            if h not in seen: seen[h] = (rel, m.group(2))
    with tempfile.TemporaryDirectory() as td:
        for i, (h, (rel, code)) in enumerate(seen.items()):
            t = os.path.join(td, f"s{i}.js"); open(t, "w", encoding="utf-8").write(code); chk(t, rel + " 안 <script>")
    if bad:
        print("\n[JS 검사] 문법 오류 " + str(len(bad)) + "건 — 고치기 전에는 커밋·푸시하지 말 것")
        for label, msg in bad:
            where = (msg[0].rsplit(":", 1)[-1] + "번째 줄") if msg and msg[0].rsplit(":", 1)[-1].isdigit() else ""
            err = next((x for x in msg if "Error" in x), msg[-1] if msg else "")
            print(" -", label, where, "|", err)
        sys.exit(1)
    print(f"[JS 검사] 통과 (파일 {len(glob.glob(os.path.join(ROOT, '*.js')))}개 · 페이지 안 스크립트 {len(seen)}종)")

if __name__ == "__main__":
    posts = [parse(f) for f in glob.glob(os.path.join(ROOT, "content", "qa", "*.md"))]
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    for p in posts: build_post(p, posts)
    build_qa_index(posts); build_home_v2(posts)  # 홈 개편 적용(2026-10-14) — 이전 홈은 build_home()에 보관
    build_about(); build_location(); build_calc_index(); build_gift_calc(); build_fee_calc(); build_acq_calc(); build_4ins_calc(); build_free_calc(); build_claim_calc(); build_one_calc(); build_inh_calc(); build_cg_calc(); build_land_calc(); build_deadline_calc(); build_contact(); build_area(); build_disclaimer(); build_404(); build_videos(); build_search_index(posts); build_services(posts); build_fees(); build_privacy()
    build_sitemap(posts); build_feed(posts); build_llms(posts)
    print("built", len(posts), "posts")
    check_js()
