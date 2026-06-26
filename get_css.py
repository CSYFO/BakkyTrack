import urllib.request, re, json
try:
    req = urllib.request.Request('https://gamepadviewer.com/', headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as f:
        html = f.read().decode('utf-8')
        css_links = re.findall(r'<link[^>]+href="([^"]+\.css)"', html)
        print("CSS files:", css_links)
        
        # Also try to fetch the raw PS4 CSS from another known GamepadViewer branch
        urls_to_try = [
            'https://raw.githubusercontent.com/mrmcpowned/gamepadviewer/master/css/ps4.css',
            'https://raw.githubusercontent.com/mrmcpowned/gamepadviewer/master/css/ps4-white.css',
            'https://raw.githubusercontent.com/mrmcpowned/gamepadviewer/gh-pages/css/ps4.css',
            'https://cdn.jsdelivr.net/gh/mrmcpowned/gamepadviewer@master/css/ps4.css'
        ]
        
        for u in urls_to_try:
            try:
                rq = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(rq) as f2:
                    print(f"Found at {u}!")
                    with open(r'c:\Users\esteb_9qwvhb8\Downloads\BakkyTrack test\gamepad\ps4\ps4.css', 'wb') as out:
                        out.write(f2.read())
                    break
            except Exception:
                pass
except Exception as e:
    print('Error:', e)
