/* 18pace · one CTA listener for every page.
   Any element with data-cta reports cta_click, so we can tell which tool people actually use. */
document.addEventListener('click', function (e) {
  var el = e.target && e.target.closest ? e.target.closest('[data-cta]') : null;
  if (!el || typeof gtag !== 'function') return;
  gtag('event', 'cta_click', {
    cta_id: el.getAttribute('data-cta'),
    cta_page: location.pathname,
    link_url: el.getAttribute('href') || null
  });
});
