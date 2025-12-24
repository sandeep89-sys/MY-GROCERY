import urllib.request
import ssl
import time

ssl._create_default_https_context = ssl._create_unverified_context

headers = {'User-Agent': 'Mozilla/5.0'}

# Using FoodiesFeed API for food images - more accurate
products = {
    'milk.jpg': 'https://foodish-api.com/images/milk.jpg',
    'curd.jpg': 'https://foodish-api.com/images/yogurt.jpg',
    'butter.jpg': 'https://foodish-api.com/images/butter.jpg',
    'cheese.jpg': 'https://foodish-api.com/images/cheese.jpg',
    'ghee.jpg': 'https://foodish-api.com/images/butter.jpg',
    'rice.jpg': 'https://foodish-api.com/images/rice.jpg',
    'flour.jpg': 'https://foodish-api.com/images/flour.jpg',
    'sugar.jpg': 'https://foodish-api.com/images/sugar.jpg',
    'dal.jpg': 'https://foodish-api.com/images/lentils.jpg',
    'oil.jpg': 'https://foodish-api.com/images/oil.jpg',
    'spices.jpg': 'https://foodish-api.com/images/spices.jpg',
    'apple.jpg': 'https://foodish-api.com/images/apple.jpg',
    'banana.jpg': 'https://foodish-api.com/images/banana.jpg',
    'orange.jpg': 'https://foodish-api.com/images/orange.jpg',
    'mango.jpg': 'https://foodish-api.com/images/mango.jpg',
    'grapes.jpg': 'https://foodish-api.com/images/grapes.jpg',
    'potato.jpg': 'https://foodish-api.com/images/potato.jpg',
    'onion.jpg': 'https://foodish-api.com/images/onion.jpg',
    'tomato.jpg': 'https://foodish-api.com/images/tomato.jpg',
    'carrot.jpg': 'https://foodish-api.com/images/carrot.jpg',
    'spinach.jpg': 'https://foodish-api.com/images/spinach.jpg',
}

# Fallback to direct URLs if API doesn't work
fallback_urls = {
    'milk.jpg': 'https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400',
    'curd.jpg': 'https://images.unsplash.com/photo-1571212515416-f223d6385a20?w=400',
    'butter.jpg': 'https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?w=400',
    'cheese.jpg': 'https://images.unsplash.com/photo-1486297678162-eb2a19b0a32d?w=400',
    'ghee.jpg': 'https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=400',
    'rice.jpg': 'https://images.unsplash.com/photo-1536304993881-ffc0212a220c?w=400',
    'flour.jpg': 'https://images.unsplash.com/photo-1627485937980-221c88ac04f9?w=400',
    'sugar.jpg': 'https://images.unsplash.com/photo-1612204047288-924d7677d164?w=400',
    'dal.jpg': 'https://images.unsplash.com/photo-1515543904379-3d757afe72e3?w=400',
    'oil.jpg': 'https://images.unsplash.com/photo-1620706857370-e1b9770e8bb1?w=400',
    'spices.jpg': 'https://images.unsplash.com/photo-1532336414038-cf19250c5757?w=400',
    'apple.jpg': 'https://images.unsplash.com/photo-1570913149827-d2ac84ab3f9a?w=400',
    'banana.jpg': 'https://images.unsplash.com/photo-1528825871115-3581a5387919?w=400',
    'orange.jpg': 'https://images.unsplash.com/photo-1582979512210-99b6a53385f9?w=400',
    'mango.jpg': 'https://images.unsplash.com/photo-1553279768-865429fa0078?w=400',
    'grapes.jpg': 'https://images.unsplash.com/photo-1596363505729-4190a9506133?w=400',
    'potato.jpg': 'https://images.unsplash.com/photo-1518977676601-b53f82aba655?w=400',
    'onion.jpg': 'https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?w=400',
    'tomato.jpg': 'https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=400',
    'carrot.jpg': 'https://images.unsplash.com/photo-1598170845058-32b9d6a5da37?w=400',
    'spinach.jpg': 'https://images.unsplash.com/photo-1576045057995-568f588f82fb?w=400',
}

print("Downloading proper product images...")
for filename in products.keys():
    url = fallback_urls.get(filename)
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            with open(f'static/{filename}', 'wb') as f:
                f.write(response.read())
        print(f'✓ {filename}')
        time.sleep(0.5)  # Small delay to avoid rate limiting
    except Exception as e:
        print(f'✗ {filename}: {str(e)[:40]}')

print('\n✅ Complete! Refresh your browser.')
