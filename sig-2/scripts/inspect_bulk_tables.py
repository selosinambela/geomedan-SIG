"""Read original XLSX cells without inferring missing values or coordinates."""
import json
import zipfile
import xml.etree.ElementTree as ET
from pipeline.bulk_sources import BULK

NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sheets(path):
    if path.suffix=='.xls':
        import xlrd
        book=xlrd.open_workbook(path)
        for sheet in book.sheets():
            rows=[]
            for i in range(sheet.nrows):
                cells={}
                for j in range(sheet.ncols):
                    n=j+1; letters=''
                    while n:n,k=divmod(n-1,26);letters=chr(65+k)+letters
                    value=sheet.cell_value(i,j)
                    if isinstance(value,float) and value.is_integer():value=int(value)
                    cells[f'{letters}{i+1}']=str(value)
                if any(cells.values()):rows.append({'row':i+1,'cells':cells})
            yield {'sheet':sheet.name,'rows':rows}
        return
    with zipfile.ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(n.itertext()) for n in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
        for name in z.namelist():
            if not name.startswith('xl/worksheets/sheet') or not name.endswith('.xml'):continue
            rows=[]
            for row in ET.fromstring(z.read(name)).findall('.//m:sheetData/m:row',NS):
                cells={}
                for c in row.findall('m:c',NS):
                    val=c.find('m:v',NS)
                    value=val.text if val is not None else ''
                    if c.get('t')=='s' and value: value=strings[int(value)]
                    elif c.get('t')=='inlineStr':value=''.join(c.find('m:is',NS).itertext())
                    cells[c.get('r')]=value
                if any(cells.values()):rows.append({'row':int(row.get('r')),'cells':cells})
            yield {'sheet':name,'rows':rows}

if __name__=='__main__':
    all_tables=[]
    for r in json.loads((BULK/'selected_resources.json').read_text(encoding='utf-8')):
        p=BULK/f"resource_{r['id']}.{r['format']}"
        if not p.exists():continue
        try:tables=list(sheets(p))
        except zipfile.BadZipFile:
            print('Non-XLSX',p.name);continue
        if not tables:
            print('No XLSX sheets',p.name,zipfile.ZipFile(p).namelist()[:8]);continue
        entry={'resource':r,'tables':tables}
        all_tables.append(entry)
        print(r['id'],r['name'],[(t['sheet'],len(t['rows'])) for t in tables])
        print(json.dumps(tables[0]['rows'][:4],ensure_ascii=False))
    (BULK/'parsed_tables.json').write_text(json.dumps(all_tables,ensure_ascii=False,indent=2),encoding='utf-8')
