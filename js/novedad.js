/*
 * Anuncio sorpresa: la máquina de café Necta Opera.
 * Sale 1.5 s después de entrar al inicio o a una página de sector, una sola vez por visitante:
 * al aparecer guarda la fecha y no vuelve a salir en 30 días.
 * No sale si la dirección ya trae una sección (/#maquinas, /#contacto…): quien abre un enlace directo
 * ve esa sección sin que el anuncio la tape. Tampoco cuenta como visto: le puede salir en otra visita.
 * Para verlo otra vez (pruebas o para enseñarlo): agrega ?novedad a la dirección.
 * Sus estilos (css/novedad.css) se cargan solo cuando el anuncio va a salir.
 */
(function () {
  'use strict';

  var CLAVE = 'vs-novedad-cafe';
  var DIAS = 30;
  var ESPERA = 1500;
  var WA = 'https://wa.me/525580387757?text=' + encodeURIComponent('Hola, me interesa la máquina de café Necta Opera');

  var ruta = location.pathname;
  var esInicio = ruta === '/' || ruta === '/index.html';
  var esSector = /^\/sectores\/[^/]+\/?(index\.html)?$/.test(ruta);
  var forzar = /[?&]novedad\b/.test(location.search);
  if (!forzar && !esInicio && !esSector) return;
  if (!forzar && location.hash.length > 1) return;

  function leer() { try { return Number(localStorage.getItem(CLAVE)) || 0; } catch (e) { return 0; } }
  function guardar() { try { localStorage.setItem(CLAVE, String(Date.now())); } catch (e) { /* sin almacenamiento: no pasa nada */ } }
  if (!forzar && Date.now() - leer() < DIAS * 864e5) return;

  function medir(accion) {
    if (typeof window.gtag === 'function') window.gtag('event', 'novedad_cafe', { accion: accion, pagina: ruta });
  }

  var ICONO_WA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M3 21l1.65 -3.8a9 9 0 1 1 3.4 2.9l-5.05 .9"/><path d="M9 10a.5 .5 0 0 0 1 0v-1a.5 .5 0 0 0 -1 0v1a5 5 0 0 0 5 5h1a.5 .5 0 0 0 0 -1h-1a.5 .5 0 0 0 0 1"/></svg>';
  var TAZA = '<svg class="vsn-taza" viewBox="0 0 120 120" aria-hidden="true" focusable="false">' +
    '<path class="vsn-vapor v1" d="M44 46c-6-8 6-12 0-20s6-12 0-20"/>' +
    '<path class="vsn-vapor v2" d="M60 46c-6-8 6-12 0-20s6-12 0-20"/>' +
    '<path class="vsn-vapor v3" d="M76 46c-6-8 6-12 0-20s6-12 0-20"/>' +
    '<path class="vsn-taza-cuerpo" d="M26 56h66v20a26 26 0 0 1-26 26H52a26 26 0 0 1-26-26z"/>' +
    '<path class="vsn-taza-asa" d="M92 62h4a10 10 0 0 1 0 20h-6"/>' +
    '<path class="vsn-taza-plato" d="M18 108h84"/></svg>';

  function destellos() {
    var html = '';
    for (var i = 0; i < 18; i++) html += '<span style="--i:' + i + '"></span>';
    return '<div class="vsn-destellos" aria-hidden="true">' + html + '</div>';
  }

  function armar() {
    var bebidas = ['Espresso', 'Americano', 'Capuchino', 'Latte', 'Chocolate', 'Té'];
    var ver = esInicio ? '#cafe' : '/#cafe';
    var raiz = document.createElement('div');
    raiz.className = 'vsn';
    raiz.id = 'novedad-cafe';
    raiz.innerHTML =
      '<div class="vsn-fondo" data-cerrar></div>' +
      '<div class="vsn-caja" role="dialog" aria-modal="true" aria-labelledby="vsn-titulo" aria-describedby="vsn-texto" tabindex="-1">' +
        destellos() +
        '<button class="vsn-x" type="button" aria-label="Cerrar el anuncio" data-cerrar>&times;</button>' +
        '<div class="vsn-foto">' +
          '<div class="vsn-halo" aria-hidden="true"></div>' +
          '<img src="/img/necta-opera.webp" alt="Máquina de café Necta Opera" width="358" height="1032" />' +
          TAZA +
        '</div>' +
        '<div class="vsn-info">' +
          '<span class="vsn-nuevo">¡NUEVO!</span>' +
          '<p class="vsn-eyebrow">Novedad · Máquinas de café</p>' +
          '<h2 id="vsn-titulo">Ahora también te llevamos <span>el café</span></h2>' +
          '<p id="vsn-texto">Presentamos la <strong>Necta Opera</strong>: café de grano molido al momento y otras bebidas calientes en una sola máquina, de la marca italiana Necta.</p>' +
          '<ul class="vsn-bebidas" aria-label="Bebidas que prepara">' +
            bebidas.map(function (b) { return '<li>' + b + '</li>'; }).join('') +
          '</ul>' +
          '<p class="vsn-modos">En comodato te la instalamos sin costo. También en renta o venta.</p>' +
          '<div class="vsn-botones">' +
            '<a class="vsn-wa" href="' + WA + '" target="_blank" rel="noopener" data-accion="whatsapp">' + ICONO_WA + '<span>Quiero una en mi empresa</span></a>' +
            '<a class="vsn-ver" href="' + ver + '" data-accion="ver_maquina">Ver la máquina</a>' +
          '</div>' +
          '<button class="vsn-ahora" type="button" data-cerrar>Ahora no</button>' +
        '</div>' +
      '</div>';
    return raiz;
  }

  var raiz, caja, antes, abierto = false, overflowPrevio = '';

  function enfocables() {
    return Array.prototype.filter.call(
      caja.querySelectorAll('a[href], button:not([disabled])'),
      function (el) { return el.offsetParent !== null; }
    );
  }

  function alTeclear(e) {
    if (!abierto) return;
    if (e.key === 'Escape' || e.key === 'Esc') { e.preventDefault(); cerrar('cerrar'); return; }
    if (e.key !== 'Tab') return;
    var lista = enfocables();
    if (!lista.length) return;
    var primero = lista[0], ultimo = lista[lista.length - 1];
    var actual = document.activeElement;
    if (e.shiftKey && (actual === primero || actual === caja)) { e.preventDefault(); ultimo.focus(); }
    else if (!e.shiftKey && (actual === ultimo || !caja.contains(actual))) { e.preventDefault(); primero.focus(); }
  }

  function cerrar(accion) {
    if (!abierto) return;
    abierto = false;
    if (accion) medir(accion);
    document.removeEventListener('keydown', alTeclear, true);
    document.documentElement.style.overflow = overflowPrevio;
    raiz.classList.remove('vsn-abierto');
    raiz.classList.add('vsn-saliendo');
    setTimeout(function () { if (raiz && raiz.parentNode) raiz.parentNode.removeChild(raiz); }, 320);
    if (antes && typeof antes.focus === 'function' && accion !== 'ver_maquina') {
      try { antes.focus({ preventScroll: true }); } catch (e) { antes.focus(); }
    }
  }

  function abrir() {
    raiz = armar();
    caja = raiz.querySelector('.vsn-caja');
    antes = document.activeElement;
    raiz.addEventListener('click', function (e) {
      var el = e.target.closest('[data-cerrar], [data-accion]');
      if (!el) return;
      if (el.hasAttribute('data-cerrar')) { cerrar('cerrar'); return; }
      var accion = el.getAttribute('data-accion');
      if (accion === 'ver_maquina') cerrar('ver_maquina');
      else { medir(accion); cerrar(null); }
    });
    document.body.appendChild(raiz);
    overflowPrevio = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    document.addEventListener('keydown', alTeclear, true);
    abierto = true;
    guardar();
    medir('ver');
    // Doble cuadro para que la animación de entrada arranque desde el estado inicial
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        raiz.classList.add('vsn-abierto');
        try { caja.focus({ preventScroll: true }); } catch (e) { caja.focus(); }
      });
    });
  }

  function escribiendo() {
    var a = document.activeElement;
    return a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName);
  }

  function cuandoToque() {
    if (escribiendo()) { setTimeout(cuandoToque, 4000); return; }
    var estilos = document.createElement('link');
    estilos.rel = 'stylesheet';
    estilos.href = '/css/novedad.css';
    estilos.onload = abrir;
    document.head.appendChild(estilos);
  }

  function iniciar() { setTimeout(cuandoToque, ESPERA); }
  if (document.readyState === 'complete') iniciar();
  else window.addEventListener('load', iniciar);
})();
