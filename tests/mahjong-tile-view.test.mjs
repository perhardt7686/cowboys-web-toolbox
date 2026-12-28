import test from 'node:test';
import assert from 'node:assert/strict';
import {LARGE_TILE_PIXELS,tileFootprint,fittedTileWidth,displayedTileWidth,normalizeZoom} from '../docs/mahjong-tile-view.mjs';
import {buildTurtleDeal} from '../docs/mahjong-turtle-engine.mjs';
test('actual 144-tile stacked footprint fits both dimensions, with 44px opt-in tap target',()=>{
 for(const layout of ['turtle','temple','garden']){
  const f=tileFootprint(buildTurtleDeal(layout,42).tiles,.07,-.12);
  for(const [width,height] of [[325,230],[350,395],[600,120],[690,480]]){
   const fit=fittedTileWidth({width,height,...f,ratio:1.16,padX:20,padY:32});
   assert.ok(f.spanX*fit+20<=width+1);assert.ok(f.spanY*fit*1.16+32<=height+1);
   assert.equal(displayedTileWidth(fit,0),fit);
   assert.ok(displayedTileWidth(fit,1)>=LARGE_TILE_PIXELS);
   assert.ok(displayedTileWidth(fit,2)>=displayedTileWidth(fit,1));
  }
 }
});
test('72-tile road geometry preserves unset fit preference and clamps invalid zoom settings',()=>{
 const points=[{x:0,y:0,z:0},{x:7,y:5,z:0},{x:4,y:3,z:2}];
 const f=tileFootprint(points,.12,-.12);
 const fit=fittedTileWidth({width:300,height:190,...f,ratio:1.14,padX:20,padY:35});
 assert.ok(fit>0&&fit*f.spanX+20<=300&&fit*f.spanY*1.14+35<=190);
 assert.equal(normalizeZoom(undefined),0);assert.equal(normalizeZoom(-8),0);assert.equal(normalizeZoom(12),4);
 assert.equal(normalizeZoom('2'),0);assert.ok(displayedTileWidth(fit,1)>=44);
});
