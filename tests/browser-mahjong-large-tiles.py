#!/usr/bin/env python3
"""Measured accessibility acceptance using actual Mahjong modules and a synthetic approved-member RPC."""
import asyncio
import re
from pathlib import Path
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
URL="http://127.0.0.1:8765/__mahjong_large_fixture__/community.html"
STYLES=''.join(f'<link rel="stylesheet" href="/{s}">' for s in re.findall(
    r'<link rel="stylesheet" href="([^"]+)"', (ROOT/'docs/community.html').read_text()) if not s.startswith('http'))
HTML=f"""<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<base href="/">{STYLES}</head>
<body class="community-page"><section id="conversations"><main class="community-main"></main></section>
<script>window.COWBOY_COMMUNITY_CONFIG={{enabled:true,supabaseUrl:'https://example.test',publishableKey:'fixture'}};</script>
<script type="module" src="/commons-mahjong.mjs?v=keyboard1-classic1-turtle4-awards2-nature2-large1"></script>
</body></html>"""
SUPABASE_STUB="""const uid='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const tiles=[];
for(let y=0;y<6;y++)for(let x=0;x<8;x++)tiles.push({id:tiles.length,x,y,z:0,s:y+1,gone:false});
for(let y=1;y<4;y++)for(let x=1;x<7;x++)tiles.push({id:tiles.length,x,y,z:1,s:y+10,gone:false});
for(let y=2;y<4;y++)for(let x=2;x<5;x++)tiles.push({id:tiles.length,x,y,z:2,s:y+20,gone:false});
const state={run:{id:'fixture-72',level:1,score:0,pairs:0,remaining_pairs:36,tiles,moves:0,paused:false},profile:{campaign:{level:1,cleared:0,streak:0},history:[],badges:[]},rules:{name:'Fixture',max_assists:99,multiplier:1},leaders:[],progress_leaders:[]};
export function createClient(){return {
 auth:{getSession:async()=>({data:{session:{user:{id:uid}}}}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}})},
 rpc:async(name,args)=>{if(name==='community_mahjong_state')return {data:state,error:null};
  if(name==='community_mahjong_pair'){for(const tile of tiles)if([args.p_a,args.p_b].includes(tile.id))tile.gone=true;state.run.pairs++;state.run.remaining_pairs--;state.run.moves++;return {data:state,error:null};}
  return {data:state,error:null};}
};}"""
async def open_fixture(page,mode):
    await page.goto(URL,wait_until='domcontentloaded')
    await expect(page.locator('#mahjong-toggle')).to_be_visible()
    await expect(page.locator('#mahjong-classic-launch')).to_be_visible()
    await page.locator('#mahjong-toggle').click()
    await page.locator(f'.turtle-mode-tabs button[data-mode="{mode}"]').click()
    await page.evaluate("""()=>{
      document.body.classList.add('arcade-ready','arcade-on');
      document.documentElement.classList.add('arcade-on');
      document.body.dataset.arcadeGame='mahjong';document.body.dataset.arcadeScene='play';
      document.body.style.cssText='margin:0;padding:0;overflow:hidden';
      const host=document.getElementById('mahjong-root');
      host.classList.add('arcade-game-active');
      host.style.cssText='position:fixed;left:0;right:0;top:0;margin:0;padding:4px;box-sizing:border-box;width:100%;max-width:100%;height:'+Math.max(1,innerHeight-60)+'px;overflow:hidden';
      document.getElementById('mahjong-inside').style.height='100%';
    }""")
    await page.wait_for_timeout(200)
    await expect(page.locator('#mahjong-root')).to_have_attribute('data-mahjong-mode',mode)
    await expect(page.locator('#mahjong-classic-launch')).to_be_hidden()
    await expect(page.locator('.turtle-mode-tabs')).to_be_visible()
async def measure(page,wrap_selector,tile_selector):
    return await page.locator(wrap_selector).evaluate("""(w,selector)=>{
      const box=w.getBoundingClientRect(),tiles=[...w.querySelectorAll(selector)].map(e=>e.getBoundingClientRect());
      return {pixels:tiles[0]?.width??0,count:tiles.length,viewport:[w.clientWidth,w.clientHeight],scroll:[w.scrollWidth,w.scrollHeight],rect:{top:box.top,bottom:box.bottom,left:box.left,right:box.right},
       outside:tiles.filter(r=>r.left<box.left-2||r.right>box.right+2||r.top<box.top-2||r.bottom>box.bottom+2).length,
       overflow:getComputedStyle(w).overflow,scrollOrigin:[w.scrollLeft,w.scrollTop]}
    }""",tile_selector)
async def actual_controls(page,selector,width,height):
    b=await page.locator(selector).bounding_box()
    assert b and b['width']>=42 and b['height']>=42 and b['x']>=-1 and b['y']>=-1 and b['x']+b['width']<=width+1 and b['y']+b['height']<=height+1,(selector,width,height,b)
async def run_case(browser,mode,width,height):
    page=await browser.new_page(viewport={'width':width,'height':height},has_touch=True,device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    await page.route(URL,lambda r:r.fulfill(body=HTML,content_type='text/html'))
    await page.route('https://cdn.jsdelivr.net/**',lambda r:r.fulfill(body=SUPABASE_STUB,content_type='application/javascript',headers={'access-control-allow-origin':'*'}))
    prefix='turtle' if mode=='turtle' else 'mahjong'
    wrap='#turtle-board-scroll' if mode=='turtle' else '#mahjong-board-wrap'
    fit='#turtle-fit' if mode=='turtle' else '#mahjong-fit-button'
    large='#turtle-large' if mode=='turtle' else '#mahjong-large-button'
    tile='.turtle-tile' if mode=='turtle' else '.mahjong-tile'
    count=144 if mode=='turtle' else 72
    try:
      await open_fixture(page,mode)
      await expect(page.locator(f'{wrap} {tile}')).to_have_count(count)
      await actual_controls(page,fit,width,height)
      await actual_controls(page,large,width,height)
      # Initial all-tiles fit at the measured real board viewport.
      pre=await measure(page,wrap,tile)
      assert pre['count']==count and pre['outside']==0 and pre['pixels']>0 and min(pre['viewport'])>20,(mode,width,height,pre)
      assert pre['rect']['top']>=-1 and pre['rect']['bottom']<=height+1,(mode,width,height,pre)
      await page.locator(large).tap()
      await expect(page.locator(large)).to_have_attribute('aria-pressed','true')
      enlarged=await measure(page,wrap,tile)
      assert enlarged['count']==count and enlarged['pixels']>=44 and enlarged['pixels']>=pre['pixels'],(mode,width,height,pre,enlarged)
      assert max(enlarged['scroll'][i]-enlarged['viewport'][i] for i in (0,1))>0,(mode,width,height,enlarged)
      # Both the board and the visible large-target mode are still accessible.
      await page.locator(wrap).evaluate("""el=>{el.scrollLeft=el.scrollWidth;el.scrollTop=el.scrollHeight}""")
      panned=await measure(page,wrap,tile)
      assert max(panned['scrollOrigin'])>0,(mode,width,height,panned)
      # Click a free tile through the real UI while magnified; no board state is
      # changed by selecting large tiles, and keyboard/pointer access remains.
      available=page.locator(f'{wrap} {".turtle-tile.is-free" if mode=="turtle" else ".mahjong-tile.mahjong-free"}').first
      await available.scroll_into_view_if_needed()
      await available.tap()
      selected=page.locator(f'{wrap} {".turtle-tile.is-selected" if mode=="turtle" else ".mahjong-tile.mahjong-selected"}')
      await expect(selected).to_have_count(1)
      (ROOT/'reports').mkdir(exist_ok=True)
      await page.screenshot(path=str(ROOT/'reports'/f'mahjong-large-{mode}-{width}x{height}.png'),animations='disabled')
      # Preference persists through reload and Fit all is a genuine escape hatch.
      await open_fixture(page,mode)
      await expect(page.locator(large)).to_have_attribute('aria-pressed','true')
      await expect(page.locator(f'{wrap} {tile}')).to_have_count(count)
      await page.locator(fit).tap()
      await expect(page.locator(fit)).to_have_attribute('aria-pressed','true')
      after=await measure(page,wrap,tile)
      assert after['outside']==0 and after['count']==count and after['scrollOrigin']==[0,0],(mode,width,height,after)
      await page.screenshot(path=str(ROOT/'reports'/f'mahjong-fit-{mode}-{width}x{height}.png'),animations='disabled')
      assert not errors,(mode,width,height,errors)
      print(f'PASS {mode} {width}x{height}: FIT {pre["pixels"]:.0f}px → Large {enlarged["pixels"]:.0f}px; pan and select, reload persistence, full fit restored')
    finally:await page.close()
async def main():
    async with async_playwright() as p:
      browser=await p.chromium.launch(headless=True)
      try:
        for mode in ('road','turtle'):
          for width,height in ((375,667),(390,844),(667,375),(844,390)):
            await run_case(browser,mode,width,height)
      finally:await browser.close()
if __name__=='__main__':asyncio.run(main())
