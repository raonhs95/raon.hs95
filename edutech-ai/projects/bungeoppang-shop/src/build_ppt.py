"""붕어빵 가게 미술 활동 수업용 PPT 만들기.
사용: python3 src/ppt_assets.py && python3 src/build_ppt.py
→ materials/붕어빵가게_미술활동.pptx (16:9, 10장, 전환 효과 + 그림 등장 애니메이션)
"""
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
IMG, PPT = ROOT / "assets/img", ROOT / "assets/ppt"
OUT = ROOT / "materials/붕어빵가게_미술활동.pptx"
FONT = "맑은 고딕"

NAVY, CREAM, GOLD = "22305A", "FFF3E0", "ECA840"
BROWN, RED, BEAN, WHITE = "5B3217", "E2503F", "8E2A32", "FFFFFF"
SKY, GREEN, PINK = "CFE6F7", "8CC56E", "F4A6B8"
TEAM = {"가": "E2503F", "나": "3E8ED0", "다": "4FA35B"}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def rgb(h):
    return RGBColor.from_string(h)


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = rgb(color)


def text(slide, s, x, y, w, h, size=40, color=BROWN, bold=True, align=PP_ALIGN.CENTER, name=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    for i, line in enumerate(s.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, FONT
        r.font.color.rgb = rgb(color)
        r._r.get_or_add_rPr().get_or_add_latin()  # noqa
        rpr = r._r.get_or_add_rPr()
        ea = rpr.find(qn("a:ea"))
        if ea is None:
            ea = etree.SubElement(rpr, qn("a:ea"))
        ea.set("typeface", FONT)
    if name:
        tb.name = name
    return tb


def box(slide, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, s=None, size=32, color=WHITE, lw=0):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(lw or 3)
    else:
        sp.line.fill.background()
    sp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = 0.18
    if s is not None:
        tf = sp.text_frame
        tf.word_wrap = True
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, Inches(0.05))
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, line in enumerate(s.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = line
            r.font.size, r.font.bold, r.font.name = Pt(size), True, FONT
            r.font.color.rgb = rgb(color)
            rpr = r._r.get_or_add_rPr()
            etree.SubElement(rpr, qn("a:ea")).set("typeface", FONT)
    return sp


def pic(slide, path, x, y, w=None, h=None, alt=""):
    p = slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                                 Inches(w) if w else None, Inches(h) if h else None)
    p._element.nvPicPr.cNvPr.set("descr", alt)
    return p


def group(slide, shapes):
    """여러 도형을 한 그룹으로 (애니메이션을 한 번에)."""
    g = slide.shapes.add_group_shape()
    for s in shapes:
        g._element.append(s._element)
    # 그룹 크기 다시 계산
    xs = [s.left for s in shapes]; ys = [s.top for s in shapes]
    xe = [s.left + s.width for s in shapes]; ye = [s.top + s.height for s in shapes]
    off = g._element.grpSpPr.get_or_add_xfrm()
    x0, y0, x1, y1 = min(xs), min(ys), max(xe), max(ye)
    for tag, vals in (("a:off", (x0, y0)), ("a:chOff", (x0, y0))):
        e = off.find(qn(tag))
        if e is None:
            e = etree.SubElement(off, qn(tag))
        e.set("x", str(x0)); e.set("y", str(y0))
    for tag in ("a:ext", "a:chExt"):
        e = off.find(qn(tag))
        if e is None:
            e = etree.SubElement(off, qn(tag))
        e.set("cx", str(x1 - x0)); e.set("cy", str(y1 - y0))
    # 순서: off, ext, chOff, chExt
    for tag in ("a:off", "a:ext", "a:chOff", "a:chExt"):
        e = off.find(qn(tag)); off.remove(e); off.append(e)
    return g


def snow(slide, n=40, seed=1, color=WHITE):
    import random
    random.seed(seed)
    for _ in range(n):
        r = random.uniform(0.06, 0.16)
        d = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(random.uniform(0, 13.2)), Inches(random.uniform(0, 7.4)), Inches(r), Inches(r))
        d.fill.solid(); d.fill.fore_color.rgb = rgb(color)
        d.fill.transparency = 0.3
        d.line.fill.background()
        d.shadow.inherit = False
        d.name = "snow"


# ---------- 애니메이션 (pptx timing XML 직접 작성) ----------
P = "http://schemas.openxmlformats.org/presentationml/2006/main"


class Anim:
    def __init__(self):
        self.id = 2
        self.clicks = []  # [(auto, [(spid, effect, delay)])]

    def nid(self):
        self.id += 1
        return self.id

    def add(self, items, auto=False, stagger=350):
        """items: [(shape, effect)] — 한 번 클릭(auto면 자동)에 차례로 등장."""
        self.clicks.append((auto, [(s.shape_id, e, i * stagger) for i, (s, e) in enumerate(items)]))

    def effect(self, spid, kind, delay, node):
        vis = f'''<p:set><p:cBhvr><p:cTn id="{self.nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'''

        def anim(attr, a, b, dur=500):
            return f'''<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{self.nid()}" dur="{dur}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="{a}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{b}"/></p:val></p:tav></p:tavLst></p:anim>'''

        def fade(dur=500):
            return f'''<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{self.nid()}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'''

        if kind == "fade":
            pid, sub, body = 10, 0, vis + fade()
        elif kind == "fly":  # 아래에서 날아오기
            pid, sub, body = 2, 4, vis + anim("ppt_x", "#ppt_x", "#ppt_x") + anim("ppt_y", "1+#ppt_h/2", "#ppt_y")
        elif kind == "flyleft":  # 왼쪽에서
            pid, sub, body = 2, 8, vis + anim("ppt_x", "0-#ppt_w/2", "#ppt_x") + anim("ppt_y", "#ppt_y", "#ppt_y")
        elif kind == "flytop":  # 위에서
            pid, sub, body = 2, 1, vis + anim("ppt_x", "#ppt_x", "#ppt_x") + anim("ppt_y", "0-#ppt_h/2", "#ppt_y")
        elif kind == "zoom":  # 확대
            pid, sub, body = 53, 16, vis + anim("ppt_w", "0", "#ppt_w") + anim("ppt_h", "0", "#ppt_h") + fade()
        elif kind == "wipe":  # 위에서 닦아 내기
            pid, sub, body = 22, 1, vis + f'''<p:animEffect transition="in" filter="wipe(up)"><p:cBhvr><p:cTn id="{self.nid()}" dur="700"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'''
        else:
            raise ValueError(kind)
        cid = self.nid()
        return (f'''<p:par><p:cTn id="{cid}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" nodeType="{node}">'''
                f'''<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>''')

    def xml(self):
        out = []
        for ci, (auto, items) in enumerate(self.clicks):
            outer = self.nid()
            inner = self.nid()
            effs = "".join(self.effect(spid, e, d, ("afterEffect" if auto else "clickEffect") if i == 0 else "withEffect")
                           for i, (spid, e, d) in enumerate(items))
            cond = '<p:cond delay="indefinite"/>' + ('<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if auto and ci == 0 else "")
            if auto and ci > 0:
                cond = '<p:cond delay="0"/>'
            out.append(f'''<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst>{cond}</p:stCondLst><p:childTnLst><p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{effs}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>''')
        return (f'''<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'''
                f'''<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(out)}</p:childTnLst></p:cTn>'''
                f'''<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'''
                f'''<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'''
                f'''</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>''')


def finish(slide, anim, trans, notes):
    el = slide._element
    t = etree.fromstring(f'<p:transition xmlns:p="{P}" spd="med">{trans}</p:transition>')
    # 순서: cSld, clrMapOvr, transition, timing
    el.append(t)
    if anim and anim.clicks:
        el.append(etree.fromstring(anim.xml()))
    slide.notes_slide.notes_text_frame.text = notes


def title(slide, s, color=BROWN, y=0.35, size=44):
    return text(slide, s, 0.6, y, 12.13, 1.0, size=size, color=color)


fade = '<p:fade/>'
push = '<p:push dir="u"/>'
wipe = '<p:wipe dir="r"/>'
zoom = '<p:zoom/>'
cover = '<p:cover dir="l"/>'

# ========== 1. 표지 ==========
s = prs.slides.add_slide(BLANK); bg(s, NAVY); snow(s, 45, 1)
a = Anim()
g = pic(s, PPT / "fish-steam.gif", 0.9, 0.55, w=5.2, alt="김이 모락모락 나는 붕어빵")
st = pic(s, PPT / "stall-color.png", 8.9, 1.0, h=5.6, alt="붕어빵 포장마차")
t1 = text(s, "우리 반", 0.6, 4.95, 8.0, 0.7, 34, GOLD)
t2 = text(s, "붕어빵 가게를 열어요!", 0.6, 5.65, 8.0, 1.2, 54, WHITE)
a.add([(g, "zoom"), (st, "flyleft"), (t1, "fade"), (t2, "fly")], auto=True, stagger=500)
finish(s, a, fade, "오늘은 우리 반에 붕어빵 가게를 열 거예요. 붕어빵에서 김이 모락모락 나네요! 겨울에 따끈한 붕어빵 먹어 본 사람? 오늘부터 우리가 직접 가게를 꾸며서 사장님도 되고 손님도 되어 볼 거예요.")

# ========== 2. 붕어빵 먹어 봤나요? ==========
s = prs.slides.add_slide(BLANK); bg(s, CREAM)
a = Anim()
title(s, "붕어빵 먹어 봤나요?")
h = pic(s, PPT / "fish-half-color.png", 0.6, 1.7, w=6.2, alt="반으로 가른 붕어빵")
items = [("filling-redbean", "팥", BEAN), ("filling-cream", "슈크림", "E0A21C"), ("filling-potato", "고구마", "A44A8C"), ("filling-cheese", "치즈", "D98A00")]
cards = []
for i, (f, nm, c) in enumerate(items):
    cx, cy = 7.3 + (i % 2) * 2.95, 1.6 + (i // 2) * 2.85
    ring = box(s, cx, cy, 2.6, 2.6, WHITE, MSO_SHAPE.OVAL, line=c, lw=6)
    im = pic(s, PPT / f"{f}-color.png", cx + 0.55, cy + 0.35, h=1.35, alt=nm)
    im.left = Inches(cx + 1.3) - im.width // 2
    lb = text(s, nm, cx, cy + 1.75, 2.6, 0.6, 30, c)
    cards.append(group(s, [ring, im, lb]))
q = text(s, "무슨 맛이 좋아요?", 0.6, 6.45, 6.2, 0.7, 30, RED)
a.add([(h, "zoom")], auto=True)
a.add([(c, "zoom") for c in cards], stagger=450)
a.add([(q, "fade")])
finish(s, a, push, "(붕어빵을 반으로 가른 그림을 보여 주며) 붕어빵을 반으로 가르면 안에 무엇이 들어 있나요? 맞아요, 까만 팥이 들어 있어요. [클릭] 팥 말고도 슈크림, 고구마, 치즈가 들어간 붕어빵도 있어요. [클릭] 여러분은 무슨 맛이 제일 좋아요? 손을 들어 볼까요?")

# ========== 3. 가게에는 무엇이 있을까? ==========
s = prs.slides.add_slide(BLANK); bg(s, SKY); snow(s, 25, 3)
a = Anim()
title(s, "붕어빵 가게에는 무엇이 있을까?")
st = pic(s, PPT / "stall-color.png", 5.0, 1.45, h=5.8, alt="붕어빵 포장마차")
st.left = Inches(6.667) - st.width // 2


def item_card(x, y, label, draw):
    c = box(s, x, y, 2.9, 1.75, WHITE)
    parts = draw(x, y)
    lb = text(s, label, x, y + 1.12, 2.9, 0.55, 26, BROWN)
    return group(s, [c] + parts + [lb])


def d_sign(x, y):
    b = box(s, x + 0.25, y + 0.15, 2.4, 0.85, "7A4A24", s="(  ) 붕어빵 가게", size=17)
    return [b]


def d_awning(x, y):
    out = []
    for k in range(6):
        out.append(box(s, x + 0.25 + k * 0.4, y + 0.2, 0.4, 0.7, RED if k % 2 == 0 else "FFE7C2", MSO_SHAPE.FLOWCHART_DELAY if False else MSO_SHAPE.RECTANGLE))
    return out


def d_menu(x, y):
    b = box(s, x + 0.55, y + 0.12, 1.8, 0.92, "FFE7C2", line=BROWN, lw=2)
    ims = []
    for k, f in enumerate(["redbean", "cream", "potato", "cheese"]):
        ims.append(pic(s, PPT / f"filling-{f}-color.png", x + 0.62 + k * 0.43, y + 0.38, w=0.38))
    return [b] + ims


def d_mold(x, y):
    b = box(s, x + 0.3, y + 0.12, 2.3, 0.95, "3B3B3B")
    c1 = pic(s, IMG / "cavity.png", x + 0.38, y + 0.22, w=1.05)
    c2 = pic(s, IMG / "cavity.png", x + 1.47, y + 0.22, w=1.05)
    for c in (c1, c2):
        c.left = c.left  # 그대로
    return [b, c1, c2]


def d_bag(x, y):
    b = box(s, x + 0.95, y + 0.45, 1.0, 0.62, "D9B07A", MSO_SHAPE.ROUNDED_RECTANGLE)
    f = pic(s, PPT / "fish-color.png", x + 1.05, y + 0.18, w=0.85)
    return [f, b]


def d_coin(x, y):
    out = []
    for k in range(2):
        c = box(s, x + 0.75 + k * 0.75, y + 0.15, 0.85, 0.85, GOLD, MSO_SHAPE.OVAL, line="B97A12", lw=3)
        out.append(c)
        out.append(pic(s, PPT / "fish-color.png", x + 0.87 + k * 0.75, y + 0.38, w=0.6))
    return out


L, R = 0.55, 9.88
cards = [item_card(L, 1.55, "간판", d_sign), item_card(R, 1.55, "처마", d_awning),
         item_card(L, 3.55, "메뉴판", d_menu), item_card(R, 3.55, "붕어빵 틀", d_mold),
         item_card(L, 5.55, "봉투", d_bag), item_card(R, 5.55, "동전", d_coin)]
a.add([(st, "zoom")], auto=True)
for i, c in enumerate(cards):
    a.add([(c, "flyleft" if i % 2 == 0 else "fly")])
finish(s, a, wipe, "붕어빵 가게에 가 보면 무엇이 있을까요? 아이들 대답을 먼저 들어 본 뒤 하나씩 클릭합니다. [클릭] 가게 이름이 적힌 간판, [클릭] 줄무늬 지붕 처마, [클릭] 무슨 맛이 있는지 알려 주는 메뉴판, [클릭] 붕어빵을 굽는 붕어빵 틀, [클릭] 붕어빵을 담아 주는 봉투, [클릭] 붕어빵을 살 때 내는 동전이 있어요. 오늘 이걸 우리가 다 만들 거예요!")

# ========== 4. 오늘 우리가 만들 것 ==========
s = prs.slides.add_slide(BLANK); bg(s, CREAM)
a = Anim()
title(s, "오늘 우리가 만들 것")
lp = box(s, 0.6, 1.5, 7.1, 5.6, WHITE)
lt = text(s, "모두 하나씩", 0.6, 1.62, 7.1, 0.7, 32, RED)
mine = [("처마", None), ("붕어빵", "fish-color"), ("봉투", None), ("모자 띠", None), ("손님 카드", "customer-color"), ("동전", None)]
chips = []
for i, (nm, im) in enumerate(mine):
    cx, cy = 0.9 + (i % 3) * 2.2, 2.45 + (i // 3) * 2.3
    b = box(s, cx, cy, 2.0, 2.05, "FFE7C2")
    parts = [b]
    if nm == "처마":
        for k in range(4):
            parts.append(box(s, cx + 0.3 + k * 0.35, cy + 0.25, 0.35, 0.95, RED if k % 2 == 0 else WHITE, MSO_SHAPE.RECTANGLE))
    elif nm == "봉투":
        parts.append(box(s, cx + 0.5, cy + 0.2, 1.0, 1.1, "D9B07A"))
        parts.append(pic(s, PPT / "fish-color.png", cx + 0.55, cy + 0.32, w=0.9))
    elif nm == "모자 띠":
        parts.append(box(s, cx + 0.2, cy + 0.5, 1.6, 0.5, GOLD, line=BROWN, lw=2))
        parts.append(pic(s, PPT / "fish-color.png", cx + 0.75, cy + 0.52, w=0.5))
    elif nm == "동전":
        for k in range(4):
            parts.append(box(s, cx + 0.18 + (k % 2) * 0.88, cy + 0.12 + (k // 2) * 0.62, 0.72, 0.58, GOLD, MSO_SHAPE.OVAL, line="B97A12", lw=2))
    else:
        p_ = pic(s, PPT / f"{im}.png", cx, cy + 0.15, h=1.15)
        p_.left = Inches(cx + 1.0) - p_.width // 2
        parts.append(p_)
    parts.append(text(s, nm, cx, cy + 1.38, 2.0, 0.55, 24, BROWN))
    chips.append(group(s, parts))
rt = text(s, "팀이 함께", 8.0, 1.5, 4.73, 0.7, 32, "3E8ED0")
teams = [("가", "간판"), ("나", "메뉴판 · 속 재료"), ("다", "붕어빵 틀")]
tcards = []
for i, (t, nm) in enumerate(teams):
    y = 2.35 + i * 1.6
    c = box(s, 8.0, y, 4.73, 1.4, TEAM[t])
    badge = box(s, 8.18, y + 0.2, 1.0, 1.0, WHITE, MSO_SHAPE.OVAL, s=f"{t}", size=36, color=TEAM[t])
    lb = text(s, nm, 9.3, y, 3.3, 1.4, 28, WHITE)
    tcards.append(group(s, [c, badge, lb]))
a.add([(lp, "fade"), (lt, "fade")] + [(c, "zoom") for c in chips], stagger=250)
a.add([(rt, "fade")] + [(c, "flyleft") for c in tcards], stagger=350)
finish(s, a, push, "[클릭] 모두가 하나씩 만드는 것이에요. 가게 지붕 처마 한 칸, 내 붕어빵, 봉투, 가게 모자 띠, 손님 카드, 동전 4개. [클릭] 팀이 함께 만드는 것도 있어요. 가팀은 간판 글자를, 나팀은 메뉴판과 속 재료 카드를, 다팀은 붕어빵 틀을 꾸며요. (오늘 꾸밀 것만 골라 이야기하고, 나머지는 다음 날로 나눠도 됩니다.)")

# ========== 5. 붕어빵 만들기 1-2-3-4 ==========
s = prs.slides.add_slide(BLANK); bg(s, "FFE9C7")
a = Anim()
title(s, "붕어빵 만들기")
steps = []
labels = ["색칠해요", "오려요", "앞 · 뒤 붙여요", "속 재료 쏙!"]
for i in range(4):
    x = 0.55 + i * 3.1
    card = box(s, x, 1.6, 2.85, 4.6, WHITE)
    parts = [card]
    if i == 0:
        p_ = pic(s, IMG / "fish.png", x + 0.2, 2.75, w=2.45)
        cray = box(s, x + 1.7, 3.95, 1.0, 0.28, "3E8ED0", MSO_SHAPE.PENTAGON)
        cray.rotation = -35
        parts += [p_, cray]
    elif i == 1:
        p_ = pic(s, PPT / "fish-color.png", x + 0.2, 2.75, w=2.45)
        cut = box(s, x + 0.12, 2.6, 2.6, 1.95, None, MSO_SHAPE.ROUNDED_RECTANGLE, line=BROWN, lw=2.5)
        cut.line.dash_style = 4  # dash
        parts += [p_, cut]
    elif i == 2:
        back = pic(s, PPT / "fish-color.png", x + 0.38, 2.6, w=2.3)
        front = pic(s, PPT / "fish-color.png", x + 0.15, 2.95, w=2.3)
        mouth = box(s, x + 0.0, 3.3, 0.75, 0.75, None, MSO_SHAPE.OVAL, line=RED, lw=4)
        parts += [back, front, mouth]
    else:
        p_ = pic(s, PPT / "fish-color.png", x + 0.5, 2.95, w=2.25)
        card2 = pic(s, PPT / "filling-redbean-color.png", x + 0.15, 2.45, w=0.8)
        arr = box(s, x + 0.25, 3.3, 0.55, 0.5, RED, MSO_SHAPE.DOWN_ARROW)
        parts += [p_, card2, arr]
    lb = text(s, labels[i], x, 4.85, 2.85, 0.8, 30, BROWN)
    parts += [lb]
    g_ = group(s, parts)
    num = box(s, x + 0.95, 1.2, 0.95, 0.95, RED, MSO_SHAPE.OVAL, s=str(i + 1), size=36)
    steps.append((g_, num))
tip = text(s, "입은 열어 두어요!", 3.65, 6.4, 6.0, 0.7, 30, RED)
for g_, n in steps:
    a.add([(g_, "fly"), (n, "zoom")], stagger=300)
a.add([(tip, "zoom")])
finish(s, a, cover, "붕어빵은 이렇게 만들어요. [클릭] 하나, 붕어빵 그림을 내 마음대로 예쁘게 색칠해요. 앞과 뒤 두 장 다 칠해요. [클릭] 둘, 까만 선을 따라 가위로 오려요. 크게 오리면 틀에 안 들어가요. [클릭] 셋, 그림이 바깥으로 오게 앞과 뒤를 겹쳐서 붙여요. [클릭] 넷, 이때 입은 붙이지 말고 열어 두어요! 열린 입으로 속 재료 카드를 쏙 넣으면 진짜 붕어빵처럼 속이 생겨요. (풀 대신 교사가 스테이플러로 3~4번 집어 주면 빠릅니다.)")

# ========== 6. 틀에 넣고 구워요 ==========
s = prs.slides.add_slide(BLANK); bg(s, NAVY); snow(s, 25, 6)
a = Anim()
title(s, "틀에 넣고 뚜껑 덮어 구워요", WHITE)
tray = box(s, 1.2, 3.85, 7.0, 3.1, "3B3B3B", line="1A1A1A", lw=3)
c1 = pic(s, IMG / "cavity.png", 1.45, 4.05, w=3.2)
c2 = pic(s, IMG / "cavity.png", 4.75, 4.05, w=3.2)
for c in (c1, c2):
    c.top = Inches(4.05)
tray_g = group(s, [tray, c1, c2])
f1 = pic(s, PPT / "fish-color.png", 1.75, 4.32, w=2.6, alt="붕어빵")
f2 = pic(s, PPT / "fish-color.png", 5.05, 4.32, w=2.6, alt="붕어빵")
lid = box(s, 1.2, 0.75 + 0.6, 7.0, 3.1, "565656", line="1A1A1A", lw=3)
lid.top = Inches(3.85)
lid_h = box(s, 8.2, 5.1, 1.2, 0.5, "7A4A24", MSO_SHAPE.ROUNDED_RECTANGLE)
fold = text(s, "접어서 덮어요", 1.2, 1.95, 7.0, 0.8, 30, GOLD)
steam = pic(s, PPT / "fish-steam.gif", 9.35, 1.6, w=3.4, alt="김 나는 붕어빵")
chik = text(s, "치익~\n다 구웠다!", 9.2, 5.6, 3.7, 1.4, 34, GOLD)
a.add([(tray_g, "fade"), (lid_h, "fade")], auto=True)
a.add([(f1, "flytop"), (f2, "flytop")], stagger=400)
a.add([(fold, "fade"), (lid, "wipe")], stagger=300)
a.add([(steam, "zoom"), (chik, "zoom")], stagger=400)
finish(s, a, fade, "다팀이 꾸민 붕어빵 틀이에요. 칸이 2개 있지요? [클릭] 오린 붕어빵을 칸에 쏙 넣어요. [클릭] 위쪽 뚜껑을 가운데 점선에서 접어서 덮어요. 하나, 둘, 셋 세고… [클릭] 치익~ 다 구웠다! 뚜껑을 열면 따끈한 붕어빵 완성! 굽는 사람 역할은 이렇게 굽는 흉내를 내고 봉투 담당 친구에게 건네요.")

# ========== 7. 가위 안전 약속 ==========
s = prs.slides.add_slide(BLANK); bg(s, "FDE3E0")
a = Anim()
title(s, "가위 약속", RED)
rules = [("앉아서\n오려요", "의자"), ("날은\n아래로", "아래"), ("건넬 땐\n손잡이를\n친구 쪽으로", "손잡이"), ("다 쓰면\n제자리에", "제자리")]
rc = []
for i, (r, _) in enumerate(rules):
    x = 0.6 + i * 3.1
    c = box(s, x, 1.75, 2.85, 4.2, WHITE)
    ok = box(s, x + 0.72, 2.05, 1.4, 1.4, None, MSO_SHAPE.OVAL, line=GREEN, lw=12)
    lb = text(s, r, x + 0.1, 3.65, 2.65, 2.1, 30, BROWN)
    rc.append(group(s, [c, ok, lb]))
promise = text(s, "약속!", 4.67, 6.25, 4.0, 0.9, 40, RED)
for c in rc:
    a.add([(c, "zoom")])
a.add([(promise, "zoom")])
finish(s, a, zoom, "가위는 우리를 도와주지만 조심해야 해요. [클릭] 첫째, 가위질은 꼭 의자에 앉아서 해요. [클릭] 둘째, 가위를 들고 다닐 땐 뾰족한 날을 아래로. [클릭] 셋째, 친구에게 건넬 땐 손잡이가 친구 쪽으로 가게 해요. [클릭] 넷째, 다 쓰면 제자리에 놓아요. [클릭] 다 같이 손가락 걸고 약속! (가위질이 어려운 아이는 교사가 네모로 크게 잘라 줍니다.)")

# ========== 8. 가게 놀이 역할과 말 ==========
s = prs.slides.add_slide(BLANK); bg(s, CREAM)
a = Anim()
title(s, "가게 놀이를 해요", y=0.25)
roles = [("baker", "굽는 사람", "× 2"), ("packer", "포장", ""), ("cashier", "계산", ""), ("promoter", "홍보", ""), ("customer", "손님", "")]
rg = []
for i, (f, nm, n) in enumerate(roles):
    x = 0.45 + i * 2.55
    col = "3E8ED0" if f == "customer" else GOLD
    c = box(s, x, 1.25, 2.35, 3.35, WHITE, line=col, lw=4)
    im = pic(s, PPT / f"{f}-color.png", x, 1.38, h=2.4, alt=nm)
    im.left = Inches(x + 1.175) - im.width // 2
    lb = text(s, nm + (" " + n if n else ""), x, 3.85, 2.35, 0.6, 24, BROWN)
    rg.append(group(s, [c, im, lb]))
talk = [("어서 오세요!", GOLD, BROWN), ("무슨 맛 드릴까요?", GOLD, BROWN), ("동전 2개예요", GOLD, BROWN), ("감사합니다!", "3E8ED0", WHITE)]
bubbles = []
for i, (t_, fc, tc) in enumerate(talk):
    x = 0.45 + i * 3.17
    b = box(s, x, 4.95, 2.95, 1.55, fc, MSO_SHAPE.ROUNDED_RECTANGULAR_CALLOUT, s=t_, size=26, color=tc)
    b.adjustments[0] = -0.2
    b.adjustments[1] = 0.62
    bubbles.append(b)
a.add([(g_, "fly") for g_ in rg], auto=True, stagger=250)
for b in bubbles:
    a.add([(b, "zoom")])
finish(s, a, push, "가게에는 굽는 사람 2명, 봉투에 담는 포장 1명, 동전을 받는 계산 1명, '붕어빵 사세요~' 외치는 홍보 1명이 있어요. 나머지 친구들은 손님이에요. 팀마다 한 번씩 가게를 맡아요. 가게 사람은 이렇게 말해요. [클릭] 어서 오세요! [클릭] 무슨 맛 드릴까요? [클릭] 동전 2개예요. [클릭] 손님은 붕어빵을 받으면? 감사합니다! 다 같이 따라 말해 볼까요?")

# ========== 9. 동전 약속 ==========
s = prs.slides.add_slide(BLANK); bg(s, "FFF7D6")
a = Anim()
title(s, "붕어빵 1개 = 동전 2개")


def coin(x, y, d=1.5):
    c = box(s, x, y, d, d, GOLD, MSO_SHAPE.OVAL, line="B97A12", lw=5)
    f = pic(s, PPT / "fish-color.png", x + d * 0.15, y + d * 0.28, w=d * 0.7)
    return group(s, [c, f])


bf = pic(s, PPT / "fish-color.png", 0.9, 1.75, w=3.6, alt="붕어빵 1개")
eq = text(s, "=", 4.7, 2.0, 1.0, 1.6, 90, BROWN)
k1, k2 = coin(6.0, 1.9, 1.9), coin(8.15, 1.9, 1.9)
c2lbl = text(s, "1개", 0.9, 4.0, 3.6, 0.7, 36, BROWN)
c2lbl2 = text(s, "2개", 6.0, 4.0, 4.05, 0.7, 36, BROWN)
my = box(s, 0.9, 5.05, 11.5, 1.85, WHITE)
mylb = text(s, "내 동전 4개", 1.1, 5.05, 3.2, 1.85, 32, BROWN)
mc = [coin(4.3 + i * 1.15, 5.4, 1.1) for i in range(4)]
arr = box(s, 8.95, 5.6, 0.9, 0.75, RED, MSO_SHAPE.RIGHT_ARROW)
mf = [pic(s, PPT / "fish-color.png", 9.95 + i * 1.2, 5.55, w=1.15) for i in range(2)]
a.add([(bf, "zoom"), (c2lbl, "fade")], auto=True)
a.add([(eq, "fade"), (k1, "zoom"), (k2, "zoom"), (c2lbl2, "fade")], stagger=400)
a.add([(my, "fade"), (mylb, "fade")] + [(c, "fly") for c in mc], stagger=200)
a.add([(arr, "flyleft")] + [(f, "zoom") for f in mf], stagger=350)
finish(s, a, wipe, "붕어빵 1개를 사려면 동전이 몇 개 필요할까요? [클릭] 동전 2개! 하나, 둘. [클릭] 내 동전은 4개예요. 같이 세어 볼까요? 하나, 둘, 셋, 넷. [클릭] 동전 4개로 붕어빵을 몇 개 살 수 있을까요? 2개를 내고 1개, 또 2개를 내고 1개, 모두 2개예요. 손님 차례가 2번이니 한 번에 하나씩 사요.")

# ========== 10. 마무리 ==========
s = prs.slides.add_slide(BLANK); bg(s, NAVY); snow(s, 45, 10)
a = Anim()
sw = pic(s, PPT / "fish-swim.gif", 1.2, 0.6, w=5.6, alt="헤엄치는 붕어빵")
st = pic(s, PPT / "stall-color.png", 8.3, 0.6, h=5.0, alt="붕어빵 가게")
t1 = text(s, "붕어빵 가게 개업!", 0.6, 5.95, 12.13, 1.1, 54, GOLD)
t2 = text(s, "어서 오세요~", 8.0, 5.85, 4.8, 0.0, 30, WHITE)
s.shapes._spTree.remove(t2._element)
a.add([(sw, "zoom"), (st, "flyleft"), (t1, "fly")], auto=True, stagger=500)
finish(s, a, zoom, "우리가 만든 간판을 걸고, 처마를 붙이고, 모자 띠를 쓰면… 우리 반 붕어빵 가게 개업! 다 같이 박수! 첫 번째 가게는 가팀이에요. 가팀은 역할 카드를 목에 걸고, 나팀·다팀은 손님 카드와 동전 4개를 챙겨요. 판이 끝날 때마다 팔린 붕어빵은 가게로 돌려놓고 다음 팀이 가게를 맡아요.")

prs.save(OUT)
print("saved", OUT)
