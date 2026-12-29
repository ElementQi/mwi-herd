"""Offline release checks using synthetic data only. No Greasy Fork access."""
import json
import re
import unittest
from collections import defaultdict

from playwright.sync_api import expect, sync_playwright
from test_smoke import BROWSER, FIXTURE, GAME, GM, JS, LAYU, ROOT, boot, download, sample


class Distribution(unittest.TestCase):
    def test_public_build(self):
        self.assertTrue(JS.startswith('// ==UserScript=='))
        self.assertEqual(JS.count('// ==/UserScript=='), 1)
        self.assertLessEqual(len(JS.encode('utf-8')), 2_000_000)
        self.assertIn('const bundled={};', JS, 'Only distribute the empty public library')
        self.assertNotIn('（自用版）', JS)
        self.assertNotIn(' (Personal)', JS)
        for doc in ['README.md', 'README.en.md', 'README.zh-CN.md', 'AGENTS.md']:
            content = (ROOT / doc).read_text('utf-8')
            for target in re.findall(r'\]\(([^)]+)\)', content):
                if not target.startswith('https://'):
                    self.assertTrue((ROOT / target.split('#')[0]).is_file(), target)

    def test_chinese_home_and_language_links(self):
        home = (ROOT / 'README.md').read_text('utf-8')
        english = (ROOT / 'README.en.md').read_text('utf-8')
        self.assertTrue(home.startswith('# 水桶牛'))
        self.assertIn('[English](README.en.md)', home)
        self.assertIn('[简体中文](README.md)', english)
        self.assertIn('默认使用简体中文', home)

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
        p.wait_for_selector('[data-do="page:team"]')
        p.select_option('#language','en')
        return p

    def test_chinese_default_and_saved_english(self):
        p = boot(self.ctx,sample(101))
        expect(p.locator('#open')).to_have_text('水桶牛 · 分析')
        p.click('#open')
        expect(p.locator('#body')).to_contain_text('全职业进度')
        expect(p.locator('[data-do=inventory]')).to_have_text('合并库存 JSON')
        p.select_option('#language','en')
        expect(p.locator('#body')).to_contain_text('All skills')
        expect(p.locator('[data-do=inventory]')).to_have_text('Inventory JSON')
        other = boot(self.ctx,sample(102))
        expect(other.locator('#open')).to_have_text('MWI Herd · Scan')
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
        profile=download(p,'exportAll')['profiles'][0]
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
        expect(p.locator('#body')).to_contain_text('cores to craft 0')
        p.select_option('#language','zh')
        for text in ['铁牛','攻击经验 G3','近战精准度 G1','冲泡速度 G2','待确认','锁定']:
            expect(p.locator('#body')).to_contain_text(text)
        p.select_option('#language','en')
        p.click('[data-do="page:team"]')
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
        p.locator('#body summary').last.click()
        group=download(p,'inventory')
        self.assertEqual(len(group['profiles']),4)
        for profile in group['profiles']:
            number=int(profile['name'][-1])
            self.assertEqual(profile['gameMode'],'standard' if number==4 else 'ironcow')
            self.assertEqual(profile['talismans'][0]['id'],8)
            self.assertEqual(profile['talismans'][0]['modifiers'][0]['grade'],number)
        tabs[-1].close()
        p.click('[data-do=exportAll]')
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

    def test_single_character_costs_and_duplicate_tab(self):
        other = boot(self.ctx,sample(101))
        p = self.scan(sample(101))
        expect(p.locator('[data-do^="who:"]')).to_have_count(1)
        expect(p.locator('#body')).to_contain_text('counted once')
        expect(p.locator('#body')).to_contain_text('Refill in 15 batches')
        for name, gap in [('Ethereal Fabric',500),('Dragon Leather',25),
                          ('Eternal Cheese',629),('Ancient Lumber',270)]:
            row = p.locator('tr').filter(has_text=name)
            expect(row.locator('td').last).to_have_text(f'Need {gap}')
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
                            simulationSettings=dict(combatScrollsEnabled=True)))
        p.wait_for_selector('#source')
        p.click('[data-do="page:team"]')
        team=download(p,'teamfile')
        self.assertEqual([r['name'] for r in team['players']],['Demo102','Demo101'])
        self.assertFalse(team['simulationSettings']['combatScrollsEnabled'])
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
        p.click('[data-do=mimic]')
        p.clock.set_fixed_time(p.evaluate('Date.now()') / 1000 + 310)
        p.click('[data-do=recheck]')
        expect(p.locator('#note')).to_contain_text('Current character refreshed')
        p.click('[data-do="page:team"]')
        p.evaluate('() => { window.open=()=>{window.openAttempted=true;return null} }')
        self.assertFalse(p.evaluate('Boolean(window.openAttempted)'))
        p.click('[data-do=team]')
        self.assertFalse(p.evaluate('Boolean(window.openAttempted)'), 'Stale teammate reached LayU handoff')
        expect(p.locator('#note')).to_contain_text('Demo102')
        p.select_option('#language','zh')
        p.click('[data-do=teamfile]')
        expect(p.locator('#note')).to_contain_text('Demo102')
        p.select_option('#sel102','skip')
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
