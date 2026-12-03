"""Download the public district lists linked by the official Medan registers."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from pipeline.bulk_sources import BULK, acquire

BASE='https://referensi.data.kemendikdasmen.go.id'
GROUPS=('dikdas','dikmen','paud')

class Regions(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls=set()

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        href=attrs.get('href','')
        if tag=='a' and 'region-link' in attrs.get('class','').split() and href.startswith('/satpen/') and urlsplit(href).path.endswith('/3'):
            self.urls.add(urljoin(BASE,href))

if __name__=='__main__':
    acquire([(f'{k}_medan.html',f'{BASE}/satpen/{k}/076000/2') for k in GROUPS])
    items=[]
    for group in GROUPS:
        parser=Regions()
        parser.feed((BULK/f'{group}_medan.html').read_text(encoding='utf-8'))
        if len(parser.urls)!=21:raise ValueError(f'{group}: expected 21 district links, got {len(parser.urls)}')
        for url in sorted(parser.urls):
            code=urlsplit(url).path.split('/')[-2]
            items.append((f'register_{group}_{code}.html',url))
    results=acquire(items)
    if any(r['status']!=200 for r in results):raise SystemExit('Incomplete registry; do not claim citywide coverage')
