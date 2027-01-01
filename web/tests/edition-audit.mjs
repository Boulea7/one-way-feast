import assert from 'node:assert/strict';
import test from 'node:test';

// Evidence, addresses and exported itineraries contain commas and escaped quotes.
function records(text){
  text=text.replace(/^\uFEFF/,'').replace(/\r?\n?$/,'\n');
  const cell=/(?:"((?:[^"]|"")*)"|([^",\r\n]*))(,|\r?\n)/gy;
  let header,row=[];
  const rows=[];
  while(cell.lastIndex<text.length){
    const at=cell.lastIndex, match=cell.exec(text);
    assert.ok(match,'Malformed CSV at '+at);
    row.push(match[1]===undefined?match[2]:match[1].replaceAll('""','"'));
    if(match[3]===',')continue;
    if(!header)header=row;
    else{
      assert.equal(row.length,header.length,'CSV width at '+at);
      rows.push(Object.fromEntries(header.map((key,i)=>[key,row[i]])));
    }
    row=[];
  }
  return rows;
}
const sum=(rows,key)=>rows.reduce((total,r)=>total+r[key],0);
function keyed(rows,key){
  const result=new Map(rows.map(row=>[key(row),row]));
  assert.equal(result.size,rows.length,'duplicate '+key);
  return result;
}

export function registerEditionAudits({api,data,read,captureZip,close}){
  const csv=path=>records(read('../'+path+'.csv'));
  test('the four new surveys reconcile 266 changes and all five published street comparisons',()=>{
    const {list}=api.reviewCases(data,true);
    const batch=list.filter(api.latestNotes);
    const roots=['locator26','japan','counter','shopfront'].map(d=>'sources/field/dec_'+d+'/');
    const plus=roots.flatMap(path=>csv(path+'extra'));
    const removed=roots.slice(0,2).flatMap(path=>csv(path+'remove')).filter(r=>r.action==='omit');
    assert.equal(batch.length,266);
    assert.equal(list[0].entry.id,'add-d8cc606374f2a');
    assert.deepEqual(new Set(batch.map(r=>r.entry.id)),new Set([...plus,...removed].map(r=>r.id)));
    assert.ok(batch.every(r=>![api.hostNotes,api.zeroNotes,api.mexicoNotes].some(fn=>fn(r))));
    for(const [action,expected] of Object.entries({add:227,move:12,edit:8,omit:19})){
      assert.equal(batch.filter(r=>r.entry.action===action).length,expected);
    }
    assert.equal(removed.filter(r=>r.same_as).length,4);
    const points=keyed(api.routeFor(data,'both','fieldcheck'),p=>p.id);
    const entries=keyed(plus,r=>r.id);
    for(const {entry,point} of batch){
      if(entry.action==='omit'){assert.ok(!points.has(entry.id));continue}
      const current=points.get(point.id),source=entries.get(point.id);
      assert.equal(current.brand,source.brand);
      close(current.lat,+source.lat);close(current.lon,+source.lon);
    }
    const scenes=JSON.parse(read('../sources/field/dec_corners/blocks.json'));
    assert.deepEqual(scenes.map(v=>v.key),['L256','L243','L4029','L225','R004']);
    for(const scene of scenes){
      const [a,b]=scene.ids;
      assert.equal(entries.get(b).review_id,scene.key);
      for(const [i,id] of [a,b].entries()){
        if(!id)continue;
        const p=points.get(id);assert.ok(p);
        close(p.lat,scene.latlon[i][0]);close(p.lon,scene.latlon[i][1]);
      }
    }
  });

  test('the three v1.9.1 batches admit 262 locations and set aside one unassigned address',()=>{
    const {list}=api.reviewCases(data,true);
    const batch=list.filter(api.hostNotes);
    const expected=['host','shvenues','centres'].flatMap(d=>csv('sources/field/dec_'+d+'/extra'))
      .concat(csv('sources/field/dec_centres/remove'));
    assert.equal(batch.length,263);
    assert.equal(batch[0].entry.id,'add-fd8490d142807');
    assert.deepEqual(new Set(batch.map(r=>r.entry.id)),new Set(expected.map(r=>r.id)));
    assert.ok(batch.every(r=>!api.zeroNotes(r)&&!api.mexicoNotes(r)));
    const retired=batch.filter(r=>r.entry.action==='omit');
    assert.equal(retired.length,1);
    assert.equal(retired[0].entry.id,'m-a6ed83b6d1f6f');
    assert.equal(retired[0].point.cc,'AE');
    assert.ok(!retired[0].paired&&!retired[0].after);
    const added=batch.filter(r=>r.entry.action==='add');
    assert.equal(added.length,262);
    assert.equal(added.filter(r=>r.point.brand==='kfc').length,243);
    assert.equal(added.filter(r=>r.point.brand==='mcd').length,19);
    for(const [cc,n] of Object.entries({CN:241,VN:9,IN:7,AE:5})){
      assert.equal(added.filter(r=>r.point.cc===cc).length,n);
    }
  });

  test('the ten v1.9.0 audits account for all 561 decisions after Mexico',()=>{
    const {list}=api.reviewCases(data,true);
    const batch=list.filter(api.zeroNotes);
    const expected=['sites','binjiang','direct','szm','cross','planet','near','coast','italia']
      .flatMap(dir=>csv('sources/field/dec_'+dir+'/extra')).concat(
        ...['mexico_id','near','italia'].map(dir=>csv('sources/field/dec_'+dir+'/remove').filter(q=>q.action==='omit')));
    assert.equal(batch[0].entry.id,'add-265c0e1b6ca4d');
    assert.equal(batch.length,561);
    assert.deepEqual(new Set(batch.map(r=>r.entry.id)),new Set(expected.map(r=>r.id)));
    assert.equal(batch.filter(r=>api.mexicoNotes(r)).length,0);
    for(const [type,n] of Object.entries({add:506,omit:27,move:22,edit:6}))
      assert.equal(batch.filter(r=>r.entry.action===type).length,n);
    assert.equal(batch.filter(r=>r.point.cc==='NO'&&r.point.brand==='kfc').length,5);
    const retired=batch.filter(r=>r.entry.action==='omit');
    assert.equal(retired.filter(r=>r.after?.point.cc==='MX').length,11);
    assert.equal(retired.filter(r=>r.after?.point.cc==='IT').length,7);
    assert.ok(retired.every(r=>r.paired&&r.after?.point.id===r.entry.same_as));
    for(const [brand,n] of Object.entries({mcd:267,kfc:239}))
      assert.equal(batch.filter(r=>r.entry.action==='add'&&r.point.brand===brand).length,n);
    assert.equal(batch.filter(r=>r.entry.action==='add'&&r.point.cc==='CN').length,450);
  });

  test('the Mexico survey covers all 37 decisions, 16 additions, 2 corrections, 17 duplicate IDs and 2 exclusions',()=>{
    const {list}=api.reviewCases(data,true);
    const batch=list.filter(api.mexicoNotes);
    const checks=keyed(csv('sources/field/dec_mexico/checks'),q=>q.id);
    const removed=csv('sources/field/dec_mexico/remove').filter(q=>q.action==='omit');
    const retired=csv('sources/field/dec_mexico/retired');
    const paired=keyed(csv('sources/field/dec_mexico/distances'),r=>r.drop);
    assert.equal(removed.length,1);
    assert.equal(retired.length,18);
    assert.equal(paired.size,17);
    assert.equal(list.length,1964);
    assert.equal(batch.length,37);
    assert.equal(checks.size,18);
    assert.deepEqual(batch.map(r=>r.entry.id),api.mexicoIds);
    assert.deepEqual(new Set(api.mexicoIds),new Set([...checks.keys(),removed[0].id,...retired.map(p=>p.id)]));
    assert.equal(batch[0].entry.id,'add-a2fa8a247793f');
    for(const [brand,count] of [['mcd',3],['kfc',13]]){
      assert.equal(batch.filter(r=>r.entry.action==='add'&&r.point.brand===brand).length,count);
    }
    for(const {entry,point,meters,search} of batch){
      const survey=api.mexicoSheets.get(entry.id);
      assert.equal(point.cc,'MX');
      assert.equal(entry.action,checks.get(entry.id)?.action??'omit');
      const match=paired.get(entry.id);
      const displaced=entry.id==='m-da1edbf320eba';
      assert.equal(survey.case,match||displaced?entry.id:checks.get(entry.id)?.denue??'');
      if(match){
        assert.equal(point.id,match.keep);
        assert.equal(survey.match.keep,match.keep);
        assert.equal(entry.same_as,match.keep);
        for(const name of ['keep_brand_m','drop_brand_m','keep_denue_m','drop_denue_m']){
          assert.equal(survey.match[name],+match[name]);
        }
        assert.ok(search.includes(api.normalize(match.marker)));
        close(meters,+match.between_m,.01);
        close(survey.distance,meters,.02);
      }
      else assert.equal(survey.match,undefined);
      if(displaced){
        assert.equal(survey.branch,'7027');
        assert.ok(survey.distance>93&&survey.distance<95);
        assert.equal(entry.same_as,'');
      }
      if(survey.branch)assert.ok(search.includes(survey.branch));
      assert.equal(survey.labels.filter(Boolean).length,6);
      assert.equal(survey.compare.old.length,1);
      assert.equal(survey.detail.old.length,0);
      assert.ok(survey.distance>0);
      if(entry.action==='move')assert.ok(Math.abs(survey.distance-meters)<.02);
      for(const map of [survey.compare,survey.detail]){
        assert.ok(map.width>0&&map.width<=64&&map.bar>0);
        assert.ok(map.layers.street||map.layers.main);
        const pins=[map.stop,...map.old];
        const tags=pins.map((p,i)=>api.surveyTag(p,pins[1-i]??[p[0],p[1]+200],105));
        for(const [x,y] of tags)assert.ok(x>=53&&x<=299&&y>=20&&y<=184);
        if(tags.length===2)assert.ok(Math.abs(tags[0][1]-tags[1][1])>=30);
      }
    }
    assert.equal(api.mexicoSheets.get('add-9a83db287d504').distance,99.04);
  });

  test('the v1.8.0 review exposes 81 additions, two label fixes and one cross-border correction',()=>{
    const {list}=api.reviewCases(data,true);
    const latest=list.filter(api.sataraNotes);
    const expected=keyed(['satara','gallery_k','gallery_m','brazil','zhuhai']
      .flatMap(dir=>csv('sources/field/dec_'+dir+'/extra')),r=>r.id);
    assert.equal(list.filter(x=>!api.latestNotes(x)&&!api.hostNotes(x)&&!api.zeroNotes(x)&&!api.mexicoNotes(x)).length,837);
    assert.equal(latest.length,84);
    assert.deepEqual(new Set(latest.map(r=>r.entry.id)),new Set(expected.keys()));
    const fresh=latest.filter(r=>r.entry.action==='add');
    assert.equal(fresh.length,81);
    assert.equal(fresh.filter(r=>r.point.flags.split('|').includes('check')).length,58);
    for(const [cc,brand,n] of [['CN','mcd',23],['CN','kfc',19],['BR','kfc',26],['IN','mcd',13]]){
      assert.equal(fresh.filter(r=>r.point.cc===cc&&r.point.brand===brand).length,n);
    }
    const edits=latest.filter(q=>q.entry.action==='edit');
    assert.equal(edits.length,2);
    for(const e of edits){
      assert.equal(e.before.point.city,'Macau');
      assert.equal(e.point.city,'珠海市');
      assert.equal(e.meters,0);
    }
    const [moved]=latest.filter(q=>q.entry.action==='move');
    assert.equal(moved.entry.id,'m-3828bbfff262b');
    assert.deepEqual([moved.before.point.cc,moved.point.cc],['MO','CN']);
    assert.ok(Math.abs(moved.meters-527.656664)<.00001);
    assert.deepEqual(list.filter(q=>q.point.cc==='CN'&&q.point.address.includes('来魅力口岸城'))
      .map(q=>q.entry.id),[moved.entry.id]);
  });

  test('street maps pair all new doors with the right footprints, approach streets and historical pins',()=>{
    const base='sources/field/dec_recheck/';
    const sites=keyed(csv(base+'sites'),r=>r.case);
    const checks=keyed(csv(base+'checks').filter(r=>r.shift_m),r=>r.id);
    const additions=keyed(csv(base+'extra'),r=>r.id);
    assert.equal(additions.size,17);
    assert.deepEqual(new Set(api.doorIds),new Set(additions.keys()));
    assert.equal(api.doorIds[0],'add-f6d6eaed83ce9');
    const list=api.reviewCases(data,true).list.filter(r=>api.doors.has(r.entry.id));
    assert.deepEqual(list.map(r=>r.entry.id),api.doorIds);
    for(const {entry,point} of list){
      const sheet=api.doors.get(point.id), row=additions.get(point.id);
      const site=sites.get(sheet.case),check=checks.get(point.id);
      assert.equal(row.review_id,'door-'+sheet.case);
      assert.equal(sheet.case,check.case);
      assert.equal(sheet.distance[0],Math.round(+check.shift_m));
      assert.equal(sheet.compare.old.length,sheet.case==='31'?2:1);
      assert.equal(sheet.detail.old.length,0);
      const sources=api.sourceLinks(entry,true);
      const title=row.precision==='building'?'建筑轮廓':'地块轮廓';
      for(const [name,path] of [[title,site.site],['相邻道路',site.road]]){
        assert.equal(sources.find(x=>x.title===name)?.href,'https://www.openstreetmap.org/'+path);
      }
      for(const map of [sheet.compare,sheet.detail]){
        assert.ok(map.outline.length>6&&map.bar>0&&map.width>0);
        const pins=[map.stop,...map.old];
        for(const [i,pin] of pins.entries()){
          assert.ok(pin[0]>=0&&pin[0]<=352&&pin[1]>=0&&pin[1]<=232);
          const [x,y]=api.pinTag(pin,pins[1-i]??map.stop,105);
          assert.ok(x>=52.5&&x<=299.5&&y>=15&&y<=217);
        }
      }
    }
  });

  test('Mauritius locator matches, open cases and building footprints agree with the pinned reviews',()=>{
    const checks=csv('sources/field/dec_mu/review');
    const current=new Map(api.routeFor(data,'both','fieldcheck').filter(s=>s.cc==='MU').map(s=>[s.id,s]));
    assert.equal(current.size,51);
    assert.equal(api.branchRefs.size,35);
    assert.equal(api.branchWarnings.size,3);
    assert.equal(api.siteMaps.size,10);
    const shapes=new Set();
    for(const r of checks){
      if(r.decision==='unresolved'){
        assert.equal(r.key,'goodlands');
        for(const id of [r.nearest,r.next_id])assert.match(api.branchWarnings.get(id),/Goodlands/);
        continue;
      }
      const point=current.get(r.id);
      assert.equal(point.brand,r.brand);
      if(r.decision==='match'){
        const ref=api.branchRefs.get(r.id);
        assert.equal(ref.metres,+r.gap_m);
        assert.equal(ref.label.toLowerCase(),r.name.toLowerCase());
        continue;
      }
      assert.equal(r.decision,'add');
      const site=api.siteMaps.get(r.id);
      if(!site)continue;
      assert.deepEqual(site.marker,[+r.lon,+r.lat]);
      assert.equal(site.shapes.length,site.mode==='pair'?2:1);
      assert.equal(site.labels.length,site.shapes.length);
      const offset=api.distance(point,{lon:+r.lon,lat:+r.lat})*1000;
      // Marker to selected interior reference, distinct from the shortest distance to the façade.
      if(site.mode==='shift')assert.equal(offset.toFixed(3),({'beau-vallon':'522.236',montebello:'346.865'})[r.key]);
      else assert.ok(offset<.01);
      for(const id of site.shapes){
        const ring=api.siteShapes.get(id);
        assert.deepEqual(ring.at(-1),ring[0]);
        assert.ok(ring.length>=4&&ring.every(([lon,lat])=>lon>57&&lon<58&&lat>-21&&lat<-19));
        shapes.add(id);
      }
    }
    assert.equal(shapes.size,api.siteShapes.size);
    assert.equal(shapes.size,11);
  });
  for(const [edition,file] of [['revised','comparison'],['fieldcheck','fieldcheck']]){
    test(edition+' reconciles every quarterly market, residual and regional total',()=>{
      const source=csv('sources/brand/quarter/'+file);
      const rows=api.marketReport(data,edition);
      const pending=keyed(rows,r=>r.brand+'/'+r.cc);
      const scopes=['global','mainland','outside_mainland'];
      const overview=api.regionReport(data,edition);
      assert.deepEqual(Object.keys(api.regions),scopes);
      const totals=keyed(source.filter(r=>scopes.includes(r.scope)),r=>r.brand+'/'+r.scope);
      for(const r of source){
        if(scopes.includes(r.scope))continue;
        const cc=r.scope==='other'?'*':r.country, brand=r.brand, key=brand+'/'+cc;
        const row=pending.get(key),missing=r.scope==='unmatched';
        assert.ok(pending.delete(key),key);
        assert.equal(r.benchmark==='',missing,key);
        assert.equal(r.difference==='',missing,key);
        assert.deepEqual(row,{brand,cc,n:+r.snapshot,ref:missing?null:+r.benchmark,
          date:missing?null:r.as_of,mapping:r.mapping},key);
        assert.equal(api.difference(row),missing?null:+r.difference,key);
        assert.equal(api.reports[brand],r.source,key);
      }
      assert.equal(pending.size,0);
      assert.ok(rows.some(r=>r.mapping==='unmatched'&&r.ref===null));
      assert.deepEqual(rows.filter(r=>r.mapping==='aggregate').map(r=>[r.brand,r.cc]),[['mcd','*']]);
      const gaps=[...rows].sort(api.byGap).map(r=>r.ref===null?-1:Math.abs(r.n-r.ref));
      assert.deepEqual(gaps,[...gaps].sort((a,b)=>b-a));
      for(const brand of ['kfc','mcd','both']){
        const group=rows.filter(r=>brand==='both'||r.brand===brand);
        const cn=brand==='both'?data.mainlandOfficial:data.mainlandByBrand[brand];
        for(const scope of scopes){
          const key=brand+'/'+scope, total=totals.get(key);
          assert.ok(totals.delete(key),key);
          const part=group.filter(r=>scope==='global'||(r.cc==='CN')===(scope==='mainland'));
          // Count unmatched stops in the snapshot. They have no individual benchmark.
          const n=sum(part,'n'),ref=sum(part.filter(r=>r.ref!==null),'ref');
          assert.deepEqual([n,ref,n-ref],[+total.snapshot,+total.benchmark,+total.difference],key);
          assert.deepEqual(overview[brand][scope],{n,ref},key);
          assert.equal(ref,scope==='global'?data.official[brand]:scope==='mainland'?cn:data.official[brand]-cn,key);
          if(scope==='global')assert.equal(n,data.editions.stats[edition].routes[brand].stops);
        }
      }
      assert.equal(totals.size,0);
      assert.deepEqual(api.marketReport(data,edition,'full'),api.marketsFor(data,edition).map(
        ([cc,brand,n,ref,date])=>({cc,brand,n,ref,date,mapping:ref===null?'unmatched':'historical'})));
    });
  }

  test('each disclosure resolves to the correct page, row, links and reviewed map pin',async()=>{
    const index=api.nameIndex(data);
    const market=keyed(csv('sources/cn/disclosures'),r=>r.city);
    const details=csv('sources/cn/notice-lookup');
    const map=keyed(api.routeFor(data,'mcd','fieldcheck'),r=>r.id);
    const notes=new Set(data.editions.fieldcheck.changes.filter(p=>
      p.country==='CN'&&p.brand==='mcd'&&['add','move'].includes(p.action)).map(p=>p.id));
    assert.equal(notes.size,402);
    // The tenant licence in Minhou and the Shanghai address supplement
    // establish addresses, not a unique link to a frozen disclosure row.
    const noMatch=['add-253e6be8da485','add-90939bd9b4a34'];
    const linked=new Set(csv('sources/field/dec_counter/evidence').map(q=>q.id));
    for(const id of noMatch){assert.ok(notes.delete(id));assert.ok(!linked.has(id))}
    assert.equal(linked.size,26);
    const edits=[...csv('sources/field/dec_cross/evidence').map(r=>r.id).filter(id=>id.startsWith('m-')),
      'm-2584dbcaa1b97','m-70b27eb56697f'];
    for(const id of edits){
      const change=data.editions.fieldcheck.changes.find(p=>p.id===id);
      assert.equal(change.action,'edit');
      assert.equal(change.country,'CN');
      notes.add(id);
    }
    assert.equal(notes.size,405);
    assert.equal(index.size,8619);
    assert.equal(details.length,8620);
    const used=new Set();
    for(const r of details){
      const key=Buffer.from(r.name_sha256,'hex').toString('latin1');
      const hit=index.get(key)?.find(h=>h.city===r.city&&h.page===+r.page&&h.row===+r.row);
      assert.ok(hit,r.city+' '+r.page+'/'+r.row);
      assert.equal(hit.url,market.get(r.city).url+(+r.page>1?'&page='+r.page:''));
      assert.equal(hit.ambiguous,+r.link_codes>1);
      if(hit.stop){
        assert.ok(!used.has(hit.stop),hit.stop);
        assert.equal(map.get(hit.stop)?.cc,'CN',hit.stop);
        assert.equal(map.get(hit.stop)?.city,hit.city,hit.stop);
        used.add(hit.stop);
      }
      if(hit.note){
        assert.equal(hit.stop,hit.note);
        assert.ok(notes.delete(hit.note),hit.note);
      }
    }
    assert.equal(used.size,502);
    assert.equal(notes.size,0);
    for(const [query,city,page,row,id] of [
      ['北京朝外','北京市',6,8,'m-70b27eb56697f'],
      ['上海龙腾大道','上海市',29,6,'m-2584dbcaa1b97'],
      ['秦皇岛万达','秦皇岛市',1,7,'add-265c0e1b6ca4d'],
      ['上海松江印象城','上海市',30,7,'add-fd8490d142807'],
      ['上海嘉定南翔印象城','上海市',23,1,'add-65b01b0d6bd3c'],
      ['潮州奎元广场','潮州市',1,8,'add-ccf67fa6c31ab'],
      ['石家庄中山东路北国','石家庄市',2,7,'add-04f96e4ae10a8'],
      ['天津吉利大厦','天津市',25,2,'add-611ec61a030a0'],
      ['上海黄浦华旭国际大厦','上海市',61,1,'add-590b09aff7055'],
      ['成都双成二路万象城','成都市',14,3,'add-b92ace760d71b'],
      ['杭州星耀中心','杭州市',12,5,'add-6e2b59c868ad5'],
      ['南京建康路','南京市',2,3,'add-1506c97100b7b']
    ]){
      const hits=await api.findNotice(index,query);
      assert.ok(hits.some(h=>h.city===city&&h.page===page&&h.row===row&&h.note===id&&h.stop===id));
    }
    assert.equal([...index.values()].filter(a=>a.length===2).length,1);
    assert.equal([...index.values()].flat().filter(h=>h.ambiguous).length,818);
    assert.equal([...index.values()].flat().length,8620);
    for(const [query,city,page,row] of [[' 三明新市北路 ','三明市',1,3],['麦当劳上海龙腾大道餐厅','上海市',29,6],
      ['北京京东1号园区','北京市',49,1],
      ['麦当劳北京京东1号园区餐厅（仅限内部员工）','北京市',49,1],
      ['昌都茶马广场','昌都市',1,1],['北京朝外','北京市',6,8],['宿州埇桥万达广场','宿州市',1,3]]){
      const matches=await api.findNotice(index,query);
      assert.equal(matches.length,1,query);
      const hit=matches[0];
      assert.deepEqual([hit.city,hit.page,hit.row],[city,page,row]);
      if(query.includes('仅限内部员工'))assert.equal(hit.stop,undefined);
      if(query.includes('三明'))assert.equal(hit.note,'add-9504e7df7e9b1');
    }
    for(const input of ['','  ','麦当劳','餐厅','不是门店的单程食旅']){
      assert.deepEqual(await api.findNotice(index,input),[]);
    }
    assert.equal(api.stationArea({cc:'US',region:'HI',country:'美国'}),'美国 · 夏威夷');
    assert.equal(api.stationArea({cc:'US',region:'CA',country:'美国'}),'美国');
    assert.throws(()=>api.nameIndex({...data,noticeLookup:{...data.noticeLookup,digests:''}}),/length/);
  });

  test('disclosure districts, signed map differences and search filters match both city exports',()=>{
    const path='sources/field/dec_city/';
    const old=keyed(csv(path+'revised'),r=>r.city);
    const now=keyed(csv(path+'fieldcheck'),r=>r.city);
    const notices=keyed(csv('sources/cn/disclosures'),r=>r.city);
    const summary=JSON.parse(read('../'+path+'fieldcheck-summary.json'));
    const index=api.cityIndex(data.notices);
    assert.equal(index.rows.length,summary.matched_cities);
    for(const row of index.rows){
      const {city}=row, n=notices.get(city), curr=now.get(city);
      assert.ok(n&&curr&&old.has(city),city);
      assert.equal(+curr.notice_rows,+n.rows,city);
      assert.equal(+curr.mcd_minus_notice,+curr.mcd-Number(n.rows),city);
      assert.deepEqual(row,{city,n:+n.rows,pages:+n.pages,ambiguous:+n.ambiguous,url:n.url,
        count:+curr.mcd,before:+old.get(city).mcd,diff:+curr.mcd_minus_notice},city);
      const ids=api.cityNotes.get(city);
      const omitted=api.cityRemoved.get(city);
      const {incoming,outgoing}=api.cityCorrections.get(city);
      assert.equal(ids.length-omitted.length+incoming.length-outgoing.length,row.count-row.before,city);
      if(city==='珠海市'){
        assert.deepEqual(incoming.slice().sort(),['m-08801277f42e4','m-178fdd002bee3','m-2fb0929f6edbd','m-3828bbfff262b']);
        assert.ok(incoming.every(id=>!ids.includes(id)));
        assert.equal(row.count,28);
        assert.equal(row.before,21);
      }else assert.deepEqual(incoming,[]);
      assert.deepEqual(outgoing,[]);
      for(const id of omitted)assert.ok(data.editions.fieldcheck.removed.some(
        entry=>entry.id===id&&entry.action==='omit'),id);
      for(const id of ids){
        const note=data.editions.fieldcheck.changes.find(p=>p.id===id);
        assert.ok(note&&note.brand==='mcd'&&note.country==='CN'&&note.action==='add',id);
      }
      notices.delete(city);now.delete(city);old.delete(city);
    }
    assert.equal(notices.size+now.size+old.size,0);
    assert.equal(index.assigned,summary.mcd.assigned);
    assert.equal(index.empty.length,summary.zero_cities);
    assert.equal(index.emptyRows,summary.zero_notice_rows);
    assert.deepEqual(index.empty,index.rows.filter(r=>r.count===0));
    assert.throws(()=>api.cityIndex([['unknown',1,1,0,'']]),/Missing disclosure boundary/);
    assert.equal(api.cityScope('unknown'),'all');
    const filters={all:()=>true,empty:r=>!r.count,added:r=>api.cityNotes.get(r.city).length>0,excess:r=>r.count>r.n};
    for(const [mode,include] of Object.entries(filters)){
      assert.equal(api.cityScope(mode),mode);
      const subset=index.rows.filter(include);
      for(const query of ['', ' '+subset[0].city.slice(0,2)+' ', 'no-such-district']){
        const wanted=subset.filter(r=>r.city.includes(query.trim()));
        const {selected,noticeCount,mapCount,limit}=api.cityMatches(index,mode,query);
        assert.deepEqual(selected.map(r=>r.city).sort(),wanted.map(r=>r.city).sort(),mode);
        assert.equal(noticeCount,sum(wanted,'n'));
        assert.equal(mapCount,sum(wanted,'count'));
        assert.equal(limit,Math.max(1,...wanted.flatMap(r=>[r.n,r.count])));
        for(let i=1;i<selected.length;i++){
          const a=selected[i-1],b=selected[i];
          if(mode==='excess')assert.ok(a.diff>=b.diff);
          if(mode==='added'){
            assert.ok(!a.before||b.before);
            if(!!a.before===!!b.before)assert.ok(api.cityNotes.get(a.city).length>=api.cityNotes.get(b.city).length);
          }
        }
      }
    }
  });

  test('the address screen keeps every candidate, with six retired IDs, their successors and accurate plots',()=>{
    const rows=csv('sources/field/dec_address/groups');
    const groups=api.addressBook(data);
    assert.equal(groups.length,134);
    assert.equal(groups.filter(g=>g.min<=300).length,23);
    assert.equal(groups.filter(g=>g.max<=300).length,22);
    assert.equal(groups.filter(g=>g.merged).length,5);
    const oldIDs=groups.flatMap(g=>g.members.filter(m=>m.index<0).map(m=>m.point.id)).sort();
    assert.deepEqual(oldIDs,['k-1b8d3083567a1','k-5ca6513df1344','k-6e24547387b91','m-1acf4e3ee9ee1','m-8bd915ec108fc','m-96fffaad48646']);
    assert.equal(groups[0].merged.id,'k-6e24547387b91');
    assert.equal(groups[0].merged.same_as,groups[0].key);
    assert.equal(groups[1].key,'m-7f27d78e67364');
    const preset=api.routeFor(data,'both','fieldcheck');
    const adjusted=groups.flatMap(g=>g.members.filter(m=>m.current));
    assert.equal(adjusted.length,1);
    const [{point:old705,current:today705,index:idx705}]=adjusted;
    assert.equal(old705.id,'k-cb45644c169f3');
    assert.deepEqual(today705,preset[idx705]);
    assert.deepEqual(old705,api.routeFor(data,'both','revised').find(p=>p.id===old705.id));
    close(api.distance(old705,today705)*1000,434.66,.02);
    const lookup=keyed(rows,r=>r.ids);
    const checked=new Set();
    for(const g of groups){
      const ids=g.members.map(m=>m.point.id);
      const row=lookup.get(ids.join('|'));
      assert.ok(row,g.key);
      assert.ok(api.addressHint([g.min,g.max,ids]));
      assert.deepEqual([g.min,g.max],[+row.min_m,+row.max_m]);
      const spans=[];
      const {pins,labels,bar,km}=api.addressPlot(g);
      for(const [i,p] of labels.entries()){
        assert.ok(p.x>=40&&p.x<=320&&p.y>=14&&p.y<=116);
        for(const q of labels.slice(i+1))assert.ok(Math.hypot(q.x-p.x,q.y-p.y)>=25);
      }
      assert.ok(km>0&&bar>0&&bar<=56.0000001);
      for(const [i,{point,index}] of g.members.entries()){
        assert.equal(point.cc,row.country);
        assert.equal(point.brand,row.brand);
        assert.ok(!checked.has(point.id));
        checked.add(point.id);
        if(index<0){
          const r=data.editions.fieldcheck.removed.find(p=>p.id===point.id);
          assert.equal(r.same_as,g.merged.same_as);
          assert.ok(preset.some(p=>p.id===r.same_as));
        }
        else assert.equal(point.id,preset[index].id);
        assert.ok(pins[i].x>=71.99&&pins[i].x<=288.01&&pins[i].y>=23.99&&pins[i].y<=110.01);
        if(i)close(Math.hypot(pins[i].x-pins[0].x,pins[i].y-pins[0].y)/bar*km,
          api.distance(g.members[0].point,point),1e-5);
        for(const peer of g.members.slice(i+1))spans.push(api.distance(point,peer.point)*1000);
      }
      close(g.min,Math.min(...spans),.00501);
      close(g.max,Math.max(...spans),.00501);
    }
    assert.equal(checked.size,290);
    const abasto=groups.find(g=>g.key==='add-cb49ac0f78a85');
    assert.deepEqual(abasto.members.map(m=>m.point.id),
      ['add-cb49ac0f78a85','m-65f6936448ba1','m-7e364e4442597']);
    assert.ok(abasto.example.reason.includes('三个铺号'));
    const local=preset.filter(p=>p.cc==='CN');
    assert.equal(local.length,7184);
    assert.equal(new Set(local.map(p=>[p.lat,p.lon].join(','))).size,data.editions.fieldcheck.mainlandSites);
    assert.equal(data.editions.fieldcheck.mainlandSites,7114);
  });

  test('Guangzhou South distinguishes transport-hub pins from restaurant and kiosk disclosures',async()=>{
    const index=api.nameIndex(data);
    const station=JSON.parse(read('../sources/field/dec_labels/south.json'));
    const cues=JSON.parse(read('../sources/field/dec_labels/notices.json'));
    const seq=api.routeFor(data,'both','fieldcheck');
    const ids=station.pins.map(r=>r.id);
    const nearby=api.findStops(seq,0,'广州南站').map(i=>seq[i].id);
    assert.equal(new Set(ids).size,6);
    for(const id of ids)assert.ok(nearby.includes(id));
    for(const brand of ['kfc','mcd']){
      const single=api.routeFor(data,brand,'fieldcheck');
      const hits=api.findStops(single,0,'Guangzhou South').filter(i=>ids.includes(single[i].id));
      assert.equal(hits.length,3);
    }
    assert.equal(cues.length,6);
    for(const {page,row,key} of cues){
      const title=key==='一层'?'广州南站一层快捷小站':key==='D出口'?'广州南站地铁D出口快捷小站':
        '麦当劳广州南站三楼'+key+'检票口上方餐厅';
      const matches=await api.findNotice(index,title);
      const hit=matches.find(r=>r.city==='广州市'&&r.page===page&&r.row===row);
      assert.ok(hit,title);
      assert.equal(hit.stop,undefined);
    }
  });

  test('map labels identify branches and districts without rewriting export fields or older editions',()=>{
    const seq=api.routeFor(data,'both','fieldcheck');
    const points=keyed(seq,p=>p.id);
    const areas=csv('sources/field/dec_city/fieldcheck-areas');
    const brands=csv('sources/field/dec_labels/branches');
    assert.equal(areas.length,7165);
    assert.equal(brands.length,253);
    const divisions=keyed(csv('sources/field/dec_labels/areas'),r=>r.osm_version);
    const members=csv('sources/field/dec_labels/membership');
    assert.equal(members.length,7184);
    assert.equal(divisions.size,2870);
    for(const {id,division} of areas){
      const s=points.get(id);
      assert.equal(s.cc,'CN');
      if(id!=='m-e04229c85bf7f')assert.equal(s.area,division);
    }
    for(const {id,region,county,localadmin,locality} of members){
      const s=points.get(id);
      const refs=[region,county,localadmin,locality].filter(Boolean).map(ref=>divisions.get(ref));
      assert.deepEqual(s.divisions,[...new Set(refs.map(a=>a.zh))]);
      for(const row of refs){
        assert.ok(s.search.includes(api.normalize(row.zh)),id);
        assert.ok(!row.en||s.search.includes(api.normalize(row.en)),id);
      }
      if(s.area)assert.ok(api.locationName(s).includes(s.area));
    }
    assert.equal(seq.filter(p=>p.cc==='CN'&&!p.city&&p.area).length,3981);
    for(const {id,brand,source,version,branch} of brands){
      const p=points.get(id);
      assert.equal(p.brand,brand);
      assert.equal(p.name,brand==='kfc'?'肯德基':'麦当劳');
      assert.deepEqual(p.branch,{name:branch,node:Number(source.slice(5)),version:Number(version)});
      assert.ok(p.search.includes(api.normalize(branch)));
    }
    const old=api.routeFor(data,'both','revised');
    assert.ok(old.every(p=>!p.area&&!p.branch));
    const before=old.find(p=>p.id==='k-0edbefad5cfbf');
    assert.ok(before.search.includes('常平镇'));
    const current=points.get(before.id);
    assert.equal(current.area,'北京市');
    assert.ok(!current.search.includes('常平镇'));
    assert.equal(points.get('k-3375d1c492c42').area,undefined);
    assert.equal(points.get('m-e04229c85bf7f').area,'平潭县');
    assert.equal(points.get('k-bd563788442b6').area,'黑河市');
    assert.equal(points.get('k-437a13f3c21e6').district,'浦东新区');
    assert.equal(current.district,'昌平区');
    const results=q=>api.findStops(seq,0,q).map(i=>seq[i]);
    const yanji=seq.filter(p=>p.district==='延吉市');
    assert.equal(yanji.length,9);
    const ranked=api.rankStops(seq,0,'Yanji');
    assert.equal(ranked.full,9);
    assert.ok(ranked.matches.length>ranked.full);
    assert.deepEqual(ranked.matches,api.findStops(seq,0,'Yanji'));
    assert.equal(api.rankStops(seq,0,'常州市 泰富餐厅').full,1);
    assert.equal(api.rankStops(seq,0,'广州南站').full,6);
    for(const q of ['麦当劳清华大学店','KFC 松山湖中集智谷店','松山湖中集智谷店'])
      assert.equal(api.rankStops(seq,0,q).full,1,q);
    const named=api.rankStops(seq,0,'南站店');
    assert.ok(named.matches.slice(0,named.full).some(i=>seq[i].id==='m-d009175640348'));
    for(const [key,stop] of [['K1','k-c20a128cc2bca'],['K2','k-a7f8a9e400eaf'],['K3','k-9f6b2dd1caeb0'],
      ['M1','m-899f6af2d94b3'],['M2','m-9cb00632c895a'],['M3','m-a033168d010d0']]){
      for(const q of [key,'图号'+key,'广州南站 · '+key,'广州南站 · 图号 '+key])
        assert.equal(results(q)[0].id,stop,q);
    }
    assert.equal(results('南站店 · Ｍ１')[0].id,'m-899f6af2d94b3');
    for(const q of ['广州南站 M2','广州南站Ｍ２','Guangzhou South M2'])
      assert.deepEqual(results(q).map(p=>p.id),['m-9cb00632c895a']);
    for(const q of ['延吉','Yanji'])assert.deepEqual(results(q).slice(0,9).map(p=>p.id),yanji.map(p=>p.id));
    assert.ok(!results('常平镇').some(p=>p.area==='北京市'));
    for(const q of ['上海 浦东','Shanghai Pudong','上海市浦东新区'])
      assert.ok(results(q).some(p=>p.id==='k-437a13f3c21e6'));
    const kfc=api.routeFor(data,'kfc','fieldcheck');
    for(const q of ['泰富餐厅','常州市 泰富餐厅','Changzhou 泰富餐厅','常州市泰富餐厅'])
      assert.equal(kfc[api.findStops(kfc,0,q)[0]].id,'k-5c8129a00d767');
    assert.equal(kfc[api.findStops(kfc,0,'常州市 关河东路')[0]].id,'k-edb5cde353b91');
  });

  test('the radius experiment uses all accepted outlets and the actual nearest same-brand prior stop',()=>{
    const rows=csv('sources/field/dec_locator/nearby').filter(r=>r.decision==='add');
    const expected=keyed(rows,r=>r.id);
    const before=api.routeFor(data,'both','revised');
    const list=api.nearbyCases(data);
    assert.equal(list.length,28);
    assert.equal(list[0].entry.id,'add-cb49ac0f78a85');
    assert.equal(list[0].km,.0525);
    let last=0;
    for(const {entry,other,km} of list){
      const row=expected.get(entry.id);
      assert.equal(other.brand,entry.brand);
      assert.equal(other.id,row.nearest_id);
      assert.equal(km,+row.nearest_km);
      assert.ok(km>=last);
      last=km;
      let shortest=Infinity;
      for(const p of before)if(p.brand===entry.brand)shortest=Math.min(shortest,api.distance(p,entry));
      close(km,shortest,.00000051);
      expected.delete(entry.id);
    }
    assert.equal(expected.size,0);
    for(const [m,count] of [[0,0],[50,0],[60,1],[250,2],[260,3],[490,4],[500,4],[1000,6]]){
      assert.equal(list.filter(row=>api.within(row.km,m)).length,count);
      const q=new URLSearchParams({view:'coverage',topic:'radius',metres:String(m)});
      assert.equal(api.initialRadius(q),m);
    }
    for(const m of ['','1.2','1e3','1001','-10','010','5','1100','null','Infinity']){
      assert.equal(api.initialRadius(new URLSearchParams({view:'coverage',topic:'radius',metres:m})),500);
    }
    assert.equal(api.initialRadius(new URLSearchParams({view:'coverage',topic:'markets',metres:'20'})),500);
  });

  test('field notes reconcile additions, replacements, removals and their evidence exactly once',()=>{
    const changes=csv('data/fieldcheck/extra'),removed=csv('data/fieldcheck/remove');
    const {fieldcheck}=data.editions;
    assert.deepEqual(fieldcheck.changes,changes);
    assert.deepEqual(fieldcheck.removed,removed);
    const {register,active,list}=api.reviewCases(data,true);
    const published=keyed(csv('data/fieldcheck/stops'),p=>p.id);
    const prior=keyed(register,p=>p.id),current=keyed(active,p=>p.id);
    const retired=keyed(removed,r=>r.id);
    const ledger=keyed([...changes,...removed.filter(r=>r.action==='omit')],r=>r.id);
    const files=new Set();
    assert.equal(register.length,data.editions.stats.revised.routes.both.stops);
    assert.equal(active.length,register.length-removed.length+changes.length);
    for(const {before,after,point,entry,paired,meters,search} of list){
      const {id,action,same_as}=entry;
      assert.deepEqual(entry,ledger.get(id),id);
      ledger.delete(id);
      assert.ok(search.includes(id)&&entry.reason,id);
      assert.equal(!!before,action!=='add',id);
      assert.equal(!!after,action!=='omit'||!!same_as,id);
      assert.equal(paired,!!same_as,id);
      if(before){
        assert.equal(register[before.i].id,id);
        assert.equal(before.point,prior.get(id));
        assert.equal(retired.get(id)?.action,action,id);
        retired.delete(id);
      }else assert.ok(!prior.has(id),id);
      if(after){
        assert.equal(active[after.i].id,same_as||id);
        assert.equal(after.point,current.get(same_as||id));
      }
      assert.equal(point,after?.point??before.point);
      if(action==='omit'){
        assert.ok(!current.has(id),id);
        if(paired)assert.equal(before.point.brand,after.point.brand,id);
      }else{
        assert.ok(['add','edit','move'].includes(action));
        const row=published.get(id);
        assert.deepEqual([point.brand,point.cc,point.lat,point.lon,point.flags,point.region,point.ref,point.source],
          [entry.brand,entry.country,+entry.lat,+entry.lon,row.flags,row.region,row.ref,row.sources],id);
        assert.ok(point.flags.startsWith(entry.flags),id);
        if(action==='edit'&&entry.country===before.point.cc){
          assert.equal(point.region,before.point.region,id);
          if(before.point.ref)assert.equal(point.ref,before.point.ref,id);
        }
      }
      if(action==='edit')assert.equal(meters,0,id);
      if(action==='move')assert.ok(meters>0,id);
      close(meters,before&&after?1000*api.distance(before.point,after.point):0);
      const links=api.evidenceLinks(entry);
      const labelled=api.sourceLinks(entry);
      assert.deepEqual(labelled.map(l=>l.href),links.map(l=>l.href),id);
      assert.ok(labelled.every(l=>l.title&&l.site&&!l.sheet),id);
      assert.equal(new Set(labelled.map(l=>l.title)).size,labelled.length,id);
      assert.deepEqual(links.map(l=>l.href),[entry.url,entry.second_url].filter(Boolean).flatMap(u=>u.split('|')));
      assert.ok(links.length&&links.every(l=>new URL(l.href).protocol==='https:'),id);
      const paths=entry.review_file.split('|');
      assert.deepEqual(api.reviewLinks(entry.review_file,'核对表','review_file').map(l=>l.href),
        paths.map(path=>api.REPO+'/blob/main/'+path));
      for(const path of paths)files.add(path);
    }
    assert.equal(ledger.size+retired.size,0);
    for(const path of files)assert.ok(read('../'+path).trim(),path);
  });

  test('Satara uses the neighbouring stops and the georeferenced NH48 approaches',()=>{
    const plan=api.sataraPlan(data);
    const [k,m]=plan.stops;
    assert.deepEqual(plan.stops.map(p=>p.stop.id),['k-f3ca6c8666228','add-596af33db984c']);
    assert.equal(k.index+1,m.index);
    assert.equal(k.index+1,19428);
    assert.deepEqual(plan.stops.map(p=>p.stop.brand),['kfc','mcd']);
    assert.equal(plan.next.id,'k-be9581f948d58');
    assert.equal(plan.next.city,'Khed Shivapur');
    assert.equal(plan.next.brand,'kfc');
    assert.ok(Math.abs(plan.afterKm-63.518751046)<1e-6);
    assert.ok(Math.abs(plan.offset-45.04815839)<1e-6);
    assert.ok(Math.abs(plan.mapPoints[1][0]-plan.mapPoints[0][0]-plan.offset)<1e-6);
    assert.ok(plan.mapPoints.every(([,y])=>Math.abs(y)<1e-6));
    assert.ok(Math.abs(plan.north-103.459692)<.00001);
    assert.deepEqual(plan.roads.map(w=>w.heading),[1,-1]);
    assert.deepEqual(plan.roads.map(w=>Math.round(100*w.intercept)),[4233,5566]);
    assert.ok(plan.refs.some(url=>url.includes('restaurants.kfc.co.in')&&url.includes('470979')));
    assert.ok(plan.refs.some(url=>url.includes('mcdelivery.co.in')&&url.includes('/470/')));
  });

  test('island artwork links to a continuous, scaled 447-metre segment in the current joint trip',()=>{
    const trip=api.routeFor(data,'both','fieldcheck');
    const {points,layers,island}=JSON.parse(read('../sources/field/dec_stores/map/boracay.json'));
    assert.equal(api.islandFrames,384);
    for(let frame=1;frame<=384;frame++){
      const n=api.frameAt((frame-1)/24,api.islandFrames,true);
      assert.equal(api.islandStopAt(n),frame>=240?2:frame>=192?1:0);
    }
    assert.equal(points.length,3);
    assert.ok(island.outline&&island.frame.length===4&&layers.road&&layers.buildings&&layers.land);
    const ranks=points.map(({id})=>trip.findIndex(p=>p.id===id));
    assert.ok(ranks.every(i=>i!==-1));
    const step=ranks[1]-ranks[0];
    assert.ok(step===1&&ranks[2]===ranks[1]+step,'Movie follows Main Road, Beachfront, then Peninsula');
    const legs=[];
    for(const [i,idx] of ranks.entries()){
      const p=trip[idx],site=points[i];
      assert.equal(p.brand,i===2?'kfc':'mcd');
      assert.equal(p.cc,'PH');
      assert.ok(site.x>0&&site.x<1024&&site.y>0&&site.y<592);
      const row=data.editions.fieldcheck.changes.find(r=>r.id===p.id);
      assert.ok(row.url.includes(site.url)&&row.second_url.includes(site.source),p.id);
      if(!i)continue;
      const prior=points[i-1];
      const m=1000*api.distance(p,trip[ranks[i-1]]);
      close(Math.hypot(site.x-prior.x,site.y-prior.y),m,.08);
      legs.push(m);
    }
    assert.deepEqual([...legs,legs[0]+legs[1]].map(Math.round),[347,100,447]);
  });

  test('the current edition keeps co-located brands and separate floors, suspends PR KFC and retires the correct Tianjin site',()=>{
    const trip=api.routeFor(data,'both','fieldcheck');
    const points=keyed(trip,p=>p.id);
    const places=new Map();
    for(const [i,s] of trip.entries()){
      const key=[s.lat,s.lon].join(',');
      if(!places.has(key))places.set(key,[]);
      places.get(key).push(i);
    }
    assert.equal(points.size,67666);
    assert.equal(places.size,67594);
    const groups=[...places.values()].filter(g=>g.length>1);
    assert.equal(groups.length,72);
    const pairs=groups.map(g=>{
      assert.equal(g.length,2);
      assert.equal(g[1]-g[0],1);
      return g.map(i=>trip[i]);
    });
    const same=pairs.filter(([a,b])=>a.brand===b.brand);
    assert.equal(same.length,1);
    assert.ok(same[0].some(s=>s.flags.includes('shared_pin')));
    assert.deepEqual(trip.filter(p=>p.cc==='PR').map(p=>p.brand),Array(110).fill('mcd'));
    assert.ok(!points.has('m-787d61bae5838'));
    assert.equal(points.get('m-ac9e30e3b4f49').address,'270 Binjiang Rd');
    assert.equal(points.get('m-a07ddceedc326').address,'127 Binjiang Rd.');
    assert.ok(points.get('add-6e2b59c868ad5').flags.includes('block'));
    const field=csv('sources/field/dec_venues/extra');
    assert.equal(field.length,22);
    assert.equal(field.filter(r=>r.precision==='building').length,21);
    for(const row of field)assert.equal(points.get(row.id)?.cc,'CN');
    const totals=JSON.parse(read('../sources/field/dec_assignment/assignment.json'));
    assert.equal(totals.stops,trip.filter(s=>s.brand==='kfc').length);
    assert.equal(totals.mainland,trip.filter(s=>s.brand==='kfc'&&s.cc==='CN').length);
    for(const r of totals.radii){
      assert.equal(r.competing+r.isolated+r.paired,totals.rows);
      assert.ok(r.paired>=r.mainland_only&&r.mainland_only<=totals.mainland);
    }
  });

  test('a brand-like address alone never earns an official source label',()=>{
    const links=api.sourceLinks({url:'https://kfc.example/store|https://mcdonalds.example/shops'});
    assert.deepEqual(links.map(l=>l.title),['kfc.example','mcdonalds.example']);
  });

  test('each displacement bound uses only the published additions with an explicit radius',()=>{
    const changes=csv('data/fieldcheck/extra');
    for(const brand of ['both','mcd','kfc']){
      const selected=changes.filter(r=>r.action==='add'&&r.radius_m&&(brand==='both'||r.brand===brand));
      const mm=selected.reduce((m,p)=>m+Math.round(1000*Number(p.radius_m)),0);
      for(const percent of [0,1,25,50,99,100]){
        const result=api.landmarkImpact(data.editions.fieldcheck.changes,brand,percent);
        assert.equal(result.count,selected.length);
        assert.equal(result.sumMeters,mm/1000);
        assert.ok(result.radii.every(({mm},i,list)=>!i||mm<=list[i-1].mm));
        const km=2*mm*percent/100_000_000;
        assert.ok(result.changeKm>=km&&result.changeKm<km+.01);
      }
    }
    assert.throws(()=>api.landmarkImpact([], 'both',101),/percentage/);
    assert.throws(()=>api.landmarkImpact([{action:'add',radius_m:'?'}], 'both',50),/radius/);
  });

  test('field notes reject unknown IDs, dangling peers and conflicting actions',()=>{
    const batch=data.editions.fieldcheck;
    function invalid(patch){
      const editions={...data.editions,fieldcheck:{...batch,...patch}};
      assert.throws(()=>api.reviewCases({...data,editions},true),/Unpaired field note/);
    }
    invalid({removed:[...batch.removed,{action:'omit',id:'unknown',same_as:''}]});
    invalid({removed:batch.removed.map(r=>r.action==='omit'?{...r,same_as:'unknown'}:r)});
    invalid({changes:batch.changes.map(r=>r.action==='add'?{...r,action:'edit'}:r)});
    invalid({changes:batch.changes.map(r=>r.action==='edit'?{...r,action:'add'}:r)});
    assert.throws(()=>api.reviewLinks('https://example.com|http://example.org','依据','url'),/Invalid review link/);
  });

  for(const brand of ['kfc','mcd','both']){
    test('fieldcheck '+brand+' stop links and custom ZIP preserve new IDs, flags and distances',async()=>{
      const added=data.editions.fieldcheck.changes.find(r=>r.action==='add'&&(brand==='both'||r.brand===brand));
      const q=new URLSearchParams({edition:'fieldcheck',view:'stop',route:brand,stop:added.id,from:added.id});
      const edition=api.firstEdition(q);
      assert.equal(edition,'fieldcheck');
      assert.equal(api.firstEdition(new URLSearchParams({view:'fieldnotes',case:added.id})),'fieldcheck');
      const route=api.routeFor(data,q.get('route'),edition);
      const point=route.find(p=>p.id===q.get('stop'));
      assert.equal(point.flags,added.flags);
      assert.ok(!api.routeFor(data,brand,'revised').some(p=>p.id===added.id));
      const sample=[...new Set([route[0],point,route.at(-1),route.find(p=>p.flags.startsWith('revised|'))])];
      const seq=api.customRoute(sample,sample.findIndex(p=>p.id===q.get('from')));
      assert.equal(seq[0].id,added.id);
      const {name,guide,csv}=await captureZip(seq,brand,edition);
      assert.equal(name,'one-way-feast-'+brand+'-fieldcheck-'+added.id+'.zip');
      assert.ok(guide.includes('/data/fieldcheck')&&guide.includes(api.editionNames.fieldcheck));
      const rows=records(csv);
      assert.equal(rows.length,seq.length);
      let total=0;
      rows.forEach((r,i)=>{
        const p=seq[i],leg=i?api.distance(seq[i-1],p):0;
        total+=leg;
        assert.deepEqual([+r.seq,r.id,r.brand,r.country,+r.lat,+r.lon,r.sources,r.flags],
          [i+1,p.id,p.brand,p.cc,p.lat,p.lon,p.source,p.flags]);
        close(+r.leg_km,leg);
        close(+r.total_km,total);
      });
    });
  }
}
