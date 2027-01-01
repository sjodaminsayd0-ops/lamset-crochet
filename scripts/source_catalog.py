#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مصدر صور المتجر: يجمع صور كروشيه حقيقية من مصادر تراخيصها بتسمح بالاستخدام
التجاري وإعادة النشر، ويضيفها لملف shop.json.

المصادر:
  1) ويكيميديا كومنز عبر الـAPI: مع اسم الترخيص والمؤلف ورابط صفحة الملف.
  2) أوبن فيرس (Openverse) عبر الـAPI: صور CC من فليكر وغيرها.

لكل عنصر بنسجّل: رابط الصورة، الاسم بالعربي، وصف سطر واحد، القسم، اسم الترخيص،
المؤلف، ورابط صفحة المصدر. أي صورة ترخيصها مش واضح، أو غير تجاري (NC)، أو بيمنع
الاشتقاق (ND)، بترفض. السكربت ما بيألّفش اسم ولا وصف ولا ترخيص من عنده: الاسم
والوصف مبنيين على كلمات مفتاحية موجودة فعلاً في بيانات المصدر.

الاستخدام:
  python3 scripts/source_catalog.py --fill 110     # يعبي كل قسم لحد عدد معين
  python3 scripts/source_catalog.py --daily 3      # يضيف شوية عناصر جديدة كل يوم
  python3 scripts/source_catalog.py --report       # يعرض الأعداد من غير ما يغيّر حاجة
  python3 scripts/source_catalog.py --from-pool pool.json --fill 110   # للتطوير أوفلاين
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOP = os.path.join(ROOT, 'shop.json')
UA = 'lamset-crochet-catalog/1.0 (catalog for lamset-crochet site; contact via site)'
COMMONS = 'https://commons.wikimedia.org/w/api.php'
OPENVERSE = 'https://api.openverse.org/v1/images/'

# ------------------------------------------------------------------ التراخيص
# تراخيص بتسمح بالاستخدام التجاري وإعادة النشر مع ذكر المصدر.
LICENCE_OK = [
    'cc0', 'cc by 1.0', 'cc by 2.0', 'cc by 2.5', 'cc by 3.0', 'cc by 4.0',
    'cc by-sa 1.0', 'cc by-sa 2.0', 'cc by-sa 2.5', 'cc by-sa 3.0', 'cc by-sa 4.0',
    'public domain', 'pdm', 'no restrictions', 'pd', 'ogl 2', 'ogl 3',
    'open government licence', 'attribution',
]
LICENCE_REJECT = ['nc', 'nd', 'noncommercial', 'non-commercial', 'no derivative', 'no-derivative',
                  'fair use', 'gfdl']
LICENCE_URLS = {
    'cc0': 'https://creativecommons.org/publicdomain/zero/1.0/',
    'public domain': 'https://creativecommons.org/publicdomain/mark/1.0/',
    'no restrictions': 'https://commons.wikimedia.org/wiki/Commons:Copyright_tags',
    'ogl 3': 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/',
    'ogl 2': 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/2/',
}
for v in ('1.0', '2.0', '2.5', '3.0', '4.0'):
    LICENCE_URLS['cc by ' + v] = 'https://creativecommons.org/licenses/by/%s/' % v
    LICENCE_URLS['cc by-sa ' + v] = 'https://creativecommons.org/licenses/by-sa/%s/' % v


def clean_licence(name):
    """يرجّع اسم الترخيص لو مقبول، وإلا None."""
    if not name:
        return None
    low = name.strip().lower()
    if any(b in low for b in LICENCE_REJECT):
        return None
    for ok in LICENCE_OK:
        if low == ok or low.startswith(ok + ' ') or low.startswith(ok + ','):
            return name.strip()
    return None


def licence_url(name):
    low = (name or '').strip().lower()
    if low in LICENCE_URLS:
        return LICENCE_URLS[low]
    for k, v in LICENCE_URLS.items():
        if low.startswith(k):
            return v
    return 'https://commons.wikimedia.org/wiki/Commons:Licensing'


# ------------------------------------------------------- أنواع المنتجات
# (نمط, القسم, الاسم بالعربي, وصف سطر). الترتيب مهم: الأخص قبل الأعم.
RULES = [
    # ---------- باترونات (الأخص الأول) ----------
    (r'filet\s*(crochet)?\s*(chart|pattern|diagram)|(chart|pattern|diagram)\s*filet', 'patterns',
     'باترون فيليه كروشيه', 'رسم بياني لباترون فيليه كروشيه بالخيوط'),
    (r'(crochet|tunisian|irish)\s*(symbol\s*chart|chart|diagram|schematic)|symbol\s*chart', 'patterns',
     'باترون كروشيه برسم بياني', 'رسم بياني لباترون كروشيه بالرموز'),
    (r'pattern\s*(book|books)|(crochet|needlework|häkel)\s*(book|books)|magazine', 'patterns',
     'كتاب باترونات كروشيه', 'صفحة من كتاب باترونات كروشيه منشور'),
    (r'encyclopedia of needlework|fig\.\s*\d+.*crochet|crochet.*fig\.\s*\d+', 'patterns',
     'باترون كروشيه من كتاب قديم', 'رسم توضيحي لباترون كروشيه من كتاب أعمال إبرة قديم'),
    (r'crochet\s*(pattern|patterns|instructions)|(pattern|patterns)\s*crochet|häkelanleitung', 'patterns',
     'باترون كروشيه مكتوب', 'باترون كروشيه منشور بخطوات مكتوبة'),
    (r'granny\s*square\s*(pattern|chart)', 'patterns',
     'باترون مربع جدتي', 'باترون مربع جدتي الكلاسيكي'),

    # ---------- أدوات ----------
    (r'(set of|sets of|assortment of|collection of)[^.]{0,30}hook|hook\s*set|crochet hooks?\s*(set|kit)', 'tools',
     'طقم سنارات كروشيه', 'طقم سنارات كروشيه بمقاسات مختلفة'),
    (r'tunisian[^.]{0,20}hooks?|afghan\s*hooks?', 'tools',
     'سنارة كروشيه تونسية', 'سنارة كروشيه تونسية طويلة'),
    (r'ergonomic[^.]{0,25}hook', 'tools',
     'سنارة كروشيه بمقبض مريح', 'سنارة كروشيه بمقبض مريح للاستخدام الطويل'),
    (r'(steel|aluminium|aluminum|metal|metallic)[^.]{0,18}hook|hook[^.]{0,18}(steel|aluminium|aluminum|metal)', 'tools',
     'سنارة كروشيه معدنية', 'سنارة كروشيه معدنية'),
    (r'(bamboo|wood|wooden)[^.]{0,18}hook|hook[^.]{0,18}(bamboo|wood)', 'tools',
     'سنارة كروشيه خشبية', 'سنارة كروشيه خشبية'),
    (r'crochet hooks?|crochet needles?', 'tools',
     'سنارة كروشيه', 'سنارة كروشيه'),
    (r'stitch markers?|markers? for crochet', 'tools',
     'علامات غرز', 'علامات غرز بلاستيك لتحديد بداية الصف'),
    (r'(tapestry|darning|yarn|blunt)\s*needle', 'tools',
     'إبرة خياطة أطراف', 'إبرة كبيرة لخياطة أطراف الشغل'),
    (r'scissors|shears|snips', 'tools',
     'مقص خيوط', 'مقص صغير لقص الخيوط'),
    (r'measuring tape|tape measure|centimeter tape', 'tools',
     'شريط قياس', 'شريط قياس مرن للشغل'),
    (r'row counter|stitch counter', 'tools',
     'عداد صفوف', 'عداد صفوف لتتبع الشغل'),
    (r'blocking (mat|board|mat)|blocking mats', 'tools',
     'ألواح تثبيت المقاسات', 'ألواح تثبيت لتظبيط مقاس الشغل'),
    (r'pom[\s-]*pom (maker|maker)|pompom maker', 'tools',
     'أداة بوم بوم', 'أداة عمل كرات البوم بوم'),
    (r'yarn (winder|swift|ball winder)|winder', 'tools',
     'لفافة خيوط', 'لفافة لتحويل الخيط لكرة'),
    (r'hook gauge|gauge (ruler|tool|measure)', 'tools',
     'مقياس مقاس السنارة', 'مقياس لمعرفة مقاس السنارة بالمليمتر'),
    (r'(yarn|project|notions)\s*(bag|pouch|case)|crochet hook case|hook roll', 'tools',
     'شنطة أدوات كروشيه', 'شنطة لتنظيم أدوات الكروشيه'),
    (r'knitting needles?', 'tools',
     'إبرة تريكو', 'إبرة تريكو'),
    (r'knitting loom|loom\b', 'tools',
     'منوال تريكو', 'منوال لتريكو القطع بدون سنارة'),
    (r'skeins?|balls? of (yarn|wool)|yarn balls?|hank of yarn', 'tools',
     'لفة خيط كروشيه', 'لفة خيط كروشيه'),
    (r'crochet thread|merceri[sz]ed|perle cotton|cotton thread', 'tools',
     'خيط كروشيه رفيع', 'خيط كروشيه رفيع للأشغال الدقيقة'),
    (r'\byarn\b|\bwolle\b', 'tools',
     'خيط كروشيه', 'خيط كروشيه'),
    (r'safety pin', 'tools',
     'دبابيس أمان', 'دبابيس أمان للشغل'),
    (r'crochet hook handle|hook grip', 'tools',
     'مقبض سنارة', 'مقبض بيتلبّس على السنارة'),
    (r'yarn bowl', 'tools',
     'سلطانية خيوط', 'سلطانية لتثبيت لفة الخيط'),
    (r'blocking\s*(board|mat|pins)', 'tools',
     'ألواح تثبيت المقاسات', 'ألواح تثبيت لتظبيط مقاس الشغل'),
    (r'yarn\s*(skeins?|balls?|hank)', 'tools',
     'لفة خيط كروشيه', 'لفة خيط كروشيه'),
    (r'\bhanks?\b', 'tools',
     'لفة خيط كروشيه', 'لفة خيط كروشيه'),

    # ---------- شغل جاهز ----------
    (r'granny\s*square[^.]{0,30}(blanket|afghan|throw|quilt)|(blanket|afghan|throw)[^.]{0,30}granny', 'ready',
     'بطانية كروشيه مربعات', 'بطانية كروشيه معمولة من مربعات جدتي'),
    (r'blanket|afghan|throw|counterpane', 'ready',
     'بطانية كروشيه', 'بطانية كروشيه معمولة بالسنارة'),
    (r'doil(y|ies)|centre?piece|centerpiece', 'ready',
     'مفارش كروشيه', 'مفارش كروشيه مفرّغة'),
    (r'table\s*(cloth|runner)', 'ready',
     'غطاء ترابيزة كروشيه', 'غطاء ترابيزة كروشيه'),
    (r'coasters?', 'ready',
     'كوستر كروشيه', 'كوستر كروشيه للكوب'),
    (r'potholder|pot holder|oven mitt|dishcloth|washcloth|tea cosy|tea cozy|egg cosy', 'ready',
     'ممسكة مطبخ كروشيه', 'ممسكة مطبخ كروشيه'),
    (r'amigurumi|stuffed (toy|animal)|plush|teddy|soft toy|crochet (toys?|dolls?)', 'ready',
     'لعبة كروشيه (أميجورومي)', 'لعبة كروشيه محشوة'),
    (r'\bhats?\b|\bbeanie\b|bonnet|\bcap\b', 'ready',
     'طاقية كروشيه', 'طاقية كروشيه'),
    (r'\bscarf\b|scarves', 'ready',
     'كوفية كروشيه', 'كوفية كروشيه'),
    (r'\bshawl\b|\bwrap\b|\bstole\b|poncho', 'ready',
     'شال كروشيه', 'شال كروشيه'),
    (r'\bbags?\b|purse|tote|handbag|clutch|\bpouch\b|market bag', 'ready',
     'شنطة كروشيه', 'شنطة كروشيه'),
    (r'baskets?', 'ready',
     'سلة كروشيه', 'سلة كروشيه'),
    (r'sweaters?|jumper|pullover|cardigan|\bvest\b', 'ready',
     'بلوفر كروشيه', 'بلوفر كروشيه'),
    (r'\bdress\b|\bskirt\b|\btop\b|blouse', 'ready',
     'قطعة لبس كروشيه', 'قطعة لبس كروشيه'),
    (r'booties?|bootees?|baby shoes?|baby socks?', 'ready',
     'بيبي شوز كروشيه', 'بيبي شوز كروشيه'),
    (r'mittens?|gloves?|fingerless', 'ready',
     'جوانتي كروشيه', 'جوانتي كروشيه'),
    (r'\bsocks?\b|slipper|house shoe', 'ready',
     'شراب كروشيه', 'شراب كروشيه'),
    (r'cushions?|pillows?|pillowcase', 'ready',
     'كيس مخدة كروشيه', 'كيس مخدة كروشيه'),
    (r'\bflowers?\b|\brose\b|rosebud|blossom', 'ready',
     'وردة كروشيه', 'وردة كروشيه'),
    (r'snowflake|christmas|ornament|bauble|star\b', 'ready',
     'زينة كروشيه', 'زينة كروشيه صغيرة'),
    (r'mobile|garland|bunting|hanging decoration', 'ready',
     'معلقة ديكور كروشيه', 'معلقة ديكور كروشيه'),
    (r'curtains?|valance', 'ready',
     'ستارة كروشيه', 'ستارة كروشيه'),
    (r'bookmarks?', 'ready',
     'علامة كتاب كروشيه', 'علامة كتاب كروشيه'),
    (r'key\s*(chain|ring|fob)|keychain', 'ready',
     'ميدالية مفاتيح كروشيه', 'ميدالية مفاتيح كروشيه'),
    (r'phone case|phone cover|mobile cover|laptop sleeve|cosy for', 'ready',
     'جراب كروشيه', 'جراب كروشيه'),
    (r'earring|necklace|bracelet|jewel|brooch|jewellery|jewelry', 'ready',
     'إكسسوار كروشيه', 'إكسسوار كروشيه'),
    (r'mandala|dreamcatcher', 'ready',
     'ماندالا كروشيه', 'ماندالا كروشيه دائرية'),
    (r'placemats?|table mat|napkin ring', 'ready',
     'مفارش سفرة كروشيه', 'مفارش سفرة كروشيه'),
    (r'headband|scrunchie|hair (clip|band|tie)', 'ready',
     'إكسسوار شعر كروشيه', 'إكسسوار شعر كروشيه'),
    (r'\bbelt\b|\btie\b|\bcrown\b|bikini|swimsuit', 'ready',
     'قطعة كروشيه صغيرة', 'قطعة كروشيه صغيرة'),
]

# تفاصيل بتتضاف للاسم والوصف لو موجودة في بيانات المصدر (لون/مادة/غرزة).
# (نمط, مذكّر, مؤنث)
DETAILS = [
    (r'\bwhite\b|weiß|\bblanc\b|branco', 'أبيض', 'بيضاء'),
    (r'\bblack\b|schwarz|\bnoir\b|preto', 'أسود', 'سوداء'),
    (r'\bred\b|\brot\b|\brouge\b|vermelho', 'أحمر', 'حمراء'),
    (r'\bblue\b|\bblau\b|\bbleu\b|azul', 'أزرق', 'زرقاء'),
    (r'\bgreen\b|\bgrün\b|\bvert\b|verde', 'أخضر', 'خضراء'),
    (r'\byellow\b|\bgelb\b|jaune|amarelo', 'أصفر', 'صفراء'),
    (r'\bpink\b|\bro[sz]a\b|rose\b|rosa', 'وردي', 'وردية'),
    (r'\bpurple\b|\bviolet\b|lila|roxo', 'موف', 'موف'),
    (r'\borange\b|laranja', 'برتقالي', 'برتقالية'),
    (r'\bbrown\b|\bbraun\b|marron|castanho', 'بني', 'بنية'),
    (r'\bgrey\b|\bgray\b|\bgrau\b|cinza', 'رمادي', 'رمادية'),
    (r'\bbeige\b|\bcream\b|\becru\b|\bivory\b', 'بيج', 'بيج'),
    (r'multi[\s-]?colou?red|rainbow|colourful|colorful|bunte|arc[\s-]?en[\s-]?ciel', 'متعدد الألوان', 'متعددة الألوان'),
    (r'\bcotton\b|baumwolle|algodão', 'قطن', 'قطن'),
    (r'\bwool\b|\bwolle\b|laine|lã\b', 'صوف', 'صوف'),
    (r'acrylic|acrílico', 'أكريليك', 'أكريليك'),
    (r'\bbamboo\b|\bwood(en)?\b|bambus', 'خشب', 'خشب'),
    (r'granny\s*square', 'مربعات', 'مربعات'),
    (r'\bripple\b|\bwave\b|\bchevron\b|welle', 'غرزة الموجة', 'غرزة الموجة'),
    (r'\bshell\b|muschel', 'غرزة الصدفة', 'غرزة الصدفة'),
    (r'\bstar\b|stern', 'شكل النجمة', 'شكل النجمة'),
    (r'\bheart\b|herz', 'شكل القلب', 'شكل القلب'),
    (r'\bspiral\b|spirale', 'لولبي', 'لولبي'),
    (r'\blace\b|\bspitze\b|renda', 'مخرم', 'مخرم'),
    (r'\bfilet\b', 'فيليه', 'فيليه'),
    (r'\bhexagon\b|sechseck', 'سداسي', 'سداسي'),
    (r'\bround\b|rund|circular', 'دائري', 'دائري'),
    (r'\bsquare\b|quadrat', 'مربع', 'مربع'),
    (r'\bbaby\b|baby\b|säugling', 'للبيبي', 'للبيبي'),
    (r'\bset of\b|\bpack of\b', 'طقم', 'طقم'),
]

# كلمات بتدل إن الصورة مش صورة منتج (شعارات، رسومات بيانات، خرائط...)
# مستندات ومطبوعات ولوحات وصور مش منتجات: بترفض على طول.
DOC_RE = re.compile(
    r"annual\s+report|report\s+of\s+the|harper'?s|weekly\s+journal|newspaper|gazette|"
    r"engraving|lithograph|etching|woodcut|mezzotint|aquatint|linocut|"
    r"postcard|carte\s+de\s+visite|daguerreotype|ambrotype|tintype|portrait|"
    r"manuscript|frontispiece|title\s+page|book\s+cover|book\s+plate|scanned|"
    r"exhibit|on\s+display|museum\s+display|vitrine|showroom|shop\s+interior|"
    r"logo\b|coat\s+of\s+arms|flag\b|map\b|banknote|stamp\b|poster|infographic|"
    r"accession|\(\s*am\s+[\d.-]+\s*\)|\bam\s+\d{3,}|"
    r"\bvol\.?\s*\d|\bno\.?\s*\d|\bpage\s*\d|\bplate\s*\d|\bfig\.?\s*\d|"
    r"illustrated\s+london|dictionary|encyclopa?edia|"
    r"shop\s+and\s+studio|front\s+counter|craft\s+table|yarn\s+shop|wool\s+shop|yarn\s+store|"
    r"close-?ups?|grave\b|tomb|statue|plaque|graffiti|screenshot|icon\b|coin\b|"
    r"cover\s+of\s+the\s+book|scan\s+of|drawing\s+of\s+a\s+hand|"
    r"\b(woman|women|man|men|child|children|girl|boy|family|people|crowd|soldier|soldiers)\b|"
    r"mosaic|church|cathedral|camii|mosque|mills?\b|factory|industries|war\b|"
    r"table\s+of|relation\s+of|statistics|soldier|statuette|painting|fresco|icon\b|"
    r"bobbin\s+winder|card\s+winder|winding\s+machine|loom\s+in\s+the", re.I)

# كلمات لو ظهرت في العنوان بتغيّر نوع الحاجة (جراب مش سنارة، تعليمة مش منتج...)
MODIFIER_RE = re.compile(
    r"\bcase\b|\bcover\b|\bholder\b|\bpouch\b|\broll\b|\bwallet\b|"
    r"decoration|decoración|facade|façade|street|building|garden|tree\b|fence|"
    r"how\s+to|tutorial|step[-\s]?by[-\s]?step|instructions|lesson|guide|video|"
    r"\bwork\s+in\s+progress|\bwip\b|\bsample\b|\bswatch\b|\bdemo\b|"
    r"stitch\s*\(|stitch\s+(step|wrong|right|side)|bean\s+stitch|blanket\s+stitch|"
    r"basket\s*weave\s+stitch|shell\s+stitch|granny\s+stitch", re.I)

# الاستثناء الوحيد للمستندات: باترون مرسوم أو صفحة باترون من كتاب.
PATTERN_IMG_RE = re.compile(
    r"chart|diagram|schematic|symbol\s*chart|pattern\s*sheet|pattern\s*page|pattern\s*book|"
    r"encyclopa?edia\s+of\s+needlework|filet\s+crochet\s+(chart|pattern)", re.I)

OK_MIME = ('image/jpeg', 'image/png', 'image/webp', 'image/gif')


def norm_image(url):
    """رابط صورة نضيف: من غير باراميترات تتبع، وعلى الهوست الأساسي بتاع ويكيميديا."""
    url = (url or '').split('?')[0]
    if url.startswith('https://thumb.wikimedia.org/'):
        url = 'https://upload.wikimedia.org/' + url[len('https://thumb.wikimedia.org/'):]
    return url


def norm(text):
    return html.unescape(re.sub(r'<[^>]+>', ' ', text or '')).replace('\n', ' ')


def strip_meta(value):
    return re.sub(r'\s+', ' ', norm(value)).strip()


def tidy_author(value):
    """يطلّع اسم المؤلف من نص بيانات كومنز اللي فيه حشو."""
    value = strip_meta(value)
    if not value:
        return 'غير معروف'
    m = re.search(r'contributed[^.]*?\bby\s+([^.,;]+)', value, re.I)
    if m:
        return m.group(1).strip()[:120]
    value = re.sub(r'^(this (file|image|media)[^.]*\.|own work|\bphoto(graph)? by\b)\s*', '', value, flags=re.I)
    value = re.sub(r'^\s*[Uu]ser:\s*', '', value)
    value = value.split('\n')[0].strip(' .,;')
    return value[:120] or 'غير معروف'


def ar_num(n):
    return str(n).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))


FEM_HINTS = ('ة', 'ات', 'مفارش', 'ألواح', 'إبر', 'دبابيس', 'سنارات', 'خيوط', 'لفات', 'غرز', 'أدوات')


def gender(name):
    """مؤنث ولا مذكّر، عشان الصفة تطابق الاسم."""
    if name.endswith('ة') or name.endswith('ات') or any(h in name for h in FEM_HINTS):
        return 'f'
    return 'm'


def pick_detail(title, body=''):
    """أول تفصيل (لون/مادة/غرزة) من العنوان، وبعده من الوصف."""
    out = []
    for source in (title, body):
        low = source.lower()
        for pattern, masc, fem in DETAILS:
            if re.search(pattern, low) and (masc, fem) not in out:
                out.append((masc, fem))
        if out:
            break
    return out


def classify(title):
    """يرجّع (قسم, اسم, وصف) أو None. الاسم لازم يبان في عنوان الملف نفسه.

    مفيش تخمين من التصنيفات ولا من وصف تلقائي: لو عنوان الملف مش مسمّي نوع
    المنتج، الملف بيترفض خالص.
    """
    if not title:
        return None
    # الباترون المرسوم: الاستثناء الوحيد للمستندات
    if PATTERN_IMG_RE.search(title):
        return ('patterns', 'باترون كروشيه برسم بياني',
                'صفحة باترون كروشيه مرسومة بالرموز.')
    if re.search(r'doll\s+(dress|clothes|outfit)', title, re.I):
        return ('ready', 'هدوم عرايس كروشيه', 'هدوم معمولة بالكروشيه لعروسة.')
    if DOC_RE.search(title) or MODIFIER_RE.search(title):
        return None
    # عنوان طويل غالبًا صورة تاريخية أو مشهد مش منتج
    if len(title.split()) > 8:
        return None
    low = title.lower()
    # نختار النوع اللي كلمته ظهرت الأول في العنوان (الحاجة الأساسية مش التفصيل)
    best = None
    for pattern, cat, name, desc in RULES:
        if cat == 'patterns':
            continue
        m = re.search(pattern, low)
        if not m:
            continue
        if best is None or m.start() < best[0]:
            best = (m.start(), cat, name, desc)
    if best:
        _, cat, name, desc = best
        details = pick_detail(low, '')[:1]
        detail_ar = ''
        if details:
            masc, fem = details[0]
            detail_ar = fem if gender(name) == 'f' else masc
        full_name = name if (not detail_ar or detail_ar in name) else name + ' ' + detail_ar
        return cat, full_name, desc + '.'
    return None


# ------------------------------------------------------------------ الشبكة
_last = [0.0]


def http_json(url, params=None, min_gap=0.6, tries=3):
    """JSON من الشبكة. أول محاولة بـurllib، وبعد كده curl (أسرع وأثبت ورا البروكسي)."""
    if params:
        url = url + '?' + urllib.parse.urlencode(params)
    wait = min_gap - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    for attempt in range(tries):
        if attempt == 0:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    return json.loads(r.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                if e.code in (429, 503, 502):
                    print('429 backoff', flush=True)
                    time.sleep(5 * (attempt + 1))
            except Exception:
                pass
        data = curl_json(url)
        if data is not None:
            return data
        time.sleep(3 * (attempt + 1))
    print('fetch failed:', url[:90], flush=True)
    return {}


def curl_json(url):
    try:
        import subprocess
        out = subprocess.run(['curl', '-s', '-m', '25', '-A', UA, url],
                             capture_output=True, text=True).stdout
        return json.loads(out)
    except Exception:
        return None


def commons_search(term, limit=100, pages=2):
    """يرجّع قائمة عناصر خام من كومنز: عنوان + imageinfo + تصنيفات."""
    out = []
    cont = {}
    for _ in range(pages):
        params = {
            'action': 'query', 'format': 'json', 'generator': 'search',
            'gsrsearch': term, 'gsrnamespace': '6', 'gsrlimit': str(min(50, limit)),
            'prop': 'imageinfo|categories', 'iiprop': 'url|extmetadata|size|mime',
            'iiurlwidth': '800', 'cllimit': 'max',
        }
        params.update(cont)
        data = http_json(COMMONS, params, min_gap=1.2)
        pages_data = data.get('query', {}).get('pages', {})
        if not pages_data:
            break
        for _, page in pages_data.items():
            info = page.get('imageinfo')
            if not info:
                continue
            out.append({
                'title': page.get('title', ''),
                'info': info[0],
                'cats': [c['title'] for c in page.get('categories', [])],
            })
            if len(out) >= limit:
                return out
        cont = {k: v for k, v in data.get('continue', {}).items() if k != 'continue'}
        if not cont:
            break
    return out


def commons_item(raw):
    """يحوّل عنصر كومنز خام لعنصر متجر، أو None لو مش صالح."""
    info = raw['info']
    mime = (info.get('mime') or '').lower()
    if mime not in OK_MIME:
        return None
    width = info.get('width') or 0
    height = info.get('height') or 0
    if width < 480 or height < 320:
        return None
    meta = info.get('extmetadata') or {}
    get = lambda k: strip_meta(meta.get(k, {}).get('value', ''))
    lic_name = clean_licence(get('LicenseShortName'))
    if not lic_name:
        return None
    title = raw['title'].replace('File:', '')
    base = re.sub(r'\.[a-z]{3,4}$', '', title, flags=re.I)
    # الملف لازم يكون عن كروشيه (عنوان أو تصنيف)، وإلا مش بتاعنا
    hay = ' '.join([base, ' '.join(raw.get('cats', []))]).lower()
    if not re.search(r'crochet|häkel|szyde[łl]|uncinett|ganchillo|crochê|horgol|virk|hækl|hekl|'
                     r'\byarn\b|\bwool\b|skein|amigurumi|granny square', hay):
        return None
    got = classify(base)
    if not got:
        return None
    cat, name, desc = got
    author = tidy_author(get('Artist') or get('Credit'))
    image = norm_image(info.get('thumburl') or info.get('url'))
    page = info.get('descriptionurl') or ('https://commons.wikimedia.org/wiki/' + urllib.parse.quote(raw['title']))
    return {
        'id': 'w-' + hashlib.sha1(raw['title'].encode()).hexdigest()[:10],
        'src_key': 'commons:' + raw['title'],
        'category': cat,
        'name': name,
        'description': desc,
        'price': 'السعر على واتساب',
        'image': image,
        'licence': lic_name,
        'licence_url': get('LicenseUrl') or licence_url(lic_name),
        'author': author,
        'source': 'ويكيميديا كومنز',
        'source_url': page,
        'origin': 'Wikimedia Commons',
        'kind': 'pattern_image' if cat == 'patterns' else 'item',
    }


def openverse_search(term, limit=40):
    data = http_json(OPENVERSE, {'q': term, 'license': 'cc0,by,by-sa,pdm',
                                 'page_size': '20', 'page': '1'}, min_gap=0.6)
    return data.get('results', [])[:limit]


OV_LIC = {'by': 'CC BY', 'by-sa': 'CC BY-SA', 'cc0': 'CC0', 'pdm': 'Public domain',
          'pdm-owner': 'Public domain'}


def openverse_item(raw):
    code = (raw.get('license') or '').lower()
    if code not in OV_LIC:
        return None          # NC و ND مش مسموحين
    lic = OV_LIC[code]
    title = raw.get('title') or ''
    if not title:
        return None
    tags = ' '.join(t.get('name', '') for t in (raw.get('tags') or []))
    hay = (title + ' ' + tags).lower()
    if not re.search(r'crochet|amigurumi|granny square|häkel|ganchillo|crochê', hay):
        return None
    got = classify(title)
    if not got:
        return None
    cat, name, desc = got
    url = raw.get('url') or ''
    if not url.lower().split('?')[0].endswith(('.jpg', '.jpeg', '.png', '.webp')):
        return None
    if 'staticflickr.com' in url and url.endswith('_m.jpg'):
        url = url[:-6] + '_b.jpg'
    if lic in ('CC0', 'Public domain'):
        lic_name = lic + ' ' + (raw.get('license_version') or '1.0')
    else:
        lic_name = '%s %s' % (lic, raw.get('license_version') or '')
        lic_name = re.sub(r'\s+', ' ', lic_name).strip()
    return {
        'id': 'o-' + hashlib.sha1(str(raw.get('id')).encode()).hexdigest()[:10],
        'src_key': 'openverse:' + str(raw.get('id')),
        'category': cat,
        'name': name,
        'description': desc,
        'price': 'السعر على واتساب',
        'image': url,
        'licence': lic_name,
        'licence_url': raw.get('license_url') or licence_url(lic),
        'author': (raw.get('creator') or 'غير معروف')[:120],
        'source': 'أوبن فيرس / ' + (raw.get('source') or 'فليكر'),
        'source_url': raw.get('foreign_landing_url') or '',
        'origin': 'Openverse',
        'kind': 'pattern_image' if cat == 'patterns' else 'item',
    }


def as_pattern_item(item):
    """يحوّل صورة قطعة جاهزة لعنصر باترون بيعمل نفس القطعة.

    الصورة ساعتها بتوضّح الشكل اللي الباترون بيطلعه، مش رسم بياني، والكارت
    نفسه مكتوب عليه إن الصورة توضيحية.
    """
    new = dict(item)
    new['category'] = 'patterns'
    new['kind'] = 'pattern_for_piece'
    new['name'] = 'باترون ' + item['name']
    new['description'] = 'باترون لعمل %s زي اللي في الصورة.' % item['name']
    return new


# ------------------------------------------------------------- التجميع
TERMS_BY_CAT = {
    'tools': ['crochet hook', 'crochet hooks', 'yarn skein', 'wool yarn', 'crochet yarn',
              'stitch markers', 'crochet thread', 'crochet accessories', 'yarn ball',
              'crochet hook set', 'bamboo crochet hook', 'steel crochet hook', 'cotton yarn',
              'wool skein', 'crochet cotton', 'tunisian crochet hook',
              'knitting needles', 'measuring tape sewing', 'yarn winder',
              'crochet scissors', 'safety pins sewing', 'wool balls', 'skeins of wool',
              'crochet tools', 'gauge ruler', 'stitch counter', 'mercerized cotton',
              'wool', 'yarn', 'crochet supplies', 'knitting yarn', 'crochet needle',
              'yarn skeins', 'crochet kit', 'yarn bobbins', 'crochet hook sizes', 'tapestry needle',
              'acrylic yarn', 'yarn stash', 'skein of wool', 'balls of yarn', 'yarn bowl',
              'blocking mats', 'pom pom maker', 'row counter', 'darning needle', 'crochet hooks set'],
    'ready': ['crochet doily', 'crochet blanket', 'amigurumi', 'granny square blanket', 'crochet hat',
              'crochet bag', 'crochet toy', 'crochet coaster', 'crochet basket', 'crochet scarf',
              'crochet shawl', 'crochet cushion', 'crochet flower', 'crochet baby booties',
              'crochet tablecloth', 'Häkeldecke', 'crochet potholder', 'crochet cardigan',
              'crochet snowflake', 'crochet keychain', 'crochet baby blanket', 'crochet poncho',
              'crochet dress', 'crochet top', 'crochet socks', 'crochet slippers', 'crochet gloves',
              'crochet mittens', 'crochet bear', 'crochet bunny', 'crochet doll', 'crochet elephant',
              'crochet wall hanging', 'crochet plant hanger', 'crochet earrings', 'crochet hearts',
              'crochet pumpkin', 'crochet table runner', 'crochet placemat', 'crochet bookmark',
              'crochet headband', 'crochet necklace', 'crochet brooch', 'crochet sweater',
              'crochet vest', 'crochet skirt', 'crochet phone case', 'crochet mandala',
              'crochet curtain', 'crochet christmas ornament', 'crochet star', 'crochet angel',
              'crochet blanket baby', 'crochet tea cosy', 'crochet egg cosy', 'crochet bath mat',
              'crochet rug', 'crochet pillow', 'crochet applique', 'crochet edging',
              'crochet collar', 'crochet purse', 'crochet tote bag', 'crochet market bag',
              'crochet amigurumi', 'crochet jellyfish', 'crochet octopus', 'crochet cat',
              'crochet dog', 'crochet mushroom', 'crochet cactus', 'crochet bunting',
              'crochet garland', 'crochet mobile', 'crochet potholders', 'crochet dishcloth',
              'crochet napkin ring', 'crochet corsage', 'crochet wrist warmers', 'crochet cowl',
              'crochet beanie', 'crochet bonnet', 'crochet bib', 'crochet booties',
              'crochet baby hat', 'crochet baby dress', 'crochet swimsuit', 'crochet belt'],
    'patterns': ['crochet pattern', 'crochet chart', 'crochet diagram', 'filet crochet pattern',
                 'crochet pattern book', 'encyclopedia of needlework crochet', 'crochet instructions',
                 'crochet symbol chart', 'tunisian crochet pattern', 'crochet magazine',
                 'crochet pattern vintage', 'crochet lace pattern', 'irish crochet pattern',
                 'crochet edging pattern', 'crochet stitch pattern', 'crochet pattern doily',
                 'crochet pattern chart', 'crochet pattern blanket', 'crochet pattern book 1920',
                 'crochet work pattern', 'crochet pattern illustration', 'crochet pattern page'],
}


def load_shop():
    with open(SHOP, encoding='utf-8') as f:
        return json.load(f)


def save_shop(shop):
    with open(SHOP, 'w', encoding='utf-8') as f:
        json.dump(shop, f, ensure_ascii=False, indent=1)
        f.write('\n')


def existing_keys(shop):
    keys = set()
    for p in shop.get('products', []):
        if p.get('src_key'):
            keys.add(p['src_key'])
        if p.get('image'):
            keys.add('img:' + p['image'])
    return keys


def unique_name(shop, cat, name):
    taken = {p['name'] for p in shop.get('products', []) if p.get('category') == cat}
    if name not in taken:
        return name
    n = 2
    while '%s (%s)' % (name, ar_num(n)) in taken:
        n += 1
    return '%s (%s)' % (name, ar_num(n))


def add_items(shop, candidates, per_cat_limit, budget):
    keys = existing_keys(shop)
    added = 0
    counts = {}
    for p in shop.get('products', []):
        counts[p.get('category')] = counts.get(p.get('category'), 0) + 1
    for item in candidates:
        if added >= budget:
            break
        if item['src_key'] in keys or 'img:' + item['image'] in keys:
            continue
        cat = item['category']
        if counts.get(cat, 0) >= per_cat_limit:
            continue
        item['name'] = unique_name(shop, cat, item['name'])
        shop.setdefault('products', []).append(item)
        keys.add(item['src_key'])
        keys.add('img:' + item['image'])
        counts[cat] = counts.get(cat, 0) + 1
        added += 1
    return added, counts


def harvest(cats, per_cat_limit, budget, pool_path=None):
    """يرجّع قائمة عناصر مرشحة."""
    out = []
    if pool_path:
        raw = json.load(open(pool_path, encoding='utf-8'))
        for entry in raw.get('items', raw if isinstance(raw, list) else {}).values():
            item = commons_item(entry)
            if item:
                out.append(item)
        return out
    day = date.today().toordinal()
    for cat in cats:
        terms = TERMS_BY_CAT[cat]
        if cat == 'patterns':
            # الباترون-لقطعة بيتولد من صور قطع جاهزة، فبنلف على كلماتها كمان
            terms = TERMS_BY_CAT['patterns'] + TERMS_BY_CAT['ready']
        # ترتيب البداية بيتغير كل يوم عشان كل يوم يجيب من مكان مختلف
        start = day % len(terms)
        for i in range(len(terms)):
            term = terms[(start + i) % len(terms)]
            deep = 3 if cat == 'patterns' else 2
            for raw in commons_search(term, limit=60, pages=deep):
                item = commons_item(raw)
                if not item:
                    continue
                if item['category'] == cat:
                    out.append(item)
                elif cat == 'patterns' and item['category'] == 'ready':
                    out.append(as_pattern_item(item))
            for raw in openverse_search(term, limit=20):
                item = openverse_item(raw)
                if not item:
                    continue
                if item['category'] == cat:
                    out.append(item)
                elif cat == 'patterns' and item['category'] == 'ready':
                    out.append(as_pattern_item(item))
            have = len({i['src_key'] for i in out if i['category'] == cat})
            print('  %s: %s -> %d مرشح' % (cat, term, have), flush=True)
            if have >= per_cat_limit:
                break
    return out


def revalidate(shop):
    """يعيد فحص كل العناصر الموجودة بالفلتر الجديد ويشيل اللي مش مطابق."""
    prods = shop.get('products', [])
    titles = [p['src_key'].split(':', 1)[1] for p in prods
              if str(p.get('src_key', '')).startswith('commons:')]
    meta = {}
    for i in range(0, len(titles), 40):
        d = http_json(COMMONS, {'action': 'query', 'titles': '|'.join(titles[i:i + 40]),
                                'prop': 'imageinfo|categories',
                                'iiprop': 'url|extmetadata|size|mime', 'iiurlwidth': '800',
                                'cllimit': 'max'}, min_gap=1.0)
        for pid, page in d.get('query', {}).get('pages', {}).items():
            ii = page.get('imageinfo')
            if ii:
                meta[page['title']] = {'title': page['title'], 'info': ii[0],
                                       'cats': [c['title'] for c in page.get('categories', [])]}
    kept, dropped = [], 0
    for p in prods:
        key = str(p.get('src_key', ''))
        if not key.startswith('commons:'):
            dropped += 1          # مش بنقدر نتحقق من مصدر تاني أوفلاين
            continue
        raw = meta.get(key.split(':', 1)[1])
        item = commons_item(raw) if raw else None
        if not item:
            dropped += 1
            continue
        p.update({'category': item['category'], 'name': item['name'],
                  'description': item['description'], 'kind': item['kind'],
                  'image': item['image'], 'licence': item['licence'],
                  'licence_url': item['licence_url'], 'author': item['author'],
                  'source_url': item['source_url']})
        kept.append(p)
    used = set()
    for p in kept:
        if (p['category'], p['name']) in used:
            n = 2
            while (p['category'], '%s (%s)' % (p['name'], ar_num(n))) in used:
                n += 1
            p['name'] = '%s (%s)' % (p['name'], ar_num(n))
        used.add((p['category'], p['name']))
    shop['products'] = kept
    save_shop(shop)
    counts = {}
    for p in kept:
        counts[p['category']] = counts.get(p['category'], 0) + 1
    print('revalidate: kept %d, dropped %d, %s' % (len(kept), dropped, json.dumps(counts, ensure_ascii=False)),
          flush=True)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fill', type=int, default=0, help='خلي كل قسم يوصل للعدد ده')
    ap.add_argument('--daily', type=int, default=0, help='أضف لحد العدد ده عنصر جديد لكل قسم')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--revalidate', action='store_true', help='أعد فحص العناصر الموجودة بالفلتر الجديد')
    ap.add_argument('--from-pool')
    args = ap.parse_args()

    shop = load_shop()
    changed = False
    for p in shop.get('products', []):
        clean = norm_image(p.get('image', ''))
        if clean != p.get('image'):
            p['image'] = clean
            changed = True
    if changed:
        save_shop(shop)
    cats = [c['id'] for c in shop.get('categories', [])]
    counts = {}
    for p in shop.get('products', []):
        counts[p.get('category')] = counts.get(p.get('category'), 0) + 1
    if args.revalidate:
        counts = revalidate(shop)
        if not (args.fill or args.daily):
            return 0
    if args.report:
        print(json.dumps(counts, ensure_ascii=False))
        return 0
    if not args.fill and not args.daily:
        print('مفيش مطلوب. استخدم --fill أو --daily.')
        return 0

    if args.fill:
        target = args.fill
        for cat in cats:
            need = target - counts.get(cat, 0)
            if need <= 0:
                continue
            print('بنعبّي %s: محتاج %d' % (cat, need), file=sys.stderr)
            cands = harvest([cat], target + 40, need + 30, args.from_pool)
            added, counts = add_items(shop, cands, target, need)
            print('  اتضاف %d — الإجمالي %d' % (added, counts.get(cat, 0)), file=sys.stderr)
            save_shop(shop)
    if args.daily:
        for cat in cats:
            cands = harvest([cat], counts.get(cat, 0) + args.daily + 5, args.daily, args.from_pool)
            added, counts = add_items(shop, cands, 10 ** 6, args.daily)
            print('%s: +%d' % (cat, added), file=sys.stderr)
        save_shop(shop)

    counts = {}
    for p in shop.get('products', []):
        counts[p.get('category')] = counts.get(p.get('category'), 0) + 1
    kinds = {}
    for p in shop.get('products', []):
        if p.get('category') == 'patterns':
            kinds[p.get('kind', 'pattern_image')] = kinds.get(p.get('kind', 'pattern_image'), 0) + 1
    print(json.dumps({'counts': counts, 'patterns_breakdown': kinds,
                      'total': len(shop.get('products', []))}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
