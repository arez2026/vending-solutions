/* Animaciones al hacer scroll — Vending Solutions México
   Lo que todavía no se ve aparece suave al llegar a él, en cascada, y la línea
   de los 4 pasos se va llenando. Estilos en /css/animaciones.css.
   Si el sistema pide «reducir movimiento» o el navegador es muy viejo, no hace
   nada y todo queda visible como siempre. */
(function () {
  'use strict';
  if (!('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  // Contenedores cuyos hijos aparecen uno tras otro
  var GRUPOS = [
    '.section-head', '.stats-grid', '.trust-inner', '.catalog-grid', '.plans-grid',
    '.benefits-grid', '.process-wrap', '.clients-grid', '.sectors-grid',
    '.testimonials-grid', '.faq-list', '.guides-grid', '.cta-section .container',
    '.contact-grid', '.reasons', '.machines', '.modes', '.steps', '.faq', '.others',
    '.guides', '.cta'
  ].join(',');
  // Piezas que aparecen solas
  var SUELTOS = [
    '.plans-note', '.plans-download', '.proveedor-banner', '.compare-scroll',
    '.more-link', '.modes-note', '.clients-line', '.s-note', '.g-cta-box'
  ].join(',');
  // Pasos con línea que se llena
  var LINEAS = '.process-wrap, .steps';
  // La portada tiene su propia entrada (solo con estilos)
  var PORTADA = '.hero, .s-hero, .g-hero';

  var alto = window.innerHeight;
  function yaSeVe(el) { return el.getBoundingClientRect().top < alto * 0.92; }

  var aparecer = new IntersectionObserver(function (entradas) {
    var nuevos = [];
    entradas.forEach(function (e) { if (e.isIntersecting) nuevos.push(e.target); });
    // De arriba abajo y de izquierda a derecha, para que la cascada siga el orden de lectura
    nuevos.sort(function (a, b) {
      var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      return (Math.round(ra.top / 12) - Math.round(rb.top / 12)) || (ra.left - rb.left);
    });
    nuevos.forEach(function (el, i) {
      aparecer.unobserve(el);
      var espera = Math.min(i, 6) * 90;
      el.style.transitionDelay = espera + 'ms';
      el.classList.add('vs-visto');
      // Al terminar se quitan las clases, para que el efecto del mouse vuelva a ser el normal
      setTimeout(function () {
        el.classList.remove('vs-rv', 'vs-visto');
        el.style.transitionDelay = '';
      }, espera + 900);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0 });

  function preparar(el) {
    if (el.classList.contains('vs-rv') || el.closest(PORTADA) || yaSeVe(el)) return;
    el.classList.add('vs-rv');
    aparecer.observe(el);
  }

  document.querySelectorAll(GRUPOS).forEach(function (g) {
    Array.prototype.forEach.call(g.children, preparar);
  });
  document.querySelectorAll(SUELTOS).forEach(preparar);

  var llenar = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) return;
      llenar.unobserve(e.target);
      e.target.classList.add('vs-llena');
    });
  }, { rootMargin: '0px 0px -15% 0px', threshold: 0 });

  document.querySelectorAll(LINEAS).forEach(function (el) {
    if (el.closest(PORTADA)) return;
    el.classList.add('vs-linea');
    llenar.observe(el);
  });
})();
