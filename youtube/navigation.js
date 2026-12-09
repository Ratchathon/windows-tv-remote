(() => {
  if (location.origin !== "https://www.youtube.com" || window.top !== window) return;
  const style = document.createElement("style");
  style.textContent = "[data-ryu-focus]{outline:5px solid white!important;outline-offset:3px!important;box-shadow:0 0 0 9px #263a50!important;border-radius:10px}";
  function installStyle(){document.head.append(style)}
  if (document.head) installStyle(); else document.addEventListener("DOMContentLoaded",installStyle,{once:true});
  let current;
  const cards = 'ytd-rich-item-renderer, ytd-video-renderer, ytd-grid-video-renderer, yt-lockup-view-model, ytd-compact-video-renderer';
  const reset = () => {current?.removeAttribute('data-ryu-focus'); current = null};
  document.addEventListener('yt-navigate-start', reset);
  document.addEventListener('pointerdown', reset);
  document.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || document.fullscreenElement ||
        e.target.closest('input,textarea,[contenteditable=true],[role=dialog],[role=menu]') ||
        location.pathname === '/watch' || location.pathname.startsWith('/shorts/')) return;
    const dirs = {ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowDown:[0,1],ArrowUp:[0,-1]};
    if (e.key === 'Enter' && current?.isConnected) {
      e.preventDefault(); e.stopImmediatePropagation(); current.click(); return;
    }
    if (!dirs[e.key]) return;
    const seen = new Set();
    const links = [...document.querySelectorAll(cards)].map(card =>
      card.querySelector('a[href^="/watch?"],a[href^="/shorts/"]')).filter(a => {
      if (!a || !a.getClientRects().length || seen.has(a)) return false;
      seen.add(a); return true;
    });
    if (!links.length) return;
    let next;
    if (!links.includes(current)) {
      next = links.find(a => {const r=a.getBoundingClientRect(); return r.bottom>70 && r.top<innerHeight}) || links[0];
    } else {
      const [dx,dy]=dirs[e.key], origin=current.getBoundingClientRect();
      let best=Infinity;
      for (const link of links) {
        const r=link.getBoundingClientRect();
        const x=r.left+r.width/2-origin.left-origin.width/2, y=r.top+r.height/2-origin.top-origin.height/2;
        const along=x*dx+y*dy, cross=Math.abs(x*dy-y*dx);
        if (along<12 || cross>along || (dx && cross>origin.height*.6)) continue;
        const score=along+cross*4;
        if (score<best) {best=score; next=link}
      }
    }
    e.preventDefault(); e.stopImmediatePropagation();
    if (next) {reset(); current=next; current.dataset.ryuFocus=''; current.focus({preventScroll:true}); current.scrollIntoView({block:'nearest',inline:'nearest'})}
  },true);
})();
