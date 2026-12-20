#!/usr/bin/env python3
"""ينشر غرزة واحدة من طابور الغرز إلى مكتبة الموقع، ويعيد بناء الصفحات.

الطابور فيه غرز شرحها مكتوب ومراجع مسبقًا. السكربت ما بيكتبش أي شرح بنفسه:
لو الطابور فاضي، ما بيعملش حاجة.
"""
import json, pathlib, subprocess, sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'stitches.json'
QUEUE = ROOT / 'stitches-queue.json'
LEVELS = {1: 'البداية', 2: 'الغرز الأساسية', 3: 'غرز أطول', 4: 'غرز ملمسية ومتقدمة'}


def load(path, key):
    return json.loads(path.read_text(encoding='utf-8')).get(key, [])


def main():
    if not QUEUE.exists():
        print('مفيش ملف طابور، مش هيحصل أي تغيير.')
        return 0
    queue = load(QUEUE, 'queue')
    published = load(PUB, 'stitches')
    if not queue:
        print('الطابور فاضي: مفيش غرزة جاهزة للنشر النهاردة.')
        return 0
    entry = queue.pop(0)
    entry['added'] = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    missing = [k for k in ('id', 'ar', 'en', 'level', 'uses', 'steps', 'image') if not entry.get(k)]
    if missing:
        print(f"الغرزة {entry.get('id')} ناقصة بيانات ({', '.join(missing)})، رجعت الطابور.", file=sys.stderr)
        return 1
    published.append(entry)
    published.sort(key=lambda s: (s.get('level', 9), s.get('added') or ''))
    PUB.write_text(json.dumps({'note': 'الغرز المنشورة على الموقع، مرتبة من الأسهل للأصعب.', 'stitches': published},
                              ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    QUEUE.write_text(json.dumps({'note': 'طابور الغرز الجاهزة للنشر: كل غرزة هنا شرحها مكتوب ومراجع، والنشر بيتم غرزة كل يوم.',
                                 'queue': queue}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f"تم نشر: {entry['ar']} ({entry['en']}) — المستوى {LEVELS.get(entry['level'], entry['level'])}. "
          f"باقي في الطابور: {len(queue)}.")
    subprocess.run([sys.executable, 'build.py'], cwd=ROOT, check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
