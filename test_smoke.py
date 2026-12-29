"""Offline UI fixture with a simulated userscript manager. No real accounts."""
import json
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
BROWSER = os.getenv('MWI_BROWSER', 'chrome')
JS = (ROOT/'mwi-allround.user.js').read_text('utf-8')
ROOM_LEVEL = 150
DEMO_ZONE = '/actions/combat/demo_zone'
GAME = 'https://www.milkywayidlecn.com/game?characterId='
LAYU = 'https://layu.shapez.ltd/'
GM = """
window.unsafeWindow=window;
window.GM_setValue=(k,v)=>localStorage.setItem(k,JSON.stringify(v));
window.GM_getValue=(k,f)=>JSON.parse(localStorage.getItem(k))??f;
window.GM_deleteValue=k=>localStorage.removeItem(k);
window.GM_listValues=()=>Object.keys(localStorage);
window.GM_addValueChangeListener=(k,fn)=>addEventListener('storage',e=>{
 if(e.key===k&&e.newValue)fn(k,null,JSON.parse(e.newValue),true);
});
"""
FIXTURE = """
s=>{
  const entries=x=>Object.entries(x);
  for(const name of ['characterItemMap','characterSkillMap','characterAbilityMap','characterAchievementMap']){
    s[name]=new Map(entries(s[name]));
  }
  s.characterItemMap=new Map([...s.characterItemMap].map(([k,v])=>[k,{...v,characterId:s.character.id}]));
  const page=document.querySelector('.GamePage_main');
  window.fixture=s;
  page.__reactFiber$test={return:{stateNode:{state:s}}};
}
"""
def boot(ctx, state, script=JS):
    page=ctx.new_page()
    page.goto(GAME+str(state['character']['id']))
    page.evaluate(FIXTURE,state)
    page.evaluate(script.replace("mode:'closed'", "mode:'open'"))
    return page

def sample(i):
    keys='milking foraging woodcutting cheesesmithing crafting tailoring cooking brewing alchemy enhancing stamina intelligence attack defense melee ranged magic'
    skills={f'/skills/{k}':dict(level=101+j) for j,k in enumerate(keys.split())}
    kit=['demo_sword','demo_staff','demo_cape','demo_ring']
    inventory=[dict(itemHrid='/items/'+k,itemLocationHrid='/item_locations/inventory',count=1,enhancementLevel=level)
               for k,level in zip(['coin',*kit],[0,2,4,1,2])]
    abilities={'/abilities/'+key:dict(abilityHrid='/abilities/'+key,level=25+j,slotNumber=j+1)
               for j,key in enumerate(['invincible','demo_strike','demo_focus','demo_bolt'])}
    def preset(key, name, weapon, plus, slot, skill, threshold):
        ability='/abilities/'+skill
        trigger=dict(dependencyHrid='/combat_trigger_dependencies/self',
                     conditionHrid='/combat_trigger_conditions/current_mp',
                     comparatorHrid='/combat_trigger_comparators/greater_than_equal',value=threshold)
        return dict(id=key,actionTypeHrid='/action_types/combat',name=name,abilityMap={str(slot):ability},
                    wearableMap={'/item_locations/main_hand':dict(itemHrid='/items/'+weapon,enhancementLevel=plus)},
                    abilityCombatTriggersMap={ability:[trigger]})
    loadouts={'55':preset(55,'Room A','demo_sword',2,2,'demo_strike',37),
              '66':preset(66,'Room B','demo_staff',4,4,'demo_bolt',63)}
    meta={'labyrinth'+k+'Level':8 for k in ['CombatDamage','CriticalRate','AttackSpeed','CastSpeed','Experience']}
    meta.update(labyrinthTorchCap=360,labyrinthShroudCap=8,labyrinthEntries=3,labyrinthSkillingSuccessLevel=8)
    for k,n in [('basic_torch',214),('labyrinth_token',825),('demo_log',11),('demo_fiber',22),('demo_cloth',33)]:
        inventory.append(dict(itemHrid='/items/'+k,itemLocationHrid='/item_locations/inventory',count=n,enhancementLevel=0))
    settings={'labyrinthLoadoutCyclops':55,'labyrinthLoadoutDryad':66,
              **{'labyrinth'+k.title()+'CrateHrid':'/items/basic_'+k+'_crate' for k in ('coffee','food','tea')}}
    return dict(character=dict(id=i,name='Demo'+str(i)),characterSetting=settings,characterInfo=meta,
                characterItemMap=inventory,characterAbilityMap=abilities,characterSkillMap=skills,
                characterLoadoutDict=loadouts,
                characterGuildBuffDict={},characterHouseRoomDict={},characterAchievementMap={},privateField='NEVER_EXPORT')

def download(page,cmd):
    with page.expect_download() as event:
        page.click('[data-do="'+cmd+'"]')
    text=event.value.path().read_text('utf-8')
    assert 'NEVER_EXPORT' not in text
    return json.loads(text)

def appearance(a,b,preview):
    assert a.evaluate("navigator.language")=='en-US'
    assert a.input_value('#language')=='zh'
    assert '角色快照' in a.inner_text('#body')
    assert a.input_value('#theme')=='auto'
    for mode in ['dark','light']:
        a.emulate_media(color_scheme=mode)
        a.wait_for_selector(f'#mwi-allround[data-palette="{mode}"]')
    a.select_option('#theme','dark')
    dark=a.locator('section').evaluate('el=>getComputedStyle(el).backgroundColor')
    a.emulate_media(color_scheme='light')
    assert a.locator('#mwi-allround').get_attribute('data-palette')=='dark'
    a.click('[data-do=rooms]')
    a.select_option('#target','dryad')
    a.fill('#level',str(ROOM_LEVEL))
    a.select_option('#language','en')
    assert 'Dryad' in a.inner_text('#body') and a.input_value('#level')==str(ROOM_LEVEL)
    b.wait_for_selector('#mwi-allround[lang=en][data-palette=dark]')
    a.select_option('#language','zh')
    assert '树精' in a.inner_text('#body') and a.input_value('#level')==str(ROOM_LEVEL)
    b.wait_for_selector('#mwi-allround[lang=zh-CN][data-palette=dark]')
    a.select_option('#language','en')
    for page in ['draft','team','overview']:
        a.click(f'[data-do="page:{page}"]')
        assert not re.search('[\u4e00-\u9fff]',a.inner_text('#body')),a.inner_text('#body')
        a.set_viewport_size({'width':360,'height':740})
        assert a.locator('section').evaluate('e=>e.scrollWidth<=e.clientWidth')
    a.set_viewport_size({'width':1050,'height':1300})
    if preview:
        (ROOT/'docs').mkdir(exist_ok=True)
        a.locator('section').screenshot(path=ROOT/'docs'/'en-dark.png')
    a.select_option('#theme','light')
    a.select_option('#language','zh')
    assert a.locator('section').evaluate('el=>getComputedStyle(el).backgroundColor')!=dark
    assert '角色快照' in a.inner_text('#body')
    if preview:
        a.locator('section').screenshot(path=ROOT/'docs'/'zh-light.png')
    a.set_viewport_size({'width':1150,'height':900})
    a.reload()
    a.evaluate(FIXTURE,sample(101))
    a.evaluate(JS.replace("mode:'closed'", "mode:'open'"))
    assert a.input_value('#language')=='zh' and a.input_value('#theme')=='light'
    a.click('#open')
    a.click('#extras>summary')
    a.wait_for_selector('[data-do="page:draft"]')


def room_checks(page, state, private, room_key):
    page.click('[data-do=rooms]')
    page.wait_for_selector('#target')
    keys=[room_key or page.input_value('#target')] if private else ['cyclops','dryad']
    for key in keys:
        assert key
        page.select_option('#target',key)
        page.fill('#level',str(ROOM_LEVEL))
        room=download(page,'roomfile')
        assert room['monsterHrid']=='/monsters/'+key
        assert room['roomLevel']==ROOM_LEVEL
        assert room['ownerKey']=='live:'+str(state['character']['id'])
        assert not any(k in str(room) for k in ['inventoryRows','characterItemMap'])
        if not private:
            source_id=state['characterSetting']['labyrinthLoadout'+key.title()]
            source=state['characterLoadoutDict'][str(source_id)]
            player=room['importSet']['player']
            assert player['equipment']=={'weapon':source['wearableMap']['/item_locations/main_hand']}
            abilities=[None]*5
            for slot,hrid in source['abilityMap'].items():
                abilities[int(slot)-1]=dict(abilityHrid=hrid,level=state['characterAbilityMap'][hrid]['level'])
            assert player['abilities']==abilities
            assert player['triggerMap']==source['abilityCombatTriggersMap']
            assert not player['combatScrolls']
    return room


def send_room(ctx,page,room):
    # Send the same selection we just downloaded, before imports or optional callbacks.
    with ctx.expect_page() as pop:
        page.click('[data-do=orig]')
    lab=pop.value
    lab.wait_for_load_state()
    lab.evaluate("""()=>{
        window.runs=0;
        document.body.innerHTML='<button id="lab-run">Run</button>';
        document.querySelector('#lab-run').onclick=()=>window.runs++;
        window.addEventListener('message',event=>{
            if(event.data?.type==='mwi-planner-offer') event.source.postMessage({type:'mwi-planner-ready',id:event.data.id},event.origin);
            if(event.data?.type==='mwi-planner-delivery') window.got=event.data.payload;
        });
    }""")
    lab.wait_for_function('!!window.got')
    assert lab.evaluate('window.got')==room
    assert lab.evaluate('window.runs')==0
    lab.close()


def browser_test(pw, states, files, extra=None,script=JS,preview=False,room_key=None):
    browser=pw.chromium.launch(channel=BROWSER,headless=True)
    ctx=browser.new_context(viewport={'width':1150,'height':900},service_workers='block',locale='zh-CN' if extra else 'en-US')
    ctx.set_default_timeout(10000)
    errors=[]
    def route(r):
        if r.request.resource_type=='document' and r.request.url.startswith((GAME,LAYU)):
            r.fulfill(content_type='text/html',body='<div id="root"><main class="GamePage_main"></main></div>')
        else:
            errors.append(r.request.resource_type)
            r.abort()
    ctx.route('**/*',route)
    ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    ctx.add_init_script(GM)
    a,b,c=[boot(ctx,s,script) for s in states]
    a.bring_to_front()
    a.click('#open')
    a.click('#extras>summary')
    a.wait_for_selector('[data-do="page:draft"]')
    assert a.locator('[data-do^="who:"]').count()==3, a.locator('#note').inner_text()
    if not extra:
        appearance(a,b,preview)
    inv=download(a,'inventory')
    assert len(inv['profiles'])==3
    assert all(p['schema']=='mwi-inventory-v1' for p in inv['profiles'])
    room=room_checks(a,states[0],extra is not None,room_key)
    send_room(ctx,a,room)
    if not extra:
        a.click('[data-do="page:team"]')
        a.fill('#zone',DEMO_ZONE)
        a.fill('#tier','1')
        a.fill('#hours','8')
        manual=download(a,'teamfile')['simulationSettings']
        assert (manual['zoneHrid'],manual['difficultyTier'],manual['simulationTimeHours'])==(DEMO_ZONE,1,8)
    a.set_input_files('#files',files)
    a.wait_for_selector('#source')
    a.click('[data-do="page:team"]')
    team=download(a,'teamfile')
    assert len(team['players'])==3 and not team['simulationSettings']['combatScrollsEnabled']
    assert 'inventoryRows' not in str(team)
    if not extra:
        settings=team['simulationSettings']
        assert (settings['zoneHrid'],settings['difficultyTier'],settings['simulationTimeHours'])==('/actions/combat/demo_forest',2,6)
    # Use a synthetic LayU tab with its own origin. Copy only the transfer packet.
    with ctx.expect_page() as pop:
        a.click('[data-do=team]')
    sim=pop.value
    sim.wait_for_load_state()
    key,packet=a.evaluate("()=>{const k=Object.keys(localStorage).find(k=>k.includes(':team:'));return [k,localStorage[k]]}")
    sim.evaluate("""([key,packet])=>{
        localStorage.setItem(key,packet);
        window.runs=0;
        window.submissions=0;
        document.body.innerHTML='<div id="simulator"><button data-sim-modal="partyAdd"></button><button data-sim-act="run">Run</button></div><dialog hidden class="sim-party-add-dialog"><textarea data-sim-party-paste-input></textarea><button data-sim-party-replace-submit>replace</button><p class="sim-party-paste-error" role="alert"></p></dialog>';
        const dialog=document.querySelector('dialog');
        const error=dialog.querySelector('.sim-party-paste-error');
        document.querySelector('[data-sim-act="run"]').onclick=()=>window.runs++;
        document.querySelector('[data-sim-modal]').onclick=()=>{dialog.hidden=false;dialog.show()};
        document.querySelector('[data-sim-party-replace-submit]').onclick=()=>{
            window.submissions++;
            if(!dialog.open || !dialog.getClientRects().length) throw new Error('Hidden submit');
            if(window.submissions===1){
                setTimeout(()=>{error.textContent='Example import rejected'},100);
                return;
            }
            window.got=JSON.parse(dialog.querySelector('textarea').value);
            setTimeout(()=>dialog.close(),100);
        };
    }""",[key,packet])
    sim.evaluate(JS.replace("mode:'closed'", "mode:'open'"))
    assert sim.input_value('#language')=='zh'
    assert '替换当前草稿' in sim.inner_text('#body')
    sim.select_option('#language','en')
    assert 'Replace draft' in sim.inner_text('#body')
    sim.select_option('#theme','dark')
    assert sim.evaluate('window.submissions')==0
    sim.click('[data-do=replace]')
    expect(sim.locator('#note')).to_contain_text('Example import rejected')
    assert sim.evaluate('window.submissions===1 && !window.got && window.runs===0')
    sim.evaluate("document.querySelector('.sim-party-paste-error').textContent=''")
    sim.click('[data-do=replace]')
    sim.wait_for_function('!!window.got')
    expect(sim.locator('#note')).to_contain_text(re.compile(r'closed|已关闭',re.I))
    assert sim.evaluate("!document.querySelector('dialog').open && window.submissions===2 && window.runs===0")
    assert sim.evaluate('window.got')==team
    assert not sim.evaluate('k=>!!localStorage[k]',key)
    sim.close()
    if extra:extra(a,team,room,inv)
    if a.locator('[data-do=unload]').count():
        a.click('[data-do=unload]')
    a.set_viewport_size({'width':360,'height':780})
    assert a.locator('section').bounding_box()['width']<=360
    b.close()
    c.evaluate("fixture.character.id=0")
    a.click('#scan')
    a.wait_for_selector('[data-do="page:team"]')
    assert a.locator('[data-do^="who:"]').count()==1
    a.evaluate("fixture.characterItemMap.values().next().value.characterId=0")
    a.click('#scan')
    assert '异常' in a.inner_text('#note')
    assert not errors,errors
    browser.close()
    print('Offline UI OK: 3 pages, inventory, draft, team & room transfers, identity and stale-page rejection.')

if __name__=='__main__':
    states=[sample(i) for i in [101,102,103]]
    data={'format':'mwi-vue-group','players':[dict(name='Demo'+str(i),abilities=[],equipment={}) for i in [103,102,101]],
          'simulationSettings':dict(zoneHrid='/actions/combat/demo_forest',difficultyTier=2,simulationTimeHours=6)}
    files=[dict(name='demo.json',mimeType='application/json',buffer=json.dumps(data).encode())]
    with sync_playwright() as pw:
        browser_test(pw,states,files,preview='--screenshots' in sys.argv)
