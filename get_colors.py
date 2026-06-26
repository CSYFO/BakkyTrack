import re
with open(r'c:\Users\esteb_9qwvhb8\Downloads\BakkyTrack test\gamepad\ps4\base.svgz', 'rt', encoding='utf-8') as fp:
    content = fp.read()
    
    tags = re.findall(r'<[^>]+fill=\"#[0-9a-fA-F]{3,6}\"[^>]*>', content)
    
    color_counts = {}
    for t in tags:
        match = re.search(r'fill=\"(#[0-9a-fA-F]{3,6})\"', t)
        if match:
            c = match.group(1).upper()
            color_counts[c] = color_counts.get(c, 0) + len(t)
            
    for c, v in sorted(color_counts.items(), key=lambda x: -x[1]):
        print(c, v)
