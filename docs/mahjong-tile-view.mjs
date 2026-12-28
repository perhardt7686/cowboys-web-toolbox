/* Pure display geometry only: tile identities, legal pairs and saves remain unchanged. */
export const LARGE_TILE_PIXELS=44;
export const TILE_ZOOMS=[1,1.3,1.6,1.9,2.3];
export function tileFootprint(tiles,offsetX,offsetY){
 if(!tiles.length)return {minX:0,minY:0,spanX:1,spanY:1};
 const xs=tiles.map(t=>t.x+(t.z||0)*offsetX),ys=tiles.map(t=>t.y+(t.z||0)*offsetY);
 const minX=Math.min(...xs),minY=Math.min(...ys);
 return {minX,minY,spanX:Math.max(...xs)+1-minX,spanY:Math.max(...ys)+1-minY};
}
export function fittedTileWidth({width,height=Infinity,spanX,spanY,ratio,padX,padY}){
 return Math.max(1,Math.floor(Math.min((width-padX)/spanX,(height-padY)/(spanY*ratio))));
}
export function normalizeZoom(value){
 return Number.isInteger(value)?Math.max(0,Math.min(TILE_ZOOMS.length-1,value)):0;
}
export function displayedTileWidth(fitted,zoom,cap=102){
 const index=normalizeZoom(zoom);
 if(index===0)return Math.min(cap,Math.max(1,fitted));
 // Every intentional zoom starts at a comfortably tappable 44 CSS pixels
 // on phones; extra steps increase both width and height, rather than distorting art.
 return Math.min(cap,Math.max(Math.round(fitted*TILE_ZOOMS[index]),
   Math.round(LARGE_TILE_PIXELS*TILE_ZOOMS[index]/TILE_ZOOMS[1])));
}


// Short landscape game scenes need a separate scrollable control rail rather
// than consuming the tile viewport with stacked buttons. Move existing nodes
// only, preserving their listeners, focus behavior and original portrait order.
const landscapeLayouts=new WeakMap();
export function layoutLandscapeControls(container,board,enabled,nestedBoard=null){
 if(!container||!board)return;
 const current=landscapeLayouts.get(container);
 if(enabled&&!current){
  const ordered=[...container.children].filter(c=>!c.classList.contains('mahjong-pair-celebration'));
  const rail=document.createElement('div');rail.className='mahjong-landscape-rail';
  rail.setAttribute('aria-label','Game controls');
  const nestedOrdered=nestedBoard?[...board.children]:[];
  for(const child of ordered)if(child!==board)rail.append(child);
  for(const child of nestedOrdered)if(child!==nestedBoard)rail.append(child);
  container.append(rail);landscapeLayouts.set(container,{ordered,nestedOrdered,rail,board});
 }else if(!enabled&&current){
  for(const node of current.nestedOrdered)current.board.append(node);
  for(const node of current.ordered)container.append(node);
  current.rail.remove();landscapeLayouts.delete(container);
 }
}
