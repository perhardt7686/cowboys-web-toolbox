#!/usr/bin/env python3
"""Synthetic, no-account activity and reading dropdown visual regression."""
import asyncio
import re
from pathlib import Path
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
URL='http://127.0.0.1:8765/community.html?preview=1&role=member'
# Retain the real shipped page markup and all of its CSS, plus the production
# config, Arcade shell (which really mounts and docks Family Fun), and Reading
# Comfort module. The other entry scripts perform their own asynchronous
# account/session reads and may clear the synthetic approved-member feed at
# arbitrary times. This fixture supplies deterministic member events instead.
# Real auth/RPC security remains covered by the untouched full unit/DB suite.
SOURCE_PAGE=(ROOT/'docs'/'community.html').read_text()
FIXTURE_ENTRIES={'community-config.js','commons-arcade-shell.mjs','community-board-accessibility.mjs'}
def retain_fixture_entry(match):
    src=re.search(r'src="([^"]+)"',match.group(0))
    return match.group(0) if src and src.group(1).split('?')[0] in FIXTURE_ENTRIES else ''
FIXTURE_HTML=re.sub(r'<script\b[^>]*>.*?</script>',retain_fixture_entry,SOURCE_PAGE,flags=re.DOTALL|re.IGNORECASE)
assert all(name in FIXTURE_HTML for name in FIXTURE_ENTRIES)

async def main():
 async with async_playwright() as playwright:
  browser=await playwright.chromium.launch(headless=True)
  try:
   for width in (375,430,768):
    page=await browser.new_page(viewport={'width':width,'height':844},has_touch=True,device_scale_factor=1)
    await page.route(URL,lambda route:route.fulfill(body=FIXTURE_HTML,content_type='text/html'))
    await page.add_init_script("""window.__fixtureClears=[];
      for(const kind of ['family-unified-scoreboard-clear','family-retro-scoreboard-clear'])
        window.addEventListener(kind,()=>window.__fixtureClears.push(kind));""")
    await page.goto(URL,wait_until='domcontentloaded',timeout=30000)
    await expect(page.locator('#family-reading-menu')).to_have_count(1)
    # The actual page's shell must mount the actual marquee without manual
    # fallback mounting. No account/feed is present before the fixture events.
    await expect(page.locator('#arcade-shell')).to_have_count(1)
    await expect(page.locator('#conversations > #arcade-family-fun')).to_have_count(1)
    await page.locator('#conversations').evaluate('(board)=>board.hidden=false')
    await expect(page.locator('#arcade-family-fun')).to_be_visible()
    await expect(page.locator('#arcade-family-fun .family-fun-status')).to_contain_text('Member-only')
    await expect(page.locator('#arcade-family-fun .family-fun-game-chip').first).to_have_attribute('data-family-fun-game','streetrod')
    await page.evaluate("""async()=>{
      const member='00000000-0000-4000-8000-000000000001';
      const scores={mahjong:{entries:[{rank:1,name:'Ana',score:2470,mine:false}]},
        hotrod:{entries:[{rank:1,name:'Cowboy',score:1900,mine:true}]},
        wordle:{entries:[{rank:1,name:'Tyler',score:180,mine:false}]}};
      window.dispatchEvent(new CustomEvent('family-unified-scoreboard',
        {detail:{member,games:scores,plateAccess:false,asOf:'2026-11-20T12:05:00Z'}}));
      window.dispatchEvent(new CustomEvent('family-arcade-recent-activity',
        {detail:{member,asOf:'2026-11-20T12:05:00Z',games:{
          mahjong:{lastPlayedAt:'2026-11-20T12:02:00Z',lastPlayer:'Ana',actionsToday:3,yourActionsToday:0},
          streetrod:{lastPlayedAt:'2026-11-20T10:20:00Z',lastPlayer:'Cowboy',actionsToday:2,yourActionsToday:2},
          wordle:{lastPlayedAt:'2026-11-19T18:00:00Z',lastPlayer:'Tyler',actionsToday:0,yourActionsToday:0}
        }}}));
    }""")
    board=page.locator('#arcade-family-fun')
    await expect(board).to_be_visible()
    cards=board.locator('.family-fun-game-chip')
    await expect(cards).to_have_count(11)
    assert await cards.first.get_attribute('data-family-fun-game')=='mahjong'
    assert await cards.first.get_attribute('data-most-recent')=='true'
    await expect(cards.first.locator('.family-fun-chip-time')).to_contain_text('07:02')
    await expect(cards.first.locator('.family-fun-chip-activity')).to_contain_text('Ana')
    assert await cards.first.locator('.family-fun-chip-leader').count()==1
    assert await board.evaluate('(el)=>el.scrollWidth<=window.innerWidth+1')
    # Check actual shell dock, not a synthetic replacement menu; closing it
    # must return the same marquee and preserve recency and member data.
    await page.locator('#arcade-shell').evaluate('(menu)=>menu.hidden=false')
    await expect(page.locator('#arcade-menu-view > #arcade-family-fun')).to_have_count(1)
    await expect(cards.first).to_have_attribute('data-family-fun-game','mahjong')
    await page.locator('#arcade-shell').evaluate('(menu)=>menu.hidden=true')
    await expect(page.locator('#conversations > #arcade-family-fun')).to_have_count(1)
    await expect(cards.first).to_have_attribute('data-family-fun-game','mahjong')
    reading=page.locator('#family-reading-menu')
    await expect(reading).to_be_visible()
    assert await reading.get_attribute('open') is None
    await reading.locator('summary').click()
    assert await reading.get_attribute('open') is not None
    await expect(reading.locator('#family-read-toggle')).to_be_visible()
    await reading.locator('#family-read-toggle').click()
    assert await page.locator('body').evaluate("(el)=>el.classList.contains('family-easy-read')")
    await reading.press('Escape')
    assert await reading.get_attribute('open') is None
    await reading.locator('summary').click()
    await expect(reading.locator('.family-reading-current')).to_have_text('Large')
    await reading.locator('#family-read-toggle').click()
    await reading.locator('summary').click()
    await page.evaluate("""()=>{
      const member='00000000-0000-4000-8000-000000000001';
      window.dispatchEvent(new CustomEvent('family-arcade-recent-activity',
        {detail:{member,asOf:'2026-11-20T12:08:00Z',games:{
          mahjong:{lastPlayedAt:'2026-11-20T12:02:00Z',lastPlayer:'Ana',actionsToday:3},
          wordle:{lastPlayedAt:'2026-11-20T12:07:00Z',lastPlayer:'Tyler',actionsToday:1}
        }}}));
    }""")
    assert await cards.first.get_attribute('data-family-fun-game')=='wordle'
    await cards.first.click()
    await expect(board.locator('.family-fun-game-activity')).to_contain_text('Tyler')
    await expect(board.locator('.family-fun-game-activity')).to_contain_text('07:07')
    await board.locator('.family-fun-home').click()
    assert await cards.first.get_attribute('data-family-fun-game')=='wordle'
    (ROOT/'reports').mkdir(exist_ok=True)
    await board.screenshot(path=str(ROOT/'reports'/f'family-fun-recent-{width}.png'),animations='disabled')
    await reading.locator('summary').click()
    await reading.screenshot(path=str(ROOT/'reports'/f'reading-dropdown-{width}.png'),animations='disabled')
    window=await reading.bounding_box()
    assert window and window['x']>=0 and window['x']+window['width']<=width+1
    # Fail if the harness unexpectedly loaded an auth/session clear source.
    assert await page.evaluate('window.__fixtureClears')==[]
    await page.evaluate("window.dispatchEvent(new Event('family-unified-scoreboard-clear'))")
    await expect(board.locator('.family-fun-status')).to_contain_text('Member-only')
    await expect(cards.first).to_have_attribute('data-family-fun-game','streetrod')
    assert await cards.evaluate_all("nodes=>nodes.every(el=>!el.dataset.lastPlayed&&!el.dataset.mostRecent)")
    assert await board.locator('.family-fun-chip-time').count()==0
    assert 'Tyler' not in await board.inner_text() and 'Ana' not in await board.inner_text()
    assert await page.evaluate('window.__fixtureClears')==['family-unified-scoreboard-clear']
    print('PASS',width,'px recency, player, Eastern 24-hour, approved-member reset, reading dropdown')
    await page.close()
  finally:
   await browser.close()
if __name__=='__main__':asyncio.run(main())
