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
        p.select_option('#language','en')
        expect(p.locator('#body')).to_contain_text('All skills')
        other = boot(self.ctx,sample(102))
        expect(other.locator('#open')).to_have_text('MWI Herd · Scan')
        self.assertEqual(other.input_value('#language'),'en')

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
