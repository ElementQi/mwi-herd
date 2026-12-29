"""Offline UI fixture with a simulated userscript manager. No real accounts."""
import json
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BROWSER = os.getenv('MWI_BROWSER', 'chrome')
JS = (ROOT/'mwi-allround.user.js').read_text('utf-8')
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
    kit=['griffin_bulwark','pathbreaker_boots_refined','ring_of_critical_strike','earrings_of_critical_strike']
    inventory=[dict(itemHrid='/items/'+k,itemLocationHrid='/item_locations/inventory',count=1,enhancementLevel=level)
               for k,level in zip(['coin',*kit],[0,5,5,3,3])]
    names='invincible provoke berserk spike_shell retribution'.split()
    abilities={'/abilities/'+key:dict(abilityHrid='/abilities/'+key,level=25,slotNumber=j+1) for j,key in enumerate(names)}
    meta={'labyrinth'+k+'Level':8 for k in ['CombatDamage','CriticalRate','AttackSpeed','CastSpeed','Experience']}
    meta.update(labyrinthTorchCap=360,labyrinthShroudCap=8,labyrinthEntries=3,labyrinthSkillingSuccessLevel=8)
    for k,n in [('basic_torch',214),('labyrinth_token',825),('eternal_cheese',271),('dragon_leather',475),('ancient_lumber',130)]:
        inventory.append(dict(itemHrid='/items/'+k,itemLocationHrid='/item_locations/inventory',count=n,enhancementLevel=0))
    settings={'labyrinthLoadoutMimic':55,**{'labyrinth'+k.title()+'CrateHrid':'/items/expert_'+k+'_crate' for k in ('coffee','food','tea')}}
    return dict(character=dict(id=i,name='Demo'+str(i)),characterSetting=settings,characterInfo=meta,
                characterItemMap=inventory,characterAbilityMap=abilities,characterSkillMap=skills,
                characterLoadoutDict={'55':dict(id=55,actionTypeHrid='/action_types/combat',name='Room A',abilityMap={},wearableMap={})},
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
    assert '全职业进度' in a.inner_text('#body')
    assert a.input_value('#theme')=='auto'
    for mode in ['dark','light']:
        a.emulate_media(color_scheme=mode)
        a.wait_for_selector(f'#mwi-allround[data-palette="{mode}"]')
    a.select_option('#theme','dark')
    dark=a.locator('section').evaluate('el=>getComputedStyle(el).backgroundColor')
    a.emulate_media(color_scheme='light')
    assert a.locator('#mwi-allround').get_attribute('data-palette')=='dark'
    a.click('[data-do=mimic]')
    a.fill('#level','210')
    a.select_option('#language','en')
    assert 'Mimic' in a.inner_text('#body') and a.input_value('#level')=='210'
    b.wait_for_selector('#mwi-allround[lang=en][data-palette=dark]')
    a.select_option('#language','zh')
    assert '宝箱怪' in a.inner_text('#body') and a.input_value('#level')=='210'
    b.wait_for_selector('#mwi-allround[lang=zh-CN][data-palette=dark]')
    a.select_option('#language','en')
    a.fill('#level','190')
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
    assert '全职业进度' in a.inner_text('#body')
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


def browser_test(pw, states, files, extra=None,script=JS,preview=False):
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
    a.click('[data-do=mimic]')
    room=download(a,'roomfile')
    assert room['monsterHrid']=='/monsters/mimic'
    assert room['ownerKey']=='live:'+str(states[0]['character']['id'])
    assert not any(k in str(room) for k in ['inventoryRows','characterItemMap'])
    assert [x['abilityHrid'].split('/')[-1] for x in room['importSet']['player']['abilities']]==['invincible','provoke','berserk','spike_shell','retribution']
    a.set_input_files('#files',files)
    a.wait_for_selector('#source')
    a.click('[data-do="page:team"]')
    team=download(a,'teamfile')
    assert len(team['players'])==3 and not team['simulationSettings']['combatScrollsEnabled']
    assert 'inventoryRows' not in str(team)
    if extra:extra(a,team,room,inv)
    # Use a synthetic LayU tab with its own origin. Copy only the transfer packet.
    with ctx.expect_page() as pop:
        a.click('[data-do=team]')
    sim=pop.value
    sim.wait_for_load_state()
    key,packet=a.evaluate("()=>{const k=Object.keys(localStorage).find(k=>k.includes(':team:'));return [k,localStorage[k]]}")
    sim.evaluate("""([key,packet])=>{
        localStorage.setItem(key,packet);
        document.body.innerHTML='<div id="simulator"><button data-sim-modal="partyAdd"></button></div><dialog class="sim-party-add-dialog"><textarea data-sim-party-paste-input></textarea><button data-sim-party-replace-submit>replace</button></dialog>';
        const dialog=document.querySelector('dialog');
        document.querySelector('[data-sim-modal]').onclick=()=>dialog.showModal();
        document.querySelector('[data-sim-party-replace-submit]').onclick=()=>{window.got=JSON.parse(dialog.querySelector('textarea').value);dialog.close()};
    }""",[key,packet])
    sim.evaluate(JS.replace("mode:'closed'", "mode:'open'"))
    assert sim.input_value('#language')=='zh'
    assert '替换当前草稿' in sim.inner_text('#body')
    sim.select_option('#language','en')
    assert 'Replace draft' in sim.inner_text('#body')
    sim.select_option('#theme','dark')
    sim.click('[data-do=replace]')
    sim.wait_for_function('!!window.got')
    assert sim.evaluate('window.got')==team
    assert not sim.evaluate('k=>!!localStorage[k]',key)
    sim.close()
    a.click('[data-do=unload]')
    a.click('[data-do=mimic]')
    with ctx.expect_page() as pop:
        a.click('[data-do=new]')
    lab=pop.value
    lab.wait_for_load_state()
    lab.evaluate("""()=>window.addEventListener('message',event=>{
        if(event.data?.type==='mwi-planner-offer') event.source.postMessage({type:'mwi-planner-ready',id:event.data.id},event.origin);
        if(event.data?.type==='mwi-planner-delivery') window.got=event.data.payload;
    })""")
    lab.wait_for_function('!!window.got')
    assert lab.evaluate('window.got')==room
    lab.close()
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
    data={'format':'mwi-vue-group','players':[dict(name='Demo'+str(i),abilities=[],equipment={}) for i in [103,102,101]]}
    files=[dict(name='demo.json',mimeType='application/json',buffer=json.dumps(data).encode())]
    with sync_playwright() as pw:
        browser_test(pw,states,files,preview='--screenshots' in sys.argv)
