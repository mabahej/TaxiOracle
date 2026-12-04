"""Download official TLC Yellow Taxi Parquet files and map boundaries.

Usage:
    python download_data.py --profile quick
    python download_data.py --profile full
    python download_data.py --profile quick --skip-geo
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from zipfile import ZipFile
from src.config import PROFILES, RAW_DIR, REF_DIR

HOST = 'https://d37ci6vzurychx.cloudfront.net'


def fetch(url: str, dest: Path, retries: int = 3) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 1024:
        print(f'[CACHE] {dest.name} ({dest.stat().st_size / 1024 / 1024:.1f} MiB)')
        return
    temp = dest.with_name(dest.name + '.part')
    for attempt in range(1, retries + 1):
        try:
            print(f'[DOWNLOAD] {dest.name} (attempt {attempt}/{retries})')
            req = urllib.request.Request(url, headers={'User-Agent': 'TaxiOracleAcademicProject/1.0'})
            with urllib.request.urlopen(req, timeout=120) as resp, temp.open('wb') as out:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
            if temp.stat().st_size < 1024:
                raise OSError(f'Unusually small file: {dest.name}')
            temp.replace(dest)
            print(f'[OK] {dest.stat().st_size / 1024 / 1024:.1f} MiB')
            return
        except Exception as err:
            temp.unlink(missing_ok=True)
            print(f'[RETRY] {err}', file=sys.stderr)
            if attempt >= retries:
                raise
            time.sleep(attempt * 2)


def build_geojson(zip_path: Path, target: Path) -> None:
    try:
        import geopandas as gpd
    except ImportError:
        print('[NOTE] Install geopandas for the real choropleth map: pip install geopandas')
        return
    unzip_to = REF_DIR / 'taxi_zones_shp'
    unzip_to.mkdir(parents=True, exist_ok=True)
    with ZipFile(zip_path) as z:
        z.extractall(unzip_to)
    candidates = list(unzip_to.rglob('*.shp'))
    if not candidates:
        raise RuntimeError('No .shp found in official taxi zone archive')
    zones = gpd.read_file(candidates[0]).to_crs(epsg=4326)
    if 'LocationID' not in zones.columns:
        raise ValueError('The taxi zones shapefile has no LocationID column')
    zones['LocationID'] = zones['LocationID'].astype(int)
    target.write_text(zones.to_json(), encoding='utf-8')
    print(f'[MAP] {len(zones)} zone polygons saved to {target}')


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument('--profile', choices=PROFILES, default='quick')
    p.add_argument('--skip-geo', action='store_true')
    args = p.parse_args()
    profile = PROFILES[args.profile]
    for month in profile.months:
        filename = f'yellow_tripdata_{month}.parquet'
        fetch(f'{HOST}/trip-data/{filename}', RAW_DIR / filename)
    fetch(f'{HOST}/misc/taxi_zone_lookup.csv', REF_DIR / 'taxi_zone_lookup.csv')
    if not args.skip_geo:
        zip_path = REF_DIR / 'taxi_zones.zip'
        fetch(f'{HOST}/misc/taxi_zones.zip', zip_path)
        build_geojson(zip_path, REF_DIR / 'taxi_zones.geojson')
    print('\nTéléchargement terminé. Prochaine étape : python train.py --profile', args.profile)


if __name__ == '__main__':
    main()
