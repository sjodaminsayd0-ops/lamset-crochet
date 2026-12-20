#!/usr/bin/env python3
"""يجلب أحدث فيديوهات قناة لمسة كروشيه من خلاصة RSS ويكتب videos.json ثم يعيد بناء الصفحات.

يعمل من غير أي مكتبة خارجية. لو الجلب فشل، الملفات ما بتتغيرش والبرنامج بيرجع بكود خطأ.
"""
import json, pathlib, subprocess, sys, urllib.request
import xml.etree.ElementTree as ET

FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=UCnpnabjma5wpNnXUlW4blkg'
CHANNEL_URL = 'https://www.youtube.com/@lamset.crochet'
UA = {'User-Agent': 'LamsetCrochetSite/1.0 (+https://github.com/sjodaminsayd0-ops/lamset-crochet)'}
NS = {'a': 'http://www.w3.org/2005/Atom',
      'yt': 'http://www.youtube.com/xml/schemas/2015',
      'media': 'http://search.yahoo.com/mrss/'}


def fetch():
    req = urllib.request.Request(FEED, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()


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
    try:
        data = parse(fetch())
    except Exception as exc:  # شبكة، أو خلاصة غير متاحة، أو XML غير متوقع
        print(f'تعذّر جلب الخلاصة: {exc}', file=sys.stderr)
        return 1
    if not data['videos']:
        print('الخلاصة رجعت من غير أي فيديو، مش هكتب حاجة.', file=sys.stderr)
        return 1
    if data != old:
        target.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f"تم تحديث videos.json بعدد {len(data['videos'])} فيديو، الأحدث: {data['videos'][0]['id']}")
    else:
        print(f"مفيش تغيير في الفيديوهات ({len(data['videos'])} فيديو).")
    subprocess.run([sys.executable, 'build.py'], cwd=root, check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
