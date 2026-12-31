import test from 'node:test';
import assert from 'node:assert/strict';

export function registerLinkTests({api,data}){
  const params=q=>new URLSearchParams(q);
  const field=data.editions.fieldcheck;
  const added=field.changes.find(x=>x.action==='add');
  const legacy=data.editions.changes.find(x=>x.action==='add');
  const gone=field.removed.find(x=>x.action==='omit'&&x.same_as);
  test('map links to new and historical IDs use the right edition, with explicit requests kept',()=>{
    for(const key of ['stop','from']){
      assert.equal(api.linkedEdition(data,params(key+'='+added.id)),'fieldcheck');
      assert.equal(api.linkedEdition(data,params(key+'='+legacy.id)),'revised');
      assert.equal(api.linkedEdition(data,params(key+'='+data.nodes[5].id)),'film');
      assert.equal(api.linkedEdition(data,params(key+'='+added.id+'&edition=control')),'control');
      const linked=api.missingLocation(params(key+'='+gone.id),api.routeFor(data,'both','fieldcheck'));
      assert.deepEqual(linked,{id:gone.id,key});
      assert.equal(api.missingLocation(params(key+'='+gone.id),api.routeFor(data,'both','revised')),undefined);
    }
    assert.deepEqual(api.alternatives(data,gone.id).map(x=>[x.edition,x.point.id,x.successor]),
      [['fieldcheck',gone.same_as,true],['revised',gone.id,false]]);
    const wrong=api.routeFor(data,added.brand==='kfc'?'mcd':'kfc','fieldcheck');
    assert.equal(api.missingLocation(params('stop='+added.id),wrong).id,added.id);
    assert.equal(api.alternatives(data,added.id)[0].point.id,added.id);
    assert.deepEqual(api.alternatives(data,'?'),[]);
  });
  test('links into the evidence book and sandbox validate chapter, case and historical route',()=>{
    for(const [view,keys] of Object.entries(api.chapters)){
      for(const topic of keys)assert.equal(api.firstChapter(params({view,topic})),topic);
      assert.equal(api.firstChapter(params({view,topic:'bad'})),undefined);
    }
    assert.equal(api.firstChapter(params({view:'coverage',topic:'roads'})),undefined);
    for(const scope of ['global','mainland','outside_mainland']){
      assert.equal(api.initialRegion(params({view:'coverage',scope})),scope);
      assert.equal(api.initialRegion(params({view:'coverage',topic:'overview',scope})),scope);
      assert.equal(api.initialRegion(params({view:'notices',scope})),'global');
      assert.equal(api.initialRegion(params({view:'coverage',topic:'markets',scope})),'global');
    }
    assert.equal(api.initialRegion(params({view:'coverage',scope:'lookup'})),'global');
    const q={view:'questions',case:'id',studyRoute:'mcd',studyEdition:'record',skip:'aa,,bb'};
    assert.deepEqual(api.firstQuestion(params(q)),{id:'id',brand:'mcd',edition:'record',omitted:['aa','bb']});
    for(const bad of [{studyEdition:'fieldcheck'},{view:'fieldnotes'},{studyRoute:'x'}]){
      assert.equal(api.firstQuestion(params({...q,...bad})),undefined);
    }
  });
  test('PNG passes reproduce the edition, brand and departure without local URLs or tracking',()=>{
    assert.deepEqual(api.dimensions,[1200,1500]);
    for(const version of Object.keys(data.editions.stats))for(const route of ['kfc','mcd','both']){
      const base=api.routeFor(data,route,version);
      for(const custom of [false,true]){
        const seq=custom?api.customRoute(base,base.length-1):base;
        const input={route,version,seq,custom};
        const url=new URL(api.cardLink(input));
        assert.equal(url.origin+url.pathname,'https://boulea7.github.io/one-way-feast/');
        assert.equal(api.linkedEdition(data,url.searchParams),version);
        assert.equal(url.searchParams.get('route')||'both',route);
        assert.equal(url.searchParams.get('from'),custom?base.at(-1).id:null);
        assert.equal(url.searchParams.size,1+Number(route!=='both')+Number(custom));
        assert.equal(api.missingLocation(url.searchParams,base),undefined);
        assert.equal(api.cardName(input),['one-way-feast',route,version,seq[0].id].join('-')+'.png');
        assert.equal(api.cardName(input,true),api.cardName(input).replace('.png','-reverse.png'));
        const a=api.bearingOf(seq[0],false),b=api.bearingOf(seq[0],true);
        assert.ok(Math.abs(b.lon-a.lon-180)<1e-6&&Math.abs(a.lat+b.lat)<1e-6);
      }
    }
  });
}
