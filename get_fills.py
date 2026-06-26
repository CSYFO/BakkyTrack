import re
with open(r'c:\Users\esteb_9qwvhb8\Downloads\BakkyTrack test\gamepad\ps4\base.svgz', 'rt', encoding='utf-8') as fp:
    content = fp.read()
    fills = set(re.findall(r'fill=\"(#[0-9a-fA-F]{3,6})\"', content))
    print('Fills found in base.svgz:', fills)
