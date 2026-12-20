# Diseño: máquina de café Necta Opera y anuncio sorpresa (2026-12-20)

Aprobado por Álvaro el 2026-12-20 («Sí, ármalo así»).

## Intención
Vending Solutions empieza a manejar máquinas de café. Álvaro quiere que la Necta Opera aparezca en el catálogo
y que al entrar al sitio salga un anuncio llamativo que la presente como la gran novedad.

## Datos confirmados
- Modelo: **Opera clásica de botones** (Necta, grupo Evoca, Italia). Necta hoy la vende como **Barista 600**
  (su página `/products/coffee-vending-machines/opera` lleva a Barista 600).
- Ficha oficial (OPERA UK L410U2 y OPERA FRA L410F5): teclado capacitivo con 20 selecciones directas
  iluminadas, pantalla gráfica 128×64, área de entrega iluminada, sensor de vaso; versiones espresso,
  doble espresso o instantánea con grupo de café Z4000 patentado (caldera de 500 cc); molino con cuchillas
  autoajustables opcional; mezcladores Necta para solubles; contenedores de 2.5, 4.5 y 6 L; hasta tres
  sistemas de pago a la vez (Executive y MDB); estadísticas EVA DTS. 1830 × 600 × 740 mm.
- Bebidas (Álvaro): café de grano (espresso, americano), capuchino y latte, chocolate, té u otros sabores.
- Modalidades (Álvaro): comodato, renta y venta.
- Foto: la oficial de Necta, sin alterarla (Necta permite usarla para promover la venta).

## Lo que se construye
1. **Tarjeta destacada en el catálogo** (`index.html`, `#maquinas`): primera, de ancho completo, con cinta
   «NUEVA», foto, bebidas, 20 selecciones directas, café de grano, «Comodato, renta o venta», instalación en
   48 h, botones de cotización y WhatsApp con mensaje escrito. En celular, tarjeta normal.
2. **Anuncio sorpresa** (archivos compartidos `css/novedad.css` y `js/novedad.js`):
   - Sale 1.5 s después de entrar, en el inicio y en las 8 páginas de sector; no en guías, aviso ni 404.
   - Una vez por visitante: al cerrarlo no vuelve a salir en 30 días (`localStorage`).
   - Ventana centrada con fondo oscurecido; en celular sube desde abajo.
   - Destellos al abrir, etiqueta «¡NUEVO!» que late, vapor animado; azul marino de la marca con toques caramelo.
   - Botones: «Quiero una en mi empresa» (WhatsApp) y «Ver la máquina» (lleva a la tarjeta). Se cierra con la X,
     «Ahora no», Esc o tocando fuera. Accesible: `role="dialog"`, foco dentro, devuelve el foco al cerrar.
   - Respeta «reducir movimiento». Sin JavaScript no aparece y nada se rompe.
   - Analytics: evento `novedad_cafe` con `accion` (ver, whatsapp, ver_maquina, cerrar).
3. **Presentación PDF**: la Opera en el catálogo y Necta entre las marcas.
4. **Texto para Google**: la descripción del inicio y los datos estructurados mencionan café.

## No se hace
- No se cambian las máquinas recomendadas en las páginas de sector (posible después).
- No se publican precios, voltajes ni capacidades no confirmadas (vasos, etc.).

## Enfoques considerados
- **Ventana emergente centrada / hoja desde abajo en celular (elegido):** es lo que pidió Álvaro, con impacto visual.
- Barra o aviso en una esquina: menos molesto pero no se siente como «noticia sorpresa».
- Pantalla completa de entrada: demasiado intrusiva y Google la castiga en celular.
