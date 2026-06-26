import re

with open(r'c:\Users\esteb_9qwvhb8\Downloads\BakkyTrack test\gamepad\ps4\base.svgz', 'rt', encoding='utf-8') as fp:
    content = fp.read()

paths = re.findall(r'<path[^>]+fill=\"(#[0-9a-fA-F]{3,6})\"[^>]+d=\"([^\"]+)\"[^>]*>', content)
paths2 = re.findall(r'<path[^>]+style=\"[^\"]*fill:(#[0-9a-fA-F]{3,6})[^\"]*\"[^>]+d=\"([^\"]+)\"[^>]*>', content)

for c, d in paths + paths2:
    if c.upper() in ['#13161F', '#10111A', '#0A0A0A', '#0F0F0F', '#1F1F1F']:
        print(f'{c.upper()} size: {len(d)}')
