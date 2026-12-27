"""Check the shopping area independently of the upstream national total."""
import argparse
import json
import math
from pathlib import Path
import sys

from shapely.geometry import Polygon, Point

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.extra import csv_bytes, deliver
from tools.revised_points import EXTRA, addition_id, evidence, read
from tools.revised_summary import COLUMNS, REV
from tools.verify import distance, expect


def audit(write):
    key = '95918776'
    obj = json.loads((HERE/'block.json').read_text())['ways'][key]
    geometry = Polygon(obj['coordinates'])
    expect(geometry.is_valid and obj['name'] == 'Chichiri Mall' and obj['version'] == 9, 'Mall site')
    # The tenant is on the grounds, not known to be inside the main building.
    ref = geometry.centroid
    p = dict(brand='kfc', country='MW', city='Blantyre', address='Chichiri Shopping Mall',
             name='KFC · Chichiri', source='osm', source_id='way/'+key, precision='block',
             lat=f'{ref.y:.7f}', lon=f'{ref.x:.7f}', review_id='MW-Chichiri', flags='fieldcheck|block|check',
             url='https://iconproperties.mw/eris-icon-properties-commit-to-improving-malawis-cities-landscape/',
             second_url='https://www.faceofmalawi.com/2022/06/16/kfc-opens-new-restaurant-at-chichiri-shopping-mall/'
                        '|https://www.unionbuildingcontractors.com/projects/kfc-restaurant-building'
                        '|https://www.openstreetmap.org/way/'+key,
             reason='业主公告和当地报道确认 2022 年开设汽车餐厅。取商场商业地块中心，未定位到独立店面或入口，当前营业状态待查。',
             basis='业主开业公告、承建商项目记录及 OSM 商业地块', action='add',
             review_file='sources/field/dec_mw/README.md')
    p['radius_m'] = str(math.ceil(max(1000*distance(p, dict(lat=y, lon=x)) for x, y in obj['coordinates'])))
    p['id'] = addition_id(p)
    evidence(p)
    expect(geometry.contains(Point(float(p['lon']), float(p['lat']))) and int(p['radius_m']) < 220, 'Block')
    mw = [q for q in read(REV/'stops.csv', COLUMNS) if q['country']=='MW' and q['brand']=='kfc']
    nearest = min(distance(p, old) for old in mw)
    expect(len(mw) == 3 and 2.8 < nearest < 3.6, 'Blantyre baseline')
    deliver(HERE/'extra.csv', csv_bytes(EXTRA, [p]), write)
    print('Chichiri Mall:', p['id'], 'radius', p['radius_m'], 'm, nearest previous', round(nearest,3), 'km')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    audit(parser.parse_args().write)
