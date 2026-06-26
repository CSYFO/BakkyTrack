import re
with open(r'c:\Users\esteb_9qwvhb8\Downloads\BakkyTrack test\gamepad\ps4\base.svgz', 'rt', encoding='utf-8') as fp:
    content = fp.read()
paths = re.findall(r'<path[^>]+fill=\"(#[0-9a-fA-F]{3,6})\"[^>]+d=\"([^\"]+)\"[^>]*>', content)
paths2 = re.findall(r'<path[^>]+style=\"[^\"]*fill:(#[0-9a-fA-F]{3,6})[^\"]*\"[^>]+d=\"([^\"]+)\"[^>]*>', content)
for c, d in paths + paths2:
    if c.upper() in ['#0B0B0F', '#1A1A1A', '#080808', '#0D0E13', '#121212']:
        print(f'{c.upper()} path size: {len(d)}, d preview: {d[:50]}')
