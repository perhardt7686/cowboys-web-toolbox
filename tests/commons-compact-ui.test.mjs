import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const file=path=>new URL('../'+path,import.meta.url);
const source=async path=>readFile(file(path),'utf8');
const [html,arcade,plates,mahjong,coco,forum,css,family]=await Promise.all([
 'docs/community.html','docs/commons-arcade-shell.mjs','docs/commons-plates.mjs',
 'docs/commons-mahjong.mjs','docs/community-coco.mjs',
 'docs/commons-board-compact.mjs','docs/commons-compact-ui.css',
 'docs/community-board-accessibility.mjs'].map(source)
);

test('All revised modules parse and are versioned for Safari',()=>{
 for(const path of ['docs/commons-arcade-shell.mjs','docs/commons-plates.mjs',
   'docs/commons-mahjong.mjs','docs/community-coco.mjs','docs/commons-board-compact.mjs',
   'docs/community-board-accessibility.mjs']){
  assert.doesNotThrow(()=>execFileSync(process.execPath,['--check',fileURLToPath(file(path))],{stdio:'pipe'}),'Syntax error in '+path);
 }
 for(const asset of ['commons-compact-ui.css?v=compact6','commons-board-compact.mjs?v=compact1',
  'commons-arcade-shell.mjs?v=arcade11-activity1','commons-plates.mjs?v=guess1',
  'commons-mahjong.mjs?v=keyboard1','community-coco.mjs?v=family3','community-board-accessibility.mjs?v=board-access5'])
  assert.ok(html.includes(asset),'Live page missing '+asset);
});

test('Coco portraits are removed but protected member avatars remain',()=>{
 assert.ok(!coco.includes('function castStrip('));
 assert.doesNotMatch(coco,/replaceAvatar/); // Saved profile avatars are authoritative.
 assert.match(coco,/pictures\.get\('van'\)/);
 assert.match(css,/#coco-cast-strip/);
 assert.match(css,/#arcade-drawing-entry/);
 assert.equal((arcade.match(/arcade-drawing-entry/g)||[]).length,0);
 assert.match(arcade,/drawing-studio-toggle/);
});

test('Mahjong fits both height and width, leaving accessible actions and optional tile pan',async()=>{
 const [geometry,largeCss]=await Promise.all(['docs/mahjong-tile-view.mjs','docs/mahjong-large-tiles.css'].map(source));
 assert.ok(mahjong.includes('wrap?.clientHeight'),'Board must fit available height');
 assert.ok(mahjong.includes('fittedTileWidth({width:available,height:availableHeight'),'Measured fit uses BOTH axes');
 assert.match(geometry,/Math\.min\(\(width-padX\)\/spanX,\(height-padY\)\/\(spanY\*ratio\)\)/);
 assert.match(mahjong,/displayedTileWidth\(fitted,boardZoomIndex\)/);
 assert.match(mahjong,/mahjong-large-button/);
 assert.match(css,/#mahjong-board-wrap/);
 assert.match(css,/grid-template-columns:repeat\(5,minmax\(0,1fr\)\)/);
 assert.match(largeCss,/mahjong-fit-view\{overflow:hidden!important/);
 assert.match(largeCss,/mahjong-large-view\{[\s\S]*?overflow:auto!important;touch-action:pan-x pan-y!important/);
 assert.match(html,/mahjong-large-tiles\.css\?v=large1/);
});

test('License photo history preserves authorizations and existing records',()=>{
 assert.match(plates,/renderGallery\(\)/);
 assert.match(plates,/plate-gallery-grid/);
 assert.match(plates,/plate-gallery-prev/);
 assert.match(plates,/arcade:plate-select/);
 assert.match(plates,/community_plate_browse/);
 assert.match(arcade,/\['history','PHOTOS'\]/);
 assert.match(css,/data-arcade-scene=history/);
 assert.ok(!plates.includes(".delete().eq("));
});

test('Feed uses a deliberate six-item load-more control and not infinite scrolling',()=>{
 assert.match(forum,/let shown=6/);
 assert.match(forum,/shown\+=6/);
 assert.match(forum,/more\.click\(\)/);
 assert.match(css,/#compact-feed-more/);
 assert.match(css,/\.thread-card\[hidden\]/);
 assert.match(arcade,/arcade-score-pills/);
 assert.doesNotMatch(arcade,/arcade-hud-footer/);
});

test('Retired Coco family corner is not loaded and is aggressively removed if cached',()=>{
 assert.doesNotMatch(html,/<script[^>]+src="community-family\.mjs/);
 assert.doesNotMatch(family,/family-room-grid|data-family-action|Question of the week|Vote on a family plan/);
 assert.match(family,/removeLegacyCorner/);
 assert.match(family,/MutationObserver/);
 assert.match(family,/family-reading-bar/);
 assert.match(family,/community-sort-label/);
 assert.match(html,/community-board-accessibility\.mjs\?v=board-access5/);
 assert.doesNotMatch(html,/retired-family-corner-guard/);
 assert.doesNotMatch(css,/#conversations \.family-room\{display:none!important\}/);
 assert.match(family,/removeLegacyCorner/);
});
