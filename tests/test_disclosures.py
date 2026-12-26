"""Offline fixtures for the city index, notice rows, pagination, and count conservation."""
from urllib.parse import parse_qs, urlsplit
import json

import pytest

from sources.cn.disclosures import cities, counts, Directory, parse, sha, summarize, url


def sample(*names):
    template='<tr><td><span>城市</span>桂林市</td><td>{}</td><td>{}</td></tr>'
    return '<tbody>'+''.join(template.format(name,links) for name,links in names)+'</tbody>'


def test_city_index_and_query():
    options='<select id="SearchCity"><option value="">全部</option><option value="德宏傣族景颇族自治州"/></select>'
    assert cities(options)==['德宏傣族景颇族自治州']
    with pytest.raises(ValueError):
        cities(options.replace('全部','').replace('value=""','value="德宏傣族景颇族自治州"'))
    assert parse_qs(urlsplit(url('桂林市',2)).query)=={'data[Search][city]':['桂林市'],'page':['2']}
    assert '?' not in url('',1) and 'page=' not in url('桂林市',1)


def test_mixed_identifiers():
    records=sample(('新&amp;店','/license/12345/a /license/12345/b'),
                   ('南门','/license/12345/next'),
                   ('南门','/license/1111/a /license/2222/b'),
                   ('北门','<img src="/images/static">'))
    result=parse(records,'桂林市',1)
    assert result['last']==1
    assert result['rows'][0]==[sha('新&店'),sha('12345'),1]
    assert result['rows'][2][1:]==['',2]
    assert counts(result['rows'])==dict(rows=4,names=3,unique_unambiguous_codes=1,
                                        repeats=1,no_code=1,ambiguous=1)
    with pytest.raises(ValueError):
        parse(records,'柳州市',1)
    with pytest.raises(ValueError):
        parse(records,'桂林市',2)
    with pytest.raises(ValueError):
        parse('<tbody></tbody>','桂林市',1)


def test_replay_offline(tmp_path):
    marker='<div class="page-pagination"><li><a href="">1</a></li><li class="active"><a href="">2</a></li></div>'
    second=sample(('尾页','/license/123/'))+marker
    assert parse(second,'桂林市',2)['last']==2
    with pytest.raises(ValueError):
        parse(second,'桂林市',1)
    archive=Directory(tmp_path,False)
    with pytest.raises(FileNotFoundError):
        archive.get()

    def cache(location,**params):
        (tmp_path/(sha(location)+'.json')).write_text(json.dumps(dict(params,url=location,date='2026-12-26')))

    cache(url('',1),cities=['桂林市'])
    cache(url('桂林市',1),last=2,rows=[[sha(str(n)),sha(str(n)),1] for n in range(10)])
    cache(url('桂林市',2),**parse(second,'桂林市',2))
    report,summary=summarize(archive)
    assert (report[0]['pages'],summary['rows'],summary['unique_unambiguous_codes'])==(2,11,11)
    cache(url('桂林市',2),last=3,rows=[])
    with pytest.raises(RuntimeError,match='Incomplete'):
        summarize(archive)


def test_published_city_index():
    import csv
    from pathlib import Path
    folder=Path(__file__).resolve().parents[1]/'sources/cn'
    official=json.loads((folder/'disclosures.json').read_text())
    with (folder/'disclosures.csv').open(encoding='utf-8',newline='') as f:
        index=list(csv.DictReader(f))
    assert len(index)==len({r['city'] for r in index})==official['cities']
    for col in ['rows','pages','ambiguous','no_code','repeats','unique_unambiguous_codes']:
        assert sum(int(r[col]) for r in index)==official[col]
    assert official['names']<=sum(int(r['names']) for r in index)<=official['rows']
    for row in index:
        assert len(row['digest'])==64 and int(row['digest'],16)
        assert row['url']==url(row['city'],1)
        assert int(row['rows'])==sum(int(row[k]) for k in ('ambiguous','no_code','unique_unambiguous_codes','repeats'))
        assert int(row['pages'])==(int(row['rows'])+9)//10
