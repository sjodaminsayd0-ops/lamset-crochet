#!/usr/bin/env python3
"""يجلب أحدث فيديوهات قناة لمسة كروشيه من خلاصة RSS ويكتب videos.json ثم يعيد بناء الصفحات.

بيحاول الجلب ٣ مرات بفاصل قصير قبل ما يستسلم، لأن يوتيوب بيرجّع 503 أحيانًا لسيرفرات GitHub.
لو الخلاصة مش متاحة بعد كل المحاولات، بيسيب videos.json زي ما هو وبيخرج بنجاح مع سطر واضح
في اللوج، عشان الوركفلو ميفضلش يفشل كل يوم بسبب مشكلة من عند يوتيوب.
ومفيش كتابة لقائمة فاضية أو ناقصة في أي حالة.
"""
import json
import pathlib
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=UCnpnabjma5wpNnXUlW4blkg'
CHANNEL_URL = 'https://www.youtube.com/@lamset.crochet'
HEADERS = {
    'User-Agent': 'LamsetCrochetSite/1.0 (+https://github.com/sjodaminsayd0-ops/lamset-crochet)',
    'Accept': 'application/atom+xml, application/xml;q=0.9, text/xml;q=0.8, */*;q=0.7',
    'Accept-Language': 'ar,en;q=0.8',
}
ATTEMPTS = 3
BACKOFF = [5, 20]
NS = {'a': 'http://www.w3.org/2005/Atom',
      'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}


def annotate(level, message):
    """سطر بيظهر في ملخص تشغيل الوركفلو (Annotations) مش بس في اللوج، عشان الوقفة متبقاش صامتة."""
    print('::%s::%s' % (level, message))


def fetch():
    last = None
    for attempt in range(1, ATTEMPTS + 1):
        req = urllib.request.Request(FEED, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read()
        except Exception as exc:
            last = exc
            print('محاولة %d من %d فشلت: %s' % (attempt, ATTEMPTS, exc), file=sys.stderr)
            if attempt < ATTEMPTS:
                time.sleep(BACKOFF[min(attempt - 1, len(BACKOFF) - 1)])
    raise last


def parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    videos = []
    for e in root.findall('a:entry', NS):
        vid = (e.findtext('yt:videoId', default='', namespaces=NS) or '').strip()
        title = (e.findtext('a:title', default='', namespaces=NS) or '').strip()
        published = (e.findtext('a:published', default='', namespaces=NS) or '').strip()
        if not vid or not title:
            continue
        videos.append({'id': vid, 'title': title, 'published': published})
    videos.sort(key=lambda v: v['published'], reverse=True)
    return {
        'channel': {
            'title': (root.findtext('a:title', default='', namespaces=NS) or '').strip(),
            'id': (root.findtext('yt:channelId', default='', namespaces=NS) or '').strip(),
            'url': CHANNEL_URL,
        },
        'videos': videos,
    }


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    target = root / 'videos.json'
    old = None
    if target.exists():
        try:
            old = json.loads(target.read_text(encoding='utf-8'))
        except Exception:
            old = None
    old_videos = (old or {}).get('videos') or []

    try:
        data = parse(fetch())
    except Exception as exc:
        msg = ('الخلاصة مش متاحة دلوقتي (%s). سايب videos.json زي ما هو (%d فيديو) - '
               'قائمة الفيديوهات على الموقع ممكن تكون قديمة لحد ما الجلب ينجح.' % (exc, len(old_videos)))
        print(msg, file=sys.stderr)
        annotate('warning', msg)
        return 0

    if not data['videos']:
        msg = ('الخلاصة رجعت من غير أي فيديو، مش هكتب حاجة، وسايب الملف زي ما هو (%d فيديو) - '
               'قائمة الفيديوهات على الموقع ممكن تكون قديمة.' % len(old_videos))
        print(msg, file=sys.stderr)
        annotate('warning', msg)
        return 0

    if len(data['videos']) < len(old_videos):
        msg = ('الخلاصة رجعت بـ%d فيديو بس بدل %d، غالبًا رد ناقص، فمش هكتب حاجة وسايب الملف زي ما هو - '
               'قائمة الفيديوهات على الموقع ممكن تكون قديمة.' % (len(data['videos']), len(old_videos)))
        print(msg, file=sys.stderr)
        annotate('warning', msg)
        return 0

    if data != old:
        target.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print('تم تحديث videos.json بعدد %d فيديو، الأحدث: %s' % (len(data['videos']), data['videos'][0]['id']))
    else:
        print('مفيش تغيير في الفيديوهات (%d فيديو).' % len(data['videos']))
    subprocess.run([sys.executable, 'build.py'], cwd=root, check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
