import re,json
from html.parser import HTMLParser
from pipeline.bulk_sources import BULK
class Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,s):
        if s.strip():self.parts.append(s.strip())
for p in sorted(BULK.glob('school_current_*.html')):
    parser=Text();parser.feed(p.read_text(encoding='utf-8'))
    lines=parser.parts
    print('\n',p.name)
    for i,s in enumerate(lines):
        if re.search(r'^(Nama|Alamat|Status|Bentuk Pendidikan|Tanggal|Tgl|SK Operasional|Aktif|Tidak Aktif|NPSN|Kelurahan|Desa)|2026|2025',s) and len(s)<500:
            print(' | '.join(lines[max(0,i-1):i+3])[:500])
