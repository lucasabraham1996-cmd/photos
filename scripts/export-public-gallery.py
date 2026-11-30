#!/usr/bin/env python3
"""Build a complete public gallery snapshot; never export administrative tabs."""
import csv
import io
import json
import urllib.parse
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = 'https://docs.google.com/spreadsheets/d/e/2PACX-1vQvPPaZazUa43TBu127nq74y-UMDRRMKdQpOCWOWT6cc5YnsRwcTrzGA7NYM-QbYEnFSkMbdkgkaOn8/pub?output=csv'
NATIVE = 'https://docs.google.com/spreadsheets/d/1peZ5Mf2T_3H1n9UOts7H2u9XQ_osMOgT3mg1Ax7VBaE/export?format=csv'

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read().decode('utf-8-sig')

def sheet_rows(tab):
    gid = str(tab['gid'])
    errors = []
    for url in (PUBLISHED + '&gid=' + gid, NATIVE + '&gid=' + gid):
        try:
            rows = list(csv.reader(io.StringIO(get(url))))
            if len(rows) < 2 or not any('foto' in str(v).lower() for v in rows[0]):
                raise ValueError('Unexpected photo sheet structure')
            headers = rows[0]
            # Las galerías recientes tienen atributos por foto en J/K.
            # Si un CSV publicado quedó con el esquema anterior, probar el
            # export nativo antes de publicarlo como si fuera un catálogo nuevo.
            # Todas las galerías tienen ahora columnas dedicadas para fotos
            # gratuitas y promociones, incluso las históricas. Si el CSV
            # publicado está atrasado, intentar el export nativo actualizado.
            normalized = {str(h).strip().casefold() for h in headers}
            if not {'foto gratuita', 'promociones'}.issubset(normalized):
                raise ValueError('El CSV todavía no incluye Foto gratuita y Promociones (columnas J/K)')
            converted = []
            for row in rows[1:]:
                record = {}
                for i, value in enumerate(row):
                    record['Col ' + str(i + 1)] = value
                    if i < len(headers) and headers[i].strip():
                        record[headers[i].strip()] = value
                converted.append(record)
            free_count = sum(str(row.get('Foto gratuita', '')).strip().casefold() in ('sí', 'si', 'yes', 'true', '1', 'x') for row in converted)
            promo_count = sum(bool(str(row.get('Promociones', '')).strip()) for row in converted)
            print('Photo tab', gid, 'rows', len(converted), 'free', free_count, 'promotions', promo_count, flush=True)
            return {'name':tab['name'], 'hidden':bool(tab['hidden']), 'publishedAt':tab.get('publishedAt', ''), 'rows':converted}
        except Exception as error:
            errors.append(type(error).__name__ + ': ' + str(error)[:120])
    raise RuntimeError('Photo tab ' + gid + ' could not be read: ' + '; '.join(errors))

# Read only public storefront controls; never export orders, secrets or administrative tabs.
CONTROL_GID = '2026113001'
CONTROL_HEADERS = ['Álbum / partido', 'Estado original', 'Estado nuevo', 'Descuento directo %', 'Precio álbum completo 
    manifest = json.loads((ROOT/'scripts/gallery-source-manifest.json').read_text(encoding='utf-8'))
    assert len(manifest) >= 40 and len({tab['gid'] for tab in manifest}) == len(manifest) and all(not tab['name'].startswith('__') for tab in manifest)
    with ThreadPoolExecutor(max_workers=4) as pool:
        albums = list(pool.map(sheet_rows, manifest))
    assert len(albums) == len(manifest)
    assert sum(len(a['rows']) for a in albums) > 100
    # If controls were previously active, never replace them silently after a failed read.
    old_path = ROOT/'gallery-snapshot.json'
    try:
        controls = load_controls()
    except Exception as error:
        previous = json.loads(old_path.read_text(encoding='utf-8')) if old_path.exists() else {}
        if previous.get('controlAppLoaded'):
            raise
        print('CONTROL APP not yet accessible; keeping original gallery settings:', error, flush=True)
        controls = None
    if controls is not None:
        albums = [apply_controls(album, controls) for album in albums]
        print('CONTROL APP loaded:', len(controls), 'rows', flush=True)
    output = {'ok':True,'albums':albums,'controlAppLoaded':controls is not None}
    (ROOT/'gallery-snapshot.json').write_text(json.dumps(output, ensure_ascii=False, separators=(',',':')), encoding='utf-8')
    print('Complete gallery snapshot:', len(albums), 'sheets', flush=True)

if __name__ == '__main__': export()
, 'Cupón adicional', 'Categorías']

def album_key(name):
    import re
    return re.sub(r'\s[-–—]\s(Escuelita|Participando)
    manifest = json.loads((ROOT/'scripts/gallery-source-manifest.json').read_text(encoding='utf-8'))
    assert len(manifest) >= 40 and len({tab['gid'] for tab in manifest}) == len(manifest) and all(not tab['name'].startswith('__') for tab in manifest)
    with ThreadPoolExecutor(max_workers=4) as pool:
        albums = list(pool.map(sheet_rows, manifest))
    assert len(albums) == len(manifest)
    assert sum(len(a['rows']) for a in albums) > 100
    output = {'ok':True,'albums':albums}
    (ROOT/'gallery-snapshot.json').write_text(json.dumps(output, ensure_ascii=False, separators=(',',':')), encoding='utf-8')
    print('Complete gallery snapshot:', len(albums), 'sheets', flush=True)

if __name__ == '__main__': export()
, '', name.split(':')[0], flags=re.I).strip()

def load_controls():
    errors = []
    for url in (PUBLISHED + '&gid=' + CONTROL_GID, NATIVE + '&gid=' + CONTROL_GID):
        try:
            rows = list(csv.reader(io.StringIO(get(url))))
            if not rows or rows[0][:7] != CONTROL_HEADERS:
                raise ValueError('Unexpected CONTROL APP headers')
            controls = {}
            for row in rows[1:]:
                row = (row + [''] * 7)[:7]
                name, _, state, discount, price, coupon, _ = [v.strip() for v in row]
                if not name:
                    continue
                if name in controls:
                    raise ValueError('Duplicate control row: ' + name)
                if state and state not in ('PUBLICADO', 'ARCHIVADO'):
                    raise ValueError('Invalid album state: ' + name)
                if discount:
                    if not discount.isdigit() or not 0 <= int(discount) <= 90:
                        raise ValueError('Discount must be an integer from 0 to 90: ' + name)
                if price:
                    # Google Sheets may export group separators in displayed values.
                    price = price.replace('.', '').replace(' ', '')
                    if not price.isdigit() or not 0 < int(price) <= 100000000:
                        raise ValueError('Invalid full album price: ' + name)
                if coupon:
                    import re
                    match = re.fullmatch(r'([A-Za-z0-9]{2,32}?)([1-9][0-9]?)%', coupon)
                    if not match or int(match.group(2)) > 90:
                        raise ValueError('Invalid coupon: ' + name)
                controls[name] = dict(state=state, discount=discount, price=price, coupon=coupon)
            if 'TODOS' not in controls:
                raise ValueError('Missing TODOS row')
            return controls
        except Exception as error:
            errors.append(str(error)[:200])
    raise RuntimeError('CONTROL APP unavailable: ' + '; '.join(errors))

def apply_controls(album, controls):
    import re
    specific = controls.get(album_key(album['name']), {})
    general = controls.get('TODOS', {})
    def setting(key):
        return specific.get(key) or general.get(key) or ''
    state = specific.get('state', '')
    if state:
        album['hidden'] = state == 'ARCHIVADO'
    price = setting('price')
    if price and album['rows']:
        album['rows'][0]['Album completo'] = price
        album['rows'][0]['Col 5'] = price
    discount, coupon = setting('discount'), setting('coupon')
    if discount != '' or coupon:
        for row in album['rows']:
            # Preserve existing codes and replace only the direct percentage when specified.
            entries = [v.strip() for v in re.split(r'[;,\n|]+', str(row.get('Promociones', ''))) if v.strip()]
            if discount != '':
                entries = [v for v in entries if not re.fullmatch(r'\d{1,3}(?:[.,]\d+)?\s*%', v)]
                if int(discount):
                    entries.append(discount + '%')
            if coupon and coupon.upper() not in [v.replace(' ', '').upper() for v in entries]:
                entries.append(coupon)
            value = '; '.join(entries)
            row['Promociones'] = value
            row['Col 11'] = value
    return album

def export():
    manifest = json.loads((ROOT/'scripts/gallery-source-manifest.json').read_text(encoding='utf-8'))
    assert len(manifest) >= 40 and len({tab['gid'] for tab in manifest}) == len(manifest) and all(not tab['name'].startswith('__') for tab in manifest)
    with ThreadPoolExecutor(max_workers=4) as pool:
        albums = list(pool.map(sheet_rows, manifest))
    assert len(albums) == len(manifest)
    assert sum(len(a['rows']) for a in albums) > 100
    output = {'ok':True,'albums':albums}
    (ROOT/'gallery-snapshot.json').write_text(json.dumps(output, ensure_ascii=False, separators=(',',':')), encoding='utf-8')
    print('Complete gallery snapshot:', len(albums), 'sheets', flush=True)

if __name__ == '__main__': export()
