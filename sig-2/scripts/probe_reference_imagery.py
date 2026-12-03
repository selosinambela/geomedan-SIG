"""Probe reference imagery, preserving metadata and evidence of real pixels (not control points)."""
import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

from pipeline.config import REF

BIG = 'https://geoservices.big.go.id/raster/rest/services/IMAGERY'
ESRI = 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer'
SITES = {'pusat': (98.675, 3.595), 'utara': (98.683, 3.772), 'selatan': (98.675, 3.505)}
SERVICES = ('FU_2011_KotaMedan', 'CTSRT_2019_SUMUT2', 'CTSRT_2019_SUMUT1', 'CTSRT_2018_SUMATERA')


def query(url, **params):
    return url + '?' + urlencode(params)


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'GeoMedan-SIG/2.0 research'}), timeout=25) as response:
        return response.read()


def attempt(url, handler=json.loads):
    result = {'url': url}
    try:
        body = download(url)
        result.update(sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), value=handler(body))
    except (OSError, URLError, ValueError) as error:
        result['error'] = str(error)
    return result


def raster(body):
    with Image.open(io.BytesIO(body)) as source:
        rgba = source.convert('RGBA')
        alpha = rgba.getchannel('A').histogram()
        return {'width': rgba.width, 'height': rgba.height, 'mode': source.mode,
                'opaque_pixels': sum(alpha[1:]), 'unique_rgb_values_per_channel':
                    [sum(bool(count) for count in ch.histogram()) for ch in rgba.split()[:3]]}


def big(site, xy, name):
    lon, lat = xy
    extent = ','.join(f'{v:.6f}' for v in (lon-.001, lat-.001, lon+.001, lat+.001))
    root = f'{BIG}/{name}/ImageServer'
    archive = REF/'bulk'/f'big_{name}.json'
    body = archive.read_bytes()
    manifest = json.loads((archive.with_suffix('.json.manifest.json')).read_bytes())
    if hashlib.sha256(body).hexdigest() != manifest['sha256']:
        raise ValueError(f'BIG metadata hash mismatch: {archive.name}')
    service = json.loads(body)
    bounds = service['extent']
    in_extent = bounds['xmin'] <= lon <= bounds['xmax'] and bounds['ymin'] <= lat <= bounds['ymax']
    result = {'site': site, 'coordinates': xy, 'source': name, 'metadata_url': manifest['source_url'],
              'metadata_sha256': manifest['sha256'], 'source_description': service['serviceDescription'],
              'pixel_size_deg': service['pixelSizeX'], 'inside_service_extent': in_extent}
    if in_extent:
        result['export'] = attempt(query(root+'/exportImage', bbox=extent, bboxSR=4326,
                                         imageSR=4326, size='512,512', format='png', f='image'), raster)
        result['iteminfo'] = attempt(query(root+'/info/iteminfo', f='pjson'))
        result['identify'] = attempt(query(root+'/identify', geometry=f'{lon},{lat}',
                                           geometryType='esriGeometryPoint', returnGeometry='false',
                                           returnCatalogItems='true', f='pjson'))
    return result


def esri(site, xy):
    lon, lat = xy
    url = query(ESRI+'/identify', geometry=f'{lon},{lat}', geometryType='esriGeometryPoint',
                sr=4326, layers='all', tolerance=1,
                mapExtent=f'{lon-.001},{lat-.001},{lon+.001},{lat+.001}',
                imageDisplay='1024,1024,96', returnGeometry='false', f='pjson')

    def describe(body):
        result = json.loads(body)
        return [r['attributes'] for r in result.get('results', []) if r['layerName'] == 'World Imagery']

    return {'site': site, 'coordinates': xy, 'source': 'Esri World Imagery', **attempt(url, describe)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default=REF/'imagery_screening.json', type=lambda path: REF.parent.parent/path)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=7) as pool:
        jobs = [pool.submit(big, site, xy, name) for site, xy in SITES.items() for name in SERVICES]
        jobs += [pool.submit(esri, site, xy) for site, xy in SITES.items()]
        records = [job.result() for job in jobs]
    data = {'utc': datetime.now(timezone.utc).isoformat(), 'crs': 'EPSG:4326',
            'purpose': 'Uji akses, isi raster dan metadata di lokasi uji; bukan verifikasi titik homolog.',
            'records': records}
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    for r in records:
        value = r.get('export', r).get('value')
        print(r['site'], r['source'], value or r.get('export', r).get('error') or '-')


if __name__ == '__main__':
    main()
