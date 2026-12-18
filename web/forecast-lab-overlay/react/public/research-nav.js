/* Add a link to the existing navigation without replacing the deployed React bundle. */
(function () {
  const href = '/research-forecasts.html';
  function add() {
    if (document.querySelector('[data-research-forecast-link]')) return;
    const candidates = [...document.querySelectorAll('nav a,nav button,header a,header button,[role=navigation] a,[role=navigation] button')];
    const research = candidates.find(x => x.textContent.trim().toLowerCase() === 'research');
    if (!research) return;
    const link = document.createElement('a');
    link.href = href;
    link.textContent = 'Forecast Lab';
    link.setAttribute('data-research-forecast-link','');
    link.setAttribute('aria-label','Research forecasts');
    link.className = research.className;
    link.classList.remove('active','selected');
    link.style.cssText = 'color:#cdb47b;text-decoration:none;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;font:inherit;font-weight:600;padding:inherit;';
    research.insertAdjacentElement('afterend',link);
  }
  const run = () => { add(); new MutationObserver(add).observe(document.getElementById('root') || document.body,{childList:true,subtree:true}); };
  if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',run,{once:true}); else run();
})();
