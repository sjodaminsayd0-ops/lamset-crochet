import pathlib, html, json, urllib.parse
OUT = pathlib.Path('.')
NAV = [("index.html","الرئيسية"),("start.html","ابدئي من هنا"),("stitches.html","الغرز الأساسية"),
       ("stitch-library.html","غرز الكروشيه"),("projects.html","مشاريع صغيرة"),("mistakes.html","أخطاء شائعة"),
       ("gallery.html","معرض شغلكم"),("shop.html","المتجر"),("credits.html","المصادر")]
TITLES = {
 "index.html": ("لمسة كروشيه | تعلّمي الكروشيه من الصفر", "قناة لمسة كروشيه على يوتيوب، وموقع تعليمي عربي للكروشيه: أحدث الفيديوهات، الغرز الأساسية بخطوات مصورة، مشاريع صغيرة، وأخطاء شائعة."),
 "start.html": ("ابدئي من هنا | الأدوات والإمساك بالسنارة", "كل اللي تحتاجيه للبداية: السنارة والخيط والمقص، وإزاي تمسكي السنارة والخيط، وأول عقدة."),
 "stitches.html": ("الغرز الأساسية | السلسلة وغرزة الحشو", "شرح السلسلة وغرزة الحشو والنصف عمود والعمود بخطوات واضحة وصور حقيقية."),
 "projects.html": ("مشاريع صغيرة للمبتدئين | لمسة كروشيه", "ثلاثة مشاريع صغيرة تخلصيها في ساعة: ممسحة مطبخ، كوستر دائري، ومربع جدتي."),
 "mistakes.html": ("أخطاء شائعة وحلولها | لمسة كروشيه", "أشهر أخطاء المبتدئين في الكروشيه وإزاي تتجنبيها."),
 "credits.html": ("المصادر وحقوق الصور | لمسة كروشيه", "مصادر الصور وتراخيصها."),
 "stitch-library.html": ("غرز الكروشيه | لمسة كروشيه", "مكتبة غرز الكروشيه بالعربي والإنجليزي، من الأسهل للأصعب، بخطوات مصوّرة وصور حقيقية."),
 "gallery.html": ("معرض شغلكم | لمسة كروشيه", "معرض لأعمال الكروشيه، وطريقة إرسال شغلك للمشاركة."),
 "shop.html": ("المتجر | لمسة كروشيه", "أدوات كروشيه وشغل جاهز وباترونات. الطلب على واتساب، من غير دفع أونلاين."),
}

VIDEO_START='<!--VIDEOS:START-->'
VIDEO_END='<!--VIDEOS:END-->'
MONTHS=['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
def ar_num(n):
    return str(n).translate(str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩'))
def ar_date(iso):
    try:
        y,m,d = iso[:10].split('-')
        return f"{ar_num(int(d))} {MONTHS[int(m)-1]} {ar_num(y)}"
    except Exception:
        return ''
def video_block(videos):
    if not videos:
        return ('<p>لسه مفيش فيديوهات متسجلة هنا. '
                '<a href="https://www.youtube.com/@lamset.crochet" rel="noopener">شوفي القناة على يوتيوب</a>.</p>')
    out=['<div class="videos">']
    for v in videos:
        vid=html.escape(v.get('id',''))
        title=html.escape(v.get('title',''))
        url=f"https://www.youtube.com/watch?v={vid}"
        out.append(
 '<article class="video-card">'
 f'<a class="thumb" href="{url}" rel="noopener">'
 f'<img src="https://i.ytimg.com/vi/{vid}/hq720.jpg" alt="{title}" width="480" height="270" loading="lazy">'
 '<span class="play" aria-hidden="true">▶</span></a>'
 f'<h3><a href="{url}" rel="noopener">{title}</a></h3>'
 f'<p class="meta">{ar_date(v.get("published",""))}</p>'
 '</article>')
    out.append('</div>')
    return '\n'.join(out)
def load_videos():
    f=pathlib.Path('videos.json')
    if not f.exists(): return []
    try:
        return json.loads(f.read_text(encoding='utf-8')).get('videos',[])
    except Exception:
        return []


GALLERY_START='<!--GALLERY:START-->'
GALLERY_END='<!--GALLERY:END-->'
STITCH_START='<!--STITCHES:START-->'
STITCH_END='<!--STITCHES:END-->'
LEVELS={1:'البداية',2:'الغرز الأساسية',3:'غرز أطول',4:'غرز ملمسية ومتقدمة'}
def load_json(path, key, default):
    f=pathlib.Path(path)
    if not f.exists(): return default
    try: return json.loads(f.read_text(encoding='utf-8')).get(key, default)
    except Exception: return default
def stitch_card(s):
    i=s.get('image') or {}
    credit=(f'الصورة: {html.escape(i.get("credit",""))} — '
            f'<a href="{html.escape(i.get("licence_url",""))}" rel="nofollow">{html.escape(i.get("licence",""))}</a> — '
            f'<a href="{html.escape(i.get("source",""))}" rel="nofollow">المصدر على ويكيميديا كومنز</a>')
    steps=''.join(f'<li>{html.escape(x)}</li>' for x in s.get('steps',[]))
    ar=html.escape(s.get('ar','')); en=html.escape(s.get('en',''))
    return (f'<article class="stitch" id="s-{html.escape(s.get("id",""))}" data-search="{ar} {en}">'
      f'<figure><img src="{html.escape(i.get("file",""))}" alt="{ar} — {en}" loading="lazy">'
      f'<figcaption>{credit}</figcaption></figure>'
      f'<div class="stitch-body"><h3>{ar} <span class="pill">{en}</span></h3>'
      f'<p class="meta">المستوى: {LEVELS.get(s.get("level"),"")}</p>'
      f'<p><strong>بتستخدم في:</strong> {html.escape(s.get("uses",""))}</p>'
      f'<ol class="steps">{steps}</ol></div></article>')
def gallery_block(items):
    if not items:
        return ''
    out=['<div class="gallery-grid">']
    for it in items:
        cap=html.escape(it.get('caption',''))
        who=html.escape(it.get('by',''))
        out.append('<figure class="gallery-item">'
          f'<img src="{html.escape(it.get("image",""))}" alt="{cap}" loading="lazy">'
          f'<figcaption>{cap}' + (f'<br><span class="meta">— {who}</span>' if who else '') + '</figcaption></figure>')
    out.append('</div>')
    return '\n'.join(out)
def stitch_block(stitches):
    if not stitches:
        return '<p>لسه مفيش غرز منشورة. أول دفعة بتوصل قريب.</p>'
    out=[]
    for lvl in sorted(LEVELS):
        group=[s for s in stitches if s.get('level')==lvl]
        if not group: continue
        out.append(f'<h2 id="level-{lvl}">{LEVELS[lvl]}</h2>')
        out.append('<div class="stitch-list">')
        out.extend(stitch_card(s) for s in group)
        out.append('</div>')
    return '\n'.join(out)

SHOP_START='<!--SHOP:START-->'
SHOP_END='<!--SHOP:END-->'
def load_shop():
    f=pathlib.Path('shop.json')
    if not f.exists(): return {}
    try: return json.loads(f.read_text(encoding='utf-8'))
    except Exception: return {}
def wa_link(shop, text):
    num=str(shop.get('whatsapp','')).strip()
    return f"https://wa.me/{num}?text={urllib.parse.quote(text, safe='')}"
def money(shop, price):
    if isinstance(price,(int,float)):
        return f"{ar_num(int(price))} {shop.get('currency','')}".strip()
    return str(price or '').strip()
def product_card(shop, p):
    name=html.escape(p.get('name',''))
    desc=html.escape(p.get('description',''))
    label='<p class="stock-note">صورة توضيحية — بنجيبها بالطلب</p>'
    href=html.escape(wa_link(shop, shop.get('order_message','{name}').format(name=p.get('name',''))))
    img=p.get('image')
    if img:
        shot=(f'<div class="shot"><img src="{html.escape(img)}" alt="{name}" loading="lazy" '
              f'referrerpolicy="no-referrer"></div>')
    else:
        shot='<div class="shot placeholder" aria-hidden="true">✿</div>'
    price=money(shop, p.get('price'))
    price_html=(f'<p class="price">السعر: {html.escape(price)}</p>' if price
                else '<p class="price">السعر على واتساب</p>')
    available=p.get('available',True)
    flag='' if available else '<p class="flag">مش متاح دلوقتي</p>'
    cls='product' if available else 'product out'
    return (f'<article class="{cls}">{shot}'
            f'<div class="body"><h3>{name}</h3>{label}{flag}'
            f'<p class="desc">{desc}</p>{price_html}'
            f'<a class="cta wa" href="{href}" rel="noopener">اطلب على واتساب</a>'
            '</div></article>')
def shop_block(shop):
    cats=shop.get('categories') or []
    prods=shop.get('products') or []
    if not cats:
        return '<p>المتجر بيتجهز، وكل حاجة هتظهر هنا أول ما تبقى جاهزة.</p>'
    out=[]
    for c in cats:
        cid=html.escape(c.get('id','')); cname=html.escape(c.get('name',''))
        items=[p for p in prods if p.get('category')==c.get('id')]
        out.append(f'<section class="shop-section" id="{cid}">')
        out.append(f'<h2>{cname}</h2>')
        if c.get('lede'):
            out.append(f'<p class="lede">{html.escape(c["lede"])}</p>')
        if c.get('note'):
            out.append(f'<p class="note">{html.escape(c["note"])}</p>')
        if items:
            out.append('<div class="shop-grid">')
            out.extend(product_card(shop, p) for p in items)
            out.append('</div>')
        else:
            ask=html.escape(wa_link(shop, shop.get('ask_message','{category}').format(category=c.get('name',''))))
            out.append('<div class="shop-empty">'
                       f'<p><strong>لسه مفيش حاجة معروضة في {cname}.</strong></p>'
                       + (f'<p>{html.escape(c["empty"])}</p>' if c.get('empty') else '')
                       + f'<p><a class="cta wa" href="{ask}" rel="noopener">كلميني على واتساب</a></p>'
                       '</div>')
        out.append('</section>')
    return '\n'.join(out)

CRED_START='<!--SHOP-CREDITS:START-->'
CRED_END='<!--SHOP-CREDITS:END-->'
def shop_credits_block(shop):
    prods=shop.get('products') or []
    if not prods:
        return '<p>لسه مفيش صور في المتجر.</p>'
    rows=[]
    for p in prods:
        name=html.escape(p.get('name',''))
        author=html.escape(p.get('author','') or 'غير معروف')
        lic=html.escape(p.get('licence',''))
        lic_url=p.get('licence_url') or ''
        src=p.get('source_url') or ''
        lic_html=(f'<a href="{html.escape(lic_url)}" rel="nofollow">{lic}</a>' if lic_url else lic)
        src_html=(f'<a href="{html.escape(src)}" rel="nofollow">{html.escape(p.get("source","المصدر"))}</a>'
                  if src else html.escape(p.get('source','')))
        rows.append(f'<tr><td>{name}</td><td>{author}</td><td>{lic_html}</td><td>{src_html}</td></tr>')
    return ('<p class="meta">كل صورة في المتجر بترخيص بيسمح بالاستخدام التجاري وإعادة النشر، '
            'والمؤلف والمصدر مذكورين مع كل صورة.</p>'
            '<div class="table-wrap"><table class="credits-table">'
            '<thead><tr><th>العنصر</th><th>المؤلف</th><th>الترخيص</th><th>المصدر</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>')

def nav(cur):
    li=[]
    for href,label in NAV:
        a=f'<a href="{href}"'
        if href==cur: a+=' aria-current="page"'
        li.append(f'{a}>{label}</a>')
    return ('<nav class="main" aria-label="التنقل الرئيسي"><ul><li>'+'</li><li>'.join(li)+'</li></ul></nav>')
HEAD = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#faf7f1">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip" href="#main">تخطي إلى المحتوى</a>
<header class="site">
  <div class="wrap bar">
    <a class="brand" href="index.html"><span class="mark" aria-hidden="true">✿</span> لمسة كروشيه</a>
    {nav}
  </div>
</header>
<main id="main">
  <div class="wrap">
"""
FOOT = """  </div>
</main>
<footer class="site">
  <div class="wrap">
    <p>لمسة كروشيه: موقع تعليمي مجاني للكروشيه بالعربي. الشرح مبسّط للمبتدئين، والصور حقيقية من مصادر حرة.</p>
    <p>الصور من ويكيميديا كومنز بتراخيص حرة، والتفاصيل الكاملة في <a href="credits.html">صفحة المصادر</a>.</p>
    <p class="social">
      <a class="cta ghost" href="https://www.youtube.com/@lamset.crochet?sub_confirmation=1" rel="noopener">قناة يوتيوب</a>
      <a class="cta ghost" href="https://t.me/sjodamin" rel="noopener">قناة تيليجرام</a>
    </p>
    <p class="contact">للتواصل والأسئلة: <a href="https://wa.me/201149222921" rel="noopener">واتساب</a>. وكل جديد بينزل الأول على <a href="https://t.me/sjodamin" rel="noopener">قناة لمسة كروشيه على تيليجرام</a> (<span dir="ltr">@sjodamin</span>) وقناة يوتيوب.</p>
  </div>
</footer>
</body>
</html>
"""
videos = load_videos()
shop = load_shop()
wa = str(shop.get('whatsapp','')).strip()
FOOT = FOOT.replace('https://wa.me/201149222921', f'https://wa.me/{wa}') if wa else FOOT
for href,_ in NAV:
    body = pathlib.Path('parts/'+href).read_text(encoding='utf-8')
    if href=='shop.html' and SHOP_START in body:
        a=body.index(SHOP_START)+len(SHOP_START); b=body.index(SHOP_END)
        body = body[:a] + '\n' + shop_block(shop) + '\n' + body[b:]
    if href=='credits.html' and CRED_START in body:
        a=body.index(CRED_START)+len(CRED_START); b2=body.index(CRED_END)
        body = body[:a] + '\n' + shop_credits_block(shop) + '\n' + body[b2:]
    if href=='gallery.html' and GALLERY_START in body:
        a=body.index(GALLERY_START)+len(GALLERY_START); b=body.index(GALLERY_END)
        body = body[:a] + '\n' + gallery_block(load_json('gallery.json','items',[])) + '\n' + body[b:]
    if href=='stitch-library.html' and STITCH_START in body:
        a=body.index(STITCH_START)+len(STITCH_START); b=body.index(STITCH_END)
        body = body[:a] + '\n' + stitch_block(load_json('stitches.json','stitches',[])) + '\n' + body[b:]
    if href=='index.html' and VIDEO_START in body:
        a=body.index(VIDEO_START)+len(VIDEO_START); b=body.index(VIDEO_END)
        body = body[:a] + '\n' + video_block(videos) + '\n' + body[b:]
    t,d = TITLES[href]
    page = HEAD.format(title=t,desc=d,nav=nav(href)) + body + FOOT
    (OUT/href).write_text(page, encoding='utf-8')
    print(href, len(page))
