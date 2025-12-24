import urllib.request
import ssl

ssl._create_default_https_context = ssl._create_unverified_context
headers = {'User-Agent': 'Mozilla/5.0'}

updates = {
    'curd.jpg': 'https://images.unsplash.com/photo-1571212515416-f223d6385720?w=400',
    'cheese.jpg': 'https://images.unsplash.com/photo-1486297678162-eb2a19b0a32d?w=400',
    'ghee.jpg': 'https://images.unsplash.com/photo-1631377307138-93019624d33c?w=400',
    'sugar.jpg': 'https://images.unsplash.com/photo-1514517521153-1be72277b32f?w=400',
    'flour.jpg': 'https://images.unsplash.com/photo-1628088062854-d1870b4553da?w=400',
    'dal.jpg': 'https://images.unsplash.com/photo-1596040033229-a9821ebd058d?w=400',
}

for name, url in updates.items():
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as r:
            with open(f'static/{name}', 'wb') as f:
                f.write(r.read())
        print(f'✓ {name}')
    except Exception as e:
        print(f'✗ {name}: {e}')

print('\n✅ Updated! Refresh browser with Ctrl+F5')
