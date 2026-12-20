import pathlib, html, json
OUT = pathlib.Path('.')
NAV = [("index.html","الرئيسية"),("start.html","ابدئي من هنا"),("stitches.html","الغرز الأساسية"),
       ("stitch-library.html","غرز الكروشيه"),("projects.html","مشاريع صغيرة"),("mistakes.html","أخطاء شائعة"),
       ("gallery.html","معرض شغلكم"),("credits.html","المصادر")]
TITLES = {
 "index.html": ("لمسة كروشيه | تعلّمي الكروشيه من الصفر", "قناة لمسة كروشيه على يوتيوب، وموقع تعليمي عربي للكروشيه: أحدث الفيديوهات، الغرز الأساسية بخطوات مصورة، مشاريع صغيرة، وأخطاء شائعة."),
 "start.html": ("ابدئي من هنا | الأدوات والإمساك بالسنارة", "كل اللي تحتاجيه للبداية: السنارة والخيط والمقص، وإزاي تمسكي السنارة والخيط، وأول عقدة."),
 "stitches.html": ("الغرز الأساسية | السلسلة وغرزة الحشو", "شرح السلسلة وغرزة الحشو والنصف عمود والعمود بخطوات واضحة وصور حقيقية."),
 "projects.html": ("مشاريع صغيرة للمبتدئين | لمسة كروشيه", "ثلاثة مشاريع صغيرة تخلصيها في ساعة: ممسحة مطبخ، كوستر دائري، ومربع جدتي."),
 "mistakes.html": ("أخطاء شائعة وحلولها | لمسة كروشيه", "أشهر أخطاء المبتدئين في الكروشيه وإزاي تتجنبيها."),
 "credits.html": ("المصادر وحقوق الصور | لمسة كروشيه", "مصادر الصور وتراخيصها."),
 "stitch-library.html": ("غرز الكروشيه | لمسة كروشيه", "مكتبة غرز الكروشيه بالعربي والإنجليزي، من الأسهل للأصعب، بخطوات مصوّرة وصور حقيقية."),
 "gallery.html": ("معرض شغلكم | لمسة كروشيه", "معرض لأعمال الكروشيه، وطريقة إرسال شغلك للمشاركة."),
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
for href,_ in NAV:
    body = pathlib.Path('parts/'+href).read_text(encoding='utf-8')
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
