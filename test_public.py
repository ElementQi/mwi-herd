"""Offline release checks using synthetic data only. No Greasy Fork access."""
import json
import re
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_smoke import BROWSER, FIXTURE, GAME, GM, JS, LAYU, ROOT, boot, download, sample
from read_snapshot import read_group, read_layu_reports, select


class Distribution(unittest.TestCase):
    def test_layu_batch_reports_are_distinct_from_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'simulator-reports.json'
            players = [dict(name='A',dps=17,deathsPerHour=0), dict(name='B',dps=23)]
            report = dict(team=dict(xpPerHourTotal=111),players=players,privateField='NEVER_EXPORT')
            path.write_text(json.dumps([dict(name='demo',report=report)]), encoding='utf-8')
            result = read_layu_reports(path,'A')
            self.assertNotIn('NEVER_EXPORT',str(result))
            row = result['reports'][0]
            self.assertEqual(row['teamXpPerHour'],111)
            self.assertEqual(len(row['players']),1)
            self.assertEqual(row['players'][0]['deathsPerHour'],0)
            self.assertIsNone(row['players'][0]['oomTimeRatio'])
            with self.assertRaises(ValueError):
                read_layu_reports(path,'Missing')
            path.write_text('{"profiles":[]}',encoding='utf-8')
            with self.assertRaises(ValueError):
                read_layu_reports(path)

    def test_license_travels_with_the_userscript(self):
        notice = (ROOT / 'LICENSE').read_text('utf-8').strip()
        self.assertTrue(notice.startswith('MIT License\n'))
        self.assertIn(notice, JS)
        self.assertRegex(JS, r'(?m)^// @license\s+MIT$')

    def test_public_build(self):
        self.assertTrue(JS.startswith('// ==UserScript=='))
        self.assertEqual(JS.count('// ==/UserScript=='), 1)
        self.assertLessEqual(len(JS.encode('utf-8')), 2_000_000)
        self.assertIn('const localOptions={};', JS)
        self.assertNotIn('（自用版）', JS)
        self.assertNotIn(' (Personal)', JS)
        for doc in ['README.md', 'README.en.md', 'README.zh-CN.md', 'AGENTS.md', 'SNAPSHOT.md']:
            content = (ROOT / doc).read_text('utf-8')
            for target in re.findall(r'\]\(([^)]+)\)', content):
                if not target.startswith('https://'):
                    name, _, anchor = target.partition('#')
                    linked = ROOT / (name or doc)
                    self.assertTrue(linked.is_file(), target)
                    if anchor:
                        headings = re.findall(r'^#+ (.+)$', linked.read_text('utf-8'), re.M)
                        self.assertIn(anchor, [h.lower().replace(' ', '-') for h in headings])

    def test_chinese_home_and_language_links(self):
        home = (ROOT / 'README.md').read_text('utf-8')
        english = (ROOT / 'README.en.md').read_text('utf-8')
        self.assertTrue(home.startswith('# 水桶牛'))
        self.assertIn('[English](README.en.md)', home)
        self.assertIn('[简体中文](README.md)', english)
        self.assertIn('默认使用简体中文', home)
        for page in [home, english]:
            self.assertNotIn('![', page)
            self.assertIn('read_snapshot.py', page)

    def test_reader_keeps_roles_and_item_locations_separate(self):
        row = dict(itemHrid='/items/demo',itemLocationHrid='/item_locations/inventory',count=2,enhancementLevel=0)
        worn = dict(row,itemLocationHrid='/item_locations/feet',count=1,enhancementLevel=5)
        p = dict(name='Demo',gameMode='ironcow',inventoryRows=1,items=[row,worn],presets={'8':{'name':'Raid'}})
        second = dict(p,name='Standard',gameMode='standard',talismans=[])
        group = {'schema':'mwi-inventory-group-v1','profiles':[p,second]}
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.json'
            path.write_text(json.dumps(group),encoding='utf-8-sig')
            parsed=read_group(path)
            summary=select(parsed)
            self.assertIsNone(summary['profiles'][0]['talismans'])
            self.assertEqual(summary['profiles'][1]['talismans'],0)
            self.assertEqual(len(select(parsed,mode='ironcow')['profiles']),1)
            self.assertEqual(select(parsed,role='Demo',item='demo')[0]['items'],[row,worn])
            self.assertEqual(select(parsed,role='Demo',section='presets',key='8')[0]['presets'],p['presets'])
            with self.assertRaises(ValueError):
                select(parsed,role='unknown')
            with self.assertRaises(ValueError):
                select(parsed,role='Demo',section='talismans')
            p['inventoryRows']=2
            path.write_text(json.dumps(group),encoding='utf-8')
            with self.assertRaises(ValueError):
                read_group(path)

    def test_metadata(self):
        meta = defaultdict(list)
        for line in JS.split('// ==/UserScript==')[0].splitlines():
            match = re.fullmatch(r'//\s+@(\S+)(?:\s+(.+))?', line)
            if match:
                meta[match[1]].append(match[2] or '')
        for key in ('name', 'name:en', 'name:zh-CN', 'description', 'description:en',
                    'namespace', 'version', 'run-at'):
            self.assertEqual(len(meta[key]), 1, key)
            self.assertTrue(meta[key][0], key)
        self.assertRegex(meta['version'][0], r'^\d+\.\d+\.\d+$')
        self.assertIn('MWI Herd · '+meta['version'][0]+'</small>', JS)
        self.assertRegex(meta['description'][0], r'[\u4e00-\u9fff]')
        self.assertNotRegex(meta['description:en'][0], r'[\u4e00-\u9fff]')
        self.assertEqual(meta['noframes'], [''])
        self.assertCountEqual(meta['match'], ['https://www.milkywayidlecn.com/game*', LAYU+'*'])
        self.assertCountEqual(meta['grant'], ['unsafeWindow','GM_getValue','GM_setValue',
                                               'GM_deleteValue','GM_listValues','GM_addValueChangeListener'])
        for key in ('connect','require','resource','include','downloadURL','updateURL'):
            self.assertNotIn(key, meta, 'Review changes to external access and distribution')


class Behavior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.driver = sync_playwright().start()
        cls.browser = cls.driver.chromium.launch(channel=BROWSER, headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.driver.stop()

    def setUp(self):
        self.ctx = self.browser.new_context(locale='en-US', service_workers='block')
        self.ctx.set_default_timeout(8000)
        self.ctx.add_init_script(GM)
        self.errors = []
        self.ctx.on('page', lambda p: p.on('pageerror', lambda e: self.errors.append(str(e))))
        def local(route):
            if route.request.resource_type == 'document' and route.request.url.startswith((GAME, LAYU)):
                route.fulfill(content_type='text/html', body='<div id="root"><div class="GamePage_main"></div></div>')
            else:
                self.errors.append(route.request.resource_type)
                route.abort()
        self.ctx.route('**/*',local)

    def tearDown(self):
        self.ctx.close()
        self.assertEqual(self.errors, [])

    def scan(self, state):
        p = boot(self.ctx,state)
        p.click('#open')
        p.click('#extras>summary')
        p.wait_for_selector('[data-do="page:team"]')
        p.select_option('#language','en')
        return p

    def test_one_click_character_export(self):
        state=sample(101)
        state['characterSetting'].update(labyrinthMaxAttemptsPerRoom=7,labyrinthRushForExitFloor=2,
                                         labyrinthSkipDryad=60,labyrinthTorchHrid='/items/basic_torch')
        state['characterActions']=[dict(actionHrid='/actions/woodcutting/test_tree',currentCount=12,
                                       hasMaxCount=True,maxCount=32,privateField='NEVER_EXPORT')]
        state['communityBuffs']=[dict(hrid='/community_buff_types/experience',level=11,
                                     expireTime='2030-01-01T12:00:00Z',privateField='NEVER_EXPORT')]
        state['characterBuffs']=[]
        state['characterAbilityMap']['/abilities/invincible']['experience']=730.5
        state['actionTypeDrinkSlotsDict']={'/action_types/woodcutting':[{'itemHrid':'/items/efficiency_tea'}]}
        state['characterItemMap'].append(dict(itemHrid='/items/holy_hatchet',itemLocationHrid='/item_locations/woodcutting_tool',
                                            count=1,enhancementLevel=7))
        state['characterLoadoutDict']['55']['wearableMap']['/item_locations/woodcutting_tool']='101::/item_locations/inventory::/items/holy_hatchet::7'
        p=boot(self.ctx,state)
        expect(p.locator('#quick')).to_be_visible(timeout=1000)
        with p.expect_download() as event:
            p.click('#quick')
        output=event.value
        self.assertTrue(output.suggested_filename.startswith('MWI-inventory-1-'))
        raw=output.path().read_text('utf-8')
        self.assertNotIn('NEVER_EXPORT',raw)
        group=json.loads(raw)
        self.assertEqual(group['schema'],'mwi-inventory-group-v1')
        self.assertEqual(group['scan']['characters'],1)
        self.assertEqual(group['scan']['duplicateReplies'],0)
        self.assertEqual(group['scan']['unreadableReplies'],0)
        self.assertEqual(group['exporter']['name'],'MWI Herd')
        self.assertEqual(select(read_group(output.path()))['profiles'][0]['skills'],17)
        q=group['profiles'][0]
        self.assertNotIn('id',q)
        self.assertEqual(q['inventoryRows'],10)
        self.assertEqual(len(q['items']),11)
        self.assertEqual(q['actionQueue'][0]['currentCount'],12)
        self.assertEqual(q['communityBuffs'][0]['level'],11)
        self.assertEqual(q['personalBuffs'],[])
        self.assertEqual(q['abilityXp']['/abilities/invincible'],730.5)
        self.assertEqual(q['skillingDrinks']['woodcutting'][0],'/items/efficiency_tea')
        self.assertEqual(q['labSettings']['maxAttemptsPerRoom'],7)
        self.assertEqual(q['labSettings']['rushForExitFloor'],2)
        self.assertEqual(q['labSettings']['skipThresholds']['dryad'],60)
        self.assertNotIn('siren',q['labSettings']['skipThresholds'])
        self.assertEqual(q['presets']['55']['tools']['woodcutting_tool']['enhancementLevel'],7)
        expect(p.locator('#extras')).not_to_have_attribute('open','')
        expect(p.locator('[data-do="page:team"]')).to_be_hidden()
        self.assertEqual(len(self.ctx.pages),1)
        p.set_viewport_size({'width':360,'height':750})
        for locale in ['zh','en']:
            p.select_option('#language',locale)
            self.assertTrue(p.locator('section').evaluate('el=>el.scrollWidth<=el.clientWidth'))

    def test_quick_export_warns_about_unreadable_tab(self):
        bad=sample(102)
        del bad['characterSkillMap']['/skills/magic']
        boot(self.ctx,bad)
        p=boot(self.ctx,sample(101))
        files=[]
        p.on('download',lambda d:files.append(d))
        p.click('#quick')
        expect(p.locator('#note')).to_contain_text('部分标签页未就绪')
        self.assertFalse(files)
        group=download(p,'inventory')
        self.assertEqual(group['scan']['unreadableReplies'],1)
        self.assertEqual([v['name'] for v in group['profiles']],['Demo101'])

    def test_chinese_default_and_saved_english(self):
        p = boot(self.ctx,sample(101))
        expect(p.locator('#quick')).to_have_text('水桶牛 · 导出快照')
        p.click('#open')
        expect(p.locator('.snapshot')).to_contain_text('角色快照')
        expect(p.locator('[data-do=inventory]')).to_have_text('合并库存 JSON')
        p.select_option('#language','en')
        expect(p.locator('.snapshot')).to_contain_text('Character snapshot')
        expect(p.locator('[data-do=inventory]')).to_have_text('Inventory JSON')
        other = boot(self.ctx,sample(102))
        expect(other.locator('#quick')).to_have_text('MWI Herd · Export')
        self.assertEqual(other.input_value('#language'),'en')

    def test_full_inventory_includes_unslotted_stones_and_live_changes(self):
        state=sample(101)
        state['character']['gameMode']='ironcow'
        state['characterSkillMap']['/skills/attack']['experience']=123456.75
        mod={'hrid':'/talisman_modifiers/attack_experience','grade':3}
        active=dict(id=41,talismanTypeHrid='/talisman_types/combat',modifiers=[mod],slotIndex=1,
                    lockedModifierHrid=mod['hrid'],pendingModifiers=[dict(mod,grade=6)],privateField='NEVER_EXPORT')
        spare=dict(id=42,talismanTypeHrid='/talisman_types/skilling',slotIndex=0,groupNumber=2,
                   modifiers=[dict(hrid='/talisman_modifiers/brewing_speed',grade=2)])
        state['characterTalismanMap']={'41':active,'42':spare}
        state['characterLoadoutDict']['55'].update(talismanIdMap={'1':'42'},slottedTalismans=[])
        state['characterLoadoutDict']['56']=dict(id=56,name='Other',talismanIdMap={'1':42})
        p=self.scan(state)
        # A new roll is made after opening the panel, before clicking Export.
        p.evaluate("""() => {
          const all = new Map(Object.values(fixture.characterTalismanMap).map(x=>[x.id,x]));
          all.set(43,{...all.get(41),id:43,slotIndex:0,modifiers:[...all.get(41).modifiers,
            {hrid:'/talisman_modifiers/melee_accuracy',grade:1}]});
          fixture.characterTalismanMap=all;
        }""")
        profile=download(p,'inventory')['profiles'][0]
        self.assertIn('talismans',profile)
        stones={x['id']:x for x in profile['talismans']}
        self.assertEqual(set(stones),{41,42,43})
        self.assertEqual(len(profile['talismans']),3)
        self.assertEqual(profile['gameMode'],'ironcow')
        self.assertEqual(profile['skillXp']['attack'],123456.75)
        self.assertEqual(profile['inventoryRows'],len(state['characterItemMap']))
        self.assertEqual(stones[41]['lockedModifierHrid'],mod['hrid'])
        self.assertEqual(stones[41]['pendingModifiers'][0]['grade'],6)
        self.assertEqual(stones[42]['slotIndex'],0)
        self.assertEqual(stones[42]['groupNumber'],2)
        self.assertEqual(len(stones[43]['modifiers']),2)
        for key in ['55','56']:
            self.assertEqual(profile['presets'][key]['talismanIdMap'],{'1':42})
            self.assertEqual(profile['presets'][key]['slottedTalismans'][0]['modifiers'],spare['modifiers'])
        self.assertEqual(profile['talismanStatus'],'complete')
        expect(p.locator('#body')).to_contain_text('G6')
        expect(p.locator('#body')).to_contain_text('Talismans · 3')
        p.select_option('#language','zh')
        for text in ['铁牛','攻击经验 G3','近战精准度 G1','冲泡速度 G2','待确认','锁定']:
            expect(p.locator('#body')).to_contain_text(text)
        p.select_option('#language','en')
        p.click('[data-do="page:team"]')
        self.choose_zone(p)
        player=download(p,'teamfile')['players'][0]
        self.assertEqual(player['slottedTalismans'],[dict(slotIndex=1,talismanTypeHrid=active['talismanTypeHrid'],modifiers=[mod])])
        self.assertNotIn('talismans',player)
        self.assertNotIn('pendingModifiers',str(player))

    def test_four_tabs_and_reused_talisman_ids(self):
        tabs=[]
        for i in range(101,105):
            state=sample(i)
            state['character']['gameModeHrid']='/game_modes/'+('standard' if i==104 else 'ironcow')
            state['characterTalismanDict']={'8':dict(talismanTypeHrid='/talisman_types/combat',
                modifiers=[dict(hrid='/talisman_modifiers/thorns',grade=i-100)])}
            tabs.append(boot(self.ctx,state))
        p=tabs[0]
        p.click('#open')
        expect(p.locator('[data-do^="who:"]')).to_have_count(4)
        group=download(p,'inventory')
        self.assertEqual(len(group['profiles']),4)
        for profile in group['profiles']:
            number=int(profile['name'][-1])
            self.assertEqual(profile['gameMode'],'standard' if number==4 else 'ironcow')
            self.assertEqual(profile['talismans'][0]['id'],8)
            self.assertEqual(profile['talismans'][0]['modifiers'][0]['grade'],number)
        tabs[-1].close()
        p.click('[data-do=inventory]')
        expect(p.locator('#note')).to_contain_text('响应的角色变了')
        expect(p.locator('[data-do^="who:"]')).to_have_count(3)

    def test_talisman_coverage_and_character_boundaries(self):
        p=self.scan(sample(101))
        def export():
            info=p.locator('#body details').last
            if not info.evaluate('el=>el.open'):
                info.locator('summary').click()
            return download(p,'report')['profiles'][0]
        missing=export()
        self.assertIsNone(missing['talismans'])
        self.assertEqual(missing['talismanStatus'],'unavailable')
        p.evaluate('fixture.characterTalismans=[]')
        empty=export()
        self.assertEqual(empty['talismans'],[])
        self.assertEqual(empty['talismanStatus'],'complete')
        p.evaluate("""() => {
            fixture.characterTalismans=[{id:7,talismanTypeHrid:'/talisman_types/combat',
              modifiers:[{hrid:'/talisman_modifiers/thorns',grade:0}]}];
            fixture.characterLoadoutDict[55].talismanIdMap={1:88};
        }""")
        partial=export()
        self.assertEqual(partial['talismanStatus'],'partial')
        self.assertEqual(partial['presets']['55']['talismanIdMap'],{'1':88})
        self.assertEqual(partial['presets']['55']['slottedTalismans'],[])
        p.evaluate('fixture.characterTalismans[0].characterId=102')
        p.click('#scan')
        expect(p.locator('#note')).to_contain_text('another character')
        expect(p.locator('[data-do=inventory]')).to_have_count(0)

    def test_isolated_chrome_world_and_rescan(self):
        # The game owns the DOM's JS properties. The userscript has its own wrappers.
        p=self.ctx.new_page()
        p.goto(GAME+'101')
        p.evaluate(FIXTURE,sample(101))
        p.evaluate("document.addEventListener('herd-read',()=>window.sawReply=true,true)")
        cdp=self.ctx.new_cdp_session(p)
        frame=cdp.send('Page.getFrameTree')['frameTree']['frame']['id']
        isolated=cdp.send('Page.createIsolatedWorld',{'frameId':frame,'worldName':'herd-test'})['executionContextId']
        def run(code):
            response=cdp.send('Runtime.evaluate',{'contextId':isolated,'expression':code,'returnByValue':True})
            self.assertNotIn('exceptionDetails',response)
            return response['result'].get('value')
        self.assertTrue(run('!document.querySelector(".GamePage_main").__reactFiber$test'))
        run(GM+JS.replace("mode:'closed'","mode:'open'"))
        p.click('#open')
        expect(p.locator('#scan')).to_be_enabled()
        self.assertEqual(p.locator('[data-do^="who:"]').count(),1,p.inner_text('#note'))
        expect(p.locator('#body')).to_contain_text('214 / 360')
        p.evaluate("Array.from(fixture.characterItemMap.values()).find(x=>x.itemHrid==='/items/basic_torch').count=307")
        p.click('#scan')
        expect(p.locator('#body')).to_contain_text('307 / 360')
        self.assertFalse(p.evaluate('Boolean(window.sawReply)'))
        p.evaluate('fixture.character.id=102')
        p.click('#scan')
        expect(p.locator('#note')).to_contain_text('不一致')
        expect(p.locator('[data-do=inventory]')).to_have_count(0)
        self.assertEqual(p.locator('script').count(),0)

    def test_later_mount_and_current_root(self):
        p=boot(self.ctx,sample(101))
        p.evaluate("""() => {
          const main=document.querySelector('.GamePage_main');
          delete main.__reactFiber$test;
          const root=document.querySelector('#root');
          root.__reactContainer$old={};
          root.__reactContainer$active={current:{child:{stateNode:{state:fixture}}}};
        }""")
        p.click('#open')
        expect(p.locator('#scan')).to_be_enabled()
        self.assertEqual(p.locator('[data-do^="who:"]').count(),1,p.inner_text('#note'))

    def test_loading_then_populated_game_page(self):
        p=boot(self.ctx,sample(101))
        p.evaluate("""() => {
            const wrap=document.querySelector('.GamePage_main');
            delete wrap.__reactFiber$test;
            const node=document.createElement('div');
            node.className='GamePage_gamePage__example';
            wrap.appendChild(node);
            setTimeout(()=>{node.__reactInternalInstance$loaded={return:{stateNode:{state:fixture}}}},400);
        }""")
        p.click('#open')
        expect(p.locator('[data-do^="who:"]')).to_have_count(1,timeout=7000)

    @staticmethod
    def choose_zone(p):
        p.fill('#zone','/actions/combat/example_zone')
        p.fill('#tier','2')
        p.fill('#hours','8')

    def test_unassigned_rooms_and_missing_zone(self):
        state=sample(101)
        state['characterSetting']={}
        p=self.scan(state)
        expect(p.locator('#library')).to_have_count(0)
        p.click('[data-do=rooms]')
        expect(p.locator('[data-do=orig]')).to_have_count(0)
        expect(p.locator('[data-do=new]')).to_have_count(0)
        p.click('[data-do="page:team"]')
        expect(p.locator('#zone')).to_have_value('')
        expect(p.locator('#tier')).to_have_value('')
        p.click('[data-do=teamfile]')
        expect(p.locator('#note')).to_contain_text('zone')
        self.choose_zone(p)
        data=download(p,'teamfile')
        self.assertEqual(data['simulationSettings']['zoneHrid'],'/actions/combat/example_zone')
        self.assertEqual(data['simulationSettings']['difficultyTier'],2)

    def test_team_prefill_only_when_current_actions_agree(self):
        first,second=sample(101),sample(102)
        first['characterActions']=[dict(actionHrid='/actions/combat/demo_zone',difficultyTier=2)]
        second['characterActions']=[dict(actionHrid='/actions/combat/demo_zone',difficultyTier=3)]
        other=boot(self.ctx,second)
        p=self.scan(first)
        p.click('[data-do="page:team"]')
        expect(p.locator('#zone')).to_have_value('')
        expect(p.locator('#tier')).to_have_value('')
        p.select_option('#sel102','skip')
        expect(p.locator('#zone')).to_have_value('/actions/combat/demo_zone')
        expect(p.locator('#tier')).to_have_value('2')
        other.close()

    def test_single_character_stock_and_duplicate_tab(self):
        other = boot(self.ctx,sample(101))
        p = self.scan(sample(101))
        expect(p.locator('[data-do^="who:"]')).to_have_count(1)
        expect(p.locator('#body')).to_contain_text('counted once')
        expect(p.locator('#body')).to_contain_text('214 / 360')
        self.assertEqual(download(p,'inventory')['scan']['duplicateReplies'],1)
        other.close()

    def test_missing_skill_and_role_switch(self):
        p=boot(self.ctx,sample(101))
        p.evaluate("fixture.characterSkillMap.delete('/skills/magic')")
        p.click('#open')
        expect(p.locator('#note')).to_contain_text('17 项技能')
        p.select_option('#language','en')
        expect(p.locator('[data-do=inventory]')).to_have_count(0)
        p.evaluate("fixture.characterSkillMap.set('/skills/magic',{level:120})")
        p.evaluate('fixture.character.id=102')
        p.click('#scan')
        expect(p.locator('#note')).to_contain_text('does not match the URL')
        p.evaluate('fixture.character.id=101')
        p.click('#scan')
        p.evaluate("""() => {
            history.replaceState(null, '', '?characterId=102');
            fixture.character={id:102,name:'Demo102'};
            for (const x of fixture.characterItemMap.values()) x.characterId=102;
        }""")
        expect(p.locator('#note')).to_contain_text('changed during the scan')
        expect(p.locator('[data-do=inventory]')).to_have_count(0)

    def test_route_order_levels_and_export_scope(self):
        boot(self.ctx,sample(102))
        p=self.scan(sample(101))
        def config(who):
            return dict(name=f'Demo{who}', equipment={}, abilities=[dict(abilityHrid='/abilities/invincible',level=1)],
                        combatScrolls={'/items/example': True}, inventoryRows=99, privateField='NEVER_EXPORT')
        def upload(name,data):
            p.set_input_files('#files',dict(name=name+'.json',mimeType='application/json',
                                           buffer=json.dumps(data).encode()))
        upload('missing',dict(format='mwi-vue-solo',player=config(999)))
        expect(p.locator('#note')).to_contain_text('No unique match')
        expect(p.locator('#source')).to_have_count(0)
        upload('party',dict(format='mwi-vue-group', players=[config(102),config(101)],
                            simulationSettings=dict(combatScrollsEnabled=True,zoneHrid='/actions/combat/test_area',difficultyTier=1,simulationTimeHours=3)))
        p.wait_for_selector('#source')
        p.click('[data-do="page:team"]')
        team=download(p,'teamfile')
        self.assertEqual([r['name'] for r in team['players']],['Demo102','Demo101'])
        self.assertFalse(team['simulationSettings']['combatScrollsEnabled'])
        self.assertEqual(team['simulationSettings']['zoneHrid'],'/actions/combat/test_area')
        self.assertEqual(team['simulationSettings']['difficultyTier'],1)
        self.assertEqual(team['simulationSettings']['simulationTimeHours'],3)
        for r in team['players']:
            self.assertEqual(r['abilities'][0]['level'],25)
            self.assertEqual(r['combatScrolls'],{})
            self.assertTrue({'id','selected','name','levels','abilityLevels','equipment','abilities',
                             'food','drinks','triggerMap','slottedTalismans','houseRooms','guildBuffs',
                             'achievements','combatScrolls'} == set(r))
        p.select_option('#sel102','skip')
        single=download(p,'teamfile')
        self.assertEqual([r['name'] for r in single['players']],['Demo101'])

    def test_blocked_popup_and_old_scan(self):
        p=self.scan(sample(101))
        p.click('[data-do="page:team"]')
        self.choose_zone(p)
        p.evaluate('window.open=()=>null')
        p.click('[data-do=team]')
        expect(p.locator('#note')).to_contain_text('Allow pop-ups')
        self.assertFalse(p.evaluate("Object.keys(localStorage).some(k=>k.startsWith('water-v1:team:'))"))
        p.evaluate('''() => { const now=Date.now(); Date.now=()=>now+301000 }''')
        p.click('[data-do=team]')
        expect(p.locator('#note')).to_contain_text('five minutes')

    def test_partial_refresh_cannot_send_a_stale_teammate(self):
        boot(self.ctx,sample(102))
        p=self.scan(sample(101))
        expect(p.locator('[data-do^="who:"]')).to_have_count(2)
        p.click('[data-do=rooms]')
        p.clock.set_fixed_time(p.evaluate('Date.now()') / 1000 + 310)
        p.click('[data-do=recheck]')
        expect(p.locator('#note')).to_contain_text('Current character refreshed')
        p.click('[data-do="page:team"]')
        self.choose_zone(p)
        p.evaluate('() => { window.open=()=>{window.openAttempted=true;return null} }')
        self.assertFalse(p.evaluate('Boolean(window.openAttempted)'))
        p.click('[data-do=team]')
        self.assertFalse(p.evaluate('Boolean(window.openAttempted)'), 'Stale teammate reached LayU handoff')
        expect(p.locator('#note')).to_contain_text('Demo102')
        p.select_option('#language','zh')
        p.click('[data-do=teamfile]')
        expect(p.locator('#note')).to_contain_text('Demo102')
        p.select_option('#sel102','skip')
        self.choose_zone(p)
        team=download(p,'teamfile')
        self.assertEqual([r['name'] for r in team['players']],['Demo101'])

    def test_expired_transfer_and_plain_layu_tab(self):
        p=self.ctx.new_page()
        p.goto(LAYU+'#simulator')
        p.evaluate(JS)
        expect(p.locator('#mwi-allround')).to_have_count(0)
        draft='00000000-0000-0000-0000-000000000001'
        p.goto(LAYU+'?cowDraft='+draft+'#simulator')
        p.evaluate("""id=>GM_setValue('water-v1:team:'+id,
           {time:Date.now()-92000,payload:{players:[{name:'Expired'}]}})""",draft)
        p.evaluate(JS)
        expect(p.locator('#mwi-allround')).to_have_count(0)
        self.assertEqual(p.evaluate('localStorage.length'),0)


if __name__=='__main__':
    unittest.main()
