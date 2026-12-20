# Máquina de café Necta Opera — plan de implementación

> Lo ejecuta Hefesto en esta misma ventana (modo nativo), tarea por tarea.

**Goal:** Agregar la Necta Opera al catálogo y un anuncio sorpresa de bienvenida que la presente.
**Architecture:** Sitio estático. Tarjeta escrita a mano en `index.html`; anuncio en archivos compartidos
`css/novedad.css` + `js/novedad.js` (el JS inyecta el HTML del anuncio, así un solo archivo sirve al inicio y a
los sectores). Los sectores los enlaza `_fuentes/generar.py` (`pagina()`), no `cabeza()` de las guías.
**Tech Stack:** HTML, CSS y JS sin librerías; pruebas con Chrome headless por CDP (Node), como `scratchpad/anim.mjs`.
**Spec:** `_fuentes/disenos/2026-12-20-cafe-opera.md`

## Global Constraints
- Todo en español. Sin cifras ni datos no confirmados (nada de vasos, precios, voltaje). No decir «nueva» del equipo.
- Foto oficial de Necta sin alterar la máquina (solo tamaño, formato y lienzo).
- WhatsApp `https://wa.me/525580387757` con mensaje escrito; nada de `tel:`.
- Clave de almacenamiento `vs-novedad-cafe` = marca de tiempo; no vuelve a salir en 30 días.
- Evento GA `novedad_cafe` con `accion` ∈ {ver, whatsapp, ver_maquina, cerrar}; solo si existe `gtag`.
- `prefers-reduced-motion: reduce` → sin animaciones. Sin JS → no hay anuncio y nada se rompe.

## Review Focus
- Visitante que vuelve en menos de 30 días: no debe ver el anuncio otra vez (recargar la página).
- `localStorage` bloqueado (modo privado estricto): el anuncio sale y se cierra sin errores.
- Teclado: Tab no se escapa del anuncio abierto; Esc lo cierra y el foco regresa.
- Celular 390 px: la hoja cabe sin scroll horizontal y el botón de cerrar se alcanza.
- «Ver la máquina» desde una página de sector debe llevar a `/#cafe` en el inicio.

---

### Task 1: Foto oficial
- Extraer de la ficha OPERA UK L410U2 la imagen del frente (568×1556, CMYK) → sRGB con `sips` →
  `img/necta-opera.webp` (alto ~900 px) con `cwebp`. Verificar a ojo que se ve la máquina completa.

### Task 2: Tarjeta destacada en el catálogo
- `index.html`: primera tarjeta `<div class="catalog-card catalog-feature" id="cafe">` con cinta «NUEVA», marca NECTA,
  tipo CAFÉ, h3 «Opera — máquina de café», texto con bebidas, specs (20 selecciones directas, café de grano molido al
  momento, comodato/renta/venta, instalación en 48 h), etiquetas de bebidas y los dos botones.
- CSS: `.catalog-feature { grid-column: 1 / -1 }` con foto a la izquierda en ≥ 901 px; tarjeta normal abajo.
- Cambiar `section-desc` del catálogo, `meta description` y la descripción de los datos estructurados para mencionar café.
- Prueba: la tarjeta ocupa el ancho de la cuadrícula a 1440 px, no hay scroll horizontal a 390 px.

### Task 3: Anuncio sorpresa
- `js/novedad.js`: si la página no es inicio ni sector, o la clave tiene < 30 días, no hace nada. Si no, a los 1.5 s
  inyecta el diálogo (`role="dialog"`, `aria-modal="true"`, `aria-labelledby`), atrapa el foco, cierra con X,
  «Ahora no», Esc y clic fuera; guarda la clave al abrirse; manda los eventos GA.
- `css/novedad.css`: ventana centrada (hoja desde abajo ≤ 600 px), destellos, «¡NUEVO!» que late, vapor.
- Enlazar en `index.html` y en `pagina()` de `_fuentes/generar.py`; regenerar.
- Pruebas CDP: aparece en `/` y en `/sectores/fabricas/`, no en `/guias/`; tras cerrar y recargar no aparece;
  Esc cierra y el foco vuelve; Tab se queda dentro; «Ver la máquina» lleva a `#cafe`; sin errores JS;
  con «reducir movimiento» no hay animaciones; sin scroll horizontal a 390/1024/1440.

### Task 4: Presentación PDF
- `_fuentes/presentacion.html`: Opera en el catálogo y Necta en las marcas; regenerar el PDF con Chrome headless.

### Task 5: Muestras, publicar y cerebro
- Capturas y video corto para Álvaro; con su sí, commit y `git push`; comprobar en línea; ficha y bitácora.
