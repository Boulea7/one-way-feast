"""Small adversarial and independent checks for reviews that feed the public atlas."""
from itertools import product
import json
import math

import pytest

from sources.field.dec_assignment.audit import certify, count, scenarios
from sources.field.dec_stores.map import island
from sources.field.dec_venues import audit as venues


def test_bipartite_capacity_is_exact_for_every_three_by_three_graph():
    choices = range(3)
    for mask in range(1 << 9):
        groups = [[j for j in choices if (mask >> (i*3+j)) & 1] for i in choices]
        expected = 0
        for trial in product(*[[-1, *g] for g in groups]):
            matched = [j for j in trial if j >= 0]
            if len(set(matched)) == len(matched):
                expected = max(expected, len(matched))
        assert count(groups, 3) == expected


@pytest.mark.parametrize("mate", [[0, -1], [0, 0], [1, 2], [1], [1, 0, -1]])
def test_certificate_rejects_short_reused_invalid_and_augmentable_assignments(mate):
    with pytest.raises(ValueError):
        certify([[0, 1], [0]], mate)


def test_one_to_one_border_and_duplicates():
    def row(i, lon, country='CN'):
        return dict(id=str(i), lon=str(lon), lat='0', country=country)
    data = scenarios([row(0, 179.999), row(1, 179.999), row(2, 0)],
                     [row(3, -179.999), row(4, 179.998, 'XX')])
    for r in data['radii']:
        assert (r['isolated'], r['competing'], r['paired'], r['mainland_only']) == (1, 0, 2, 1)


def test_venue_radius_is_rounded_outwards_and_rejects_a_district():
    def feature(delta):
        ring = [[0, 0], [delta, 0], [delta, delta], [0, delta], [0, 0]]
        return dict(id='test', geometry=dict(type='Polygon', coordinates=[ring]))
    p = venues.point_at(feature(.001))
    assert p == dict(lon='0.0005000', lat='0.0005000', radius_m='79')
    with pytest.raises(ValueError, match='Oversized'):
        venues.point_at(feature(.1))


def test_tianjin_decision_cannot_silently_remove_a_neighbour():
    features = venues.load_features(None)
    prior = {p['id']: p for p in venues.read(venues.ROOT/'data/revised/stops.csv')
             if p['id'] in (venues.FIRST, venues.SECOND, venues.FOURTH)}
    assert venues.withdrawal(prior, features)['id'] == venues.FIRST
    with pytest.raises(ValueError):
        venues.withdrawal({**prior, 'nearby': prior[venues.FIRST]}, features)
    prior[venues.SECOND], prior[venues.FOURTH] = prior[venues.FOURTH], prior[venues.SECOND]
    with pytest.raises(ValueError):
        venues.withdrawal(prior, features)


def test_boracay_scale_and_sources():
    raw = (island.HERE/'boracay.json').read_bytes()
    island.verify(raw)
    points = json.loads(raw)['points']
    for i, expected in enumerate([347, 100]):
        a, b = points[i:i+2]
        assert round(math.hypot(a['x'] - b['x'], a['y'] - b['y'])) == expected


@pytest.mark.parametrize('field', ['id', 'url', 'source', 'x', 'y'])
def test_map_rejects_a_displaced_or_misattributed_pin(field):
    data = json.loads((island.HERE/'boracay.json').read_bytes())
    pin = data['points'][0]
    pin[field] = data['points'][2][field]
    with pytest.raises(ValueError):
        island.verify(json.dumps(data).encode())
