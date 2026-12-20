#!/usr/bin/env python3
"""Genera las páginas por sector y las guías de vendingsolutions.mx.

Uso (desde la raíz del repo):
  python3 _fuentes/generar.py          páginas, estilos y mapa del sitio
  python3 _fuentes/generar.py --og     además, las imágenes para compartir (necesita Google Chrome)

Escribe:
  - css/sectores.css               estilos compartidos de sectores y guías
  - sectores/<slug>/index.html     una página por sector con publicar=True
  - guias/index.html               la lista de guías
  - guias/<slug>/index.html        una página por guía; el texto vive en _fuentes/guias/<slug>.html
  - sitemap.xml                    el mapa del sitio para Google
  - img/og/<slug>.jpg              (con --og) la imagen de vista previa de cada página

Los íconos se copian de index.html para que siempre sean los mismos.
Las animaciones (css/animaciones.css y js/animaciones.js) se escriben a mano
y las comparten el inicio, los sectores y las guías; aquí solo se enlazan.
El anuncio sorpresa de la máquina de café (js/novedad.js, que carga css/novedad.css) también
se escribe a mano y solo se enlaza en las páginas de sector (no en las guías).
Reglas de contenido: no inventar cifras, clientes ni testimonios; gratis,
surtido y mantenimiento incluidos solo en comodato.
"""
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FUENTES = Path(__file__).resolve().parent
SITIO = "https://vendingsolutions.mx"
TEL = "+52 55 8038 7757"
WA = "https://wa.me/525580387757?text="
FORM = "https://formspree.io/f/xzdlpnrn"
GA = "G-RN2C4YP87Q"   # Google Analytics 4, propiedad vendingsolutions.mx
GA_HEAD = """  <!-- Google Analytics -->
  <script async src="https://www.googletagmanager.com/gtag/js?id=""" + GA + """"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', '""" + GA + """');
  </script>
"""


def wa(msg: str) -> str:
    return WA + msg.replace(" ", "%20")


def e(t: str) -> str:
    return html.escape(t, quote=True)


# ---------------------------------------------------------------- máquinas
# Textos tomados del catálogo de index.html
MAQUINAS = {
    "hibou52": ("hibou-52-mixta.webp", "Hibou 52 Mixta", "HIBOU", "BOTANA MIXTA",
                "Máquina mixta para snacks con 52 posiciones. Ideal para oficinas y corporativos de cualquier tamaño."),
    "hiboupro": ("hibou-pro-refrigerada.webp", "Hibou Pro + Touch 22\" Refrigerada", "HIBOU", "REFRIGERADA",
                 "Máquina refrigerada con pantalla táctil de 22\". Bebidas frías, lácteos y alimentos frescos."),
    "amscombo": ("ams-combo-39.webp", "AMS Combo 39\"", "AMS", "COMBO",
                 "Máquina combinada que integra snacks y bebidas en un solo equipo. Pantalla de 39\" para mayor impacto visual."),
    "jofemar": ("jofemar-vision-plus.webp", "Jofemar Vision Plus Refrigerada", "JOFEMAR", "PREMIUM",
                "Máquina refrigerada de alta gama para alimentos frescos, ensaladas y bebidas. La opción premium para corporativos."),
    "coollocker": ("cool-locker.webp", "Cool Locker Vending 20 Celdas", "IMP", "LOCKER",
                   "Sistema de casilleros refrigerados con 20 celdas. Perfecto para hospitales, gimnasios y hoteles."),
    "vendo821": ("vendo-821-refresh.webp", "Vendo 821 Refresh", "VENDO", "BEBIDAS",
                 "Máquina especializada en bebidas frías en lata y botella. Robusta y de gran capacidad para áreas de alto tráfico."),
}

PAGO = ("ti-credit-card", "Tarjeta y efectivo",
        "Las máquinas aceptan efectivo y tarjeta de crédito o débito, para que nadie tenga que traer cambio.")

# ---------------------------------------------------------------- sectores
SECTORES = [
    dict(
        slug="corporativos", nombre="Corporativos y oficinas", icono="ti-building-skyscraper",
        foto="corporativos.jpg", publicar=True,
        title="Máquinas vending para oficinas y corporativos en CDMX",
        h1="Máquinas vending para oficinas y corporativos",
        desc="Máquinas vending de snacks y bebidas para oficinas y corporativos en CDMX y Estado de México. En comodato sin inversión, con surtido y mantenimiento incluidos; también renta y venta.",
        intro="Tu equipo compra snacks, bebidas frías o alimentos frescos sin salir del edificio. En comodato instalamos la máquina sin costo y nos encargamos del surtido y el mantenimiento; tu empresa solo aporta el espacio.",
        razones=[
            ("ti-clock-24", "Sin salir de la oficina", "Una opción a la mano entre juntas, a cualquier hora, sin bajar a la calle ni perder tiempo en traslados."),
            ("ti-gift", "Sin costo en comodato", "La máquina no le cuesta nada a tu empresa: la instalamos, la surtimos y le damos mantenimiento."),
            ("ti-adjustments", "Surtido a la medida", "Ajustamos los productos a lo que más le gusta a tu equipo, desde botanas hasta opciones frescas en máquinas refrigeradas."),
            PAGO,
        ],
        maquinas=["hibou52", "jofemar", "hiboupro"],
        cafe="Café recién molido para tu equipo sin salir de la oficina: espresso, americano, capuchino, latte, chocolate y té.",
        msg="Hola, me interesa una máquina vending para mi oficina",
    ),
    dict(
        slug="fabricas", nombre="Fábricas y plantas", icono="ti-building-factory-2",
        foto="fabricas.jpg", publicar=True,
        title="Máquinas vending para fábricas y plantas industriales",
        h1="Máquinas vending para fábricas y plantas industriales",
        desc="Máquinas vending para fábricas, plantas y naves industriales en CDMX y Estado de México. Servicio las 24 horas para todos los turnos. Comodato sin inversión, renta o venta.",
        intro="En una planta con varios turnos, el comedor o la tienda no siempre están abiertos. Una máquina vending da servicio las 24 horas, cerca del área de trabajo, para que tu personal compre bebidas y botanas en sus descansos.",
        razones=[
            ("ti-clock-24", "Para todos los turnos", "La máquina vende de día, de noche y en fin de semana, sin que nadie tenga que atenderla."),
            ("ti-droplet", "Bebidas frías a la mano", "Agua y bebidas frías cerca de las áreas de trabajo, para que tu personal se hidrate en sus descansos."),
            ("ti-refresh", "Surtido constante en comodato", "En comodato reabastecemos periódicamente y damos el mantenimiento, sin costo para tu empresa."),
            PAGO,
        ],
        maquinas=["vendo821", "amscombo", "hibou52"],
        cafe="Café caliente para cada turno, cerca del área de trabajo: espresso, americano, capuchino, latte, chocolate y té.",
        msg="Hola, me interesa una máquina vending para una planta o fábrica",
    ),
    dict(
        slug="escuelas", nombre="Escuelas y universidades", icono="ti-school",
        foto="escuelas.jpg", publicar=True,
        title="Máquinas vending para escuelas y universidades",
        h1="Máquinas vending para escuelas y universidades",
        desc="Máquinas vending para escuelas y universidades en CDMX y Estado de México, con surtido permitido por los lineamientos de alimentación escolar: agua y productos sin sellos de advertencia.",
        intro="Alumnos, maestros y personal pasan muchas horas en el plantel. Una máquina vending les ofrece agua y productos permitidos durante toda la jornada. En escuelas solo surtimos productos sin sellos de advertencia, como piden los lineamientos vigentes.",
        razones=[
            ("ti-shield-check", "Surtido permitido", "En escuelas solo surtimos productos sin sellos ni leyendas de advertencia, porque los lineamientos prohíben venderlos dentro de los planteles, también en máquinas."),
            ("ti-droplet", "Agua a la mano", "Agua simple disponible durante toda la jornada, para alumnos, maestros y personal."),
            ("ti-adjustments", "Productos definidos contigo", "Armamos contigo la lista de productos de tu plantel, dentro de lo que permiten los lineamientos."),
            PAGO,
        ],
        nota=('Desde el 29 de marzo de 2025 rigen los lineamientos de la SEP y la Secretaría de Salud para la venta de alimentos y bebidas en las escuelas del Sistema Educativo Nacional, públicas y particulares. '
              'Puedes consultarlos en el <a href="https://dof.gob.mx/nota_detalle.php?codigo=5740005&amp;fecha=30/09/2024" target="_blank" rel="noopener">Diario Oficial de la Federación del 30 de septiembre de 2024</a>. '
              '<a href="/guias/vending-en-escuelas/">Lee nuestra guía sobre qué se puede vender en escuelas</a>.'),
        maquinas=["hiboupro", "coollocker", "hibou52"],
        msg="Hola, me interesa una máquina vending para una escuela",
    ),
    dict(
        slug="clinicas-y-hospitales", nombre="Clínicas y hospitales", icono="ti-heart-rate-monitor",
        foto="clinicas.jpg", publicar=True,
        title="Máquinas vending para hospitales y clínicas",
        h1="Máquinas vending para hospitales y clínicas",
        desc="Máquinas vending para hospitales, clínicas y salas de espera en CDMX y Estado de México. Bebidas, snacks y alimentos frescos a cualquier hora. Comodato, renta o venta.",
        intro="Pacientes, familiares y personal de guardia necesitan dónde comprar algo a cualquier hora. Con una máquina vending en salas de espera o áreas de descanso tienen bebidas, snacks y alimentos frescos disponibles de día y de noche.",
        razones=[
            ("ti-clock-24", "Abierta en las guardias", "Servicio las 24 horas para el personal de turnos nocturnos y de fin de semana, y para las familias que esperan."),
            ("ti-salad", "Opciones frescas", "Máquinas refrigeradas y casilleros Cool Locker para bebidas frías, lácteos y alimentos frescos."),
            ("ti-adjustments", "Surtido a la medida", "Elegimos contigo los productos que se venden, de acuerdo con lo que tu institución quiere ofrecer."),
            PAGO,
        ],
        maquinas=["coollocker", "hiboupro", "hibou52"],
        cafe="Café y bebidas calientes a cualquier hora para el personal y para quienes esperan: espresso, americano, capuchino, latte, chocolate y té.",
        msg="Hola, me interesa una máquina vending para una clínica u hospital",
    ),
    dict(
        slug="gimnasios", nombre="Gimnasios", icono="ti-barbell",
        foto="gimnasios.jpg", publicar=True,
        title="Máquinas vending para gimnasios y centros deportivos",
        h1="Máquinas vending para gimnasios y centros deportivos",
        desc="Máquinas vending para gimnasios y centros deportivos en CDMX y Estado de México: agua, bebidas frías y snacks antes y después de entrenar. Comodato, renta o venta.",
        intro="Tus socios llegan con sed y salen con hambre. Una máquina vending les ofrece agua, bebidas frías y snacks justo donde los necesitan, durante todo el horario del gimnasio, sin que tu recepción tenga que vender.",
        razones=[
            ("ti-droplet", "Hidratación a la mano", "Agua y bebidas frías siempre disponibles cerca de la zona de entrenamiento."),
            ("ti-salad", "Opciones frescas", "Con el Cool Locker o una máquina refrigerada puedes ofrecer yogurts, bebidas y alimentos frescos."),
            ("ti-tools", "Sin operación en comodato", "En comodato nosotros surtimos y damos mantenimiento; tu personal se dedica a atender a tus socios."),
            PAGO,
        ],
        maquinas=["coollocker", "vendo821", "hiboupro"],
        msg="Hola, me interesa una máquina vending para mi gimnasio",
    ),
    dict(
        slug="hoteles", nombre="Hoteles", icono="ti-building",
        foto="hoteles.jpg", publicar=True,
        title="Máquinas vending para hoteles",
        h1="Máquinas vending para hoteles",
        desc="Máquinas vending para hoteles en CDMX y Estado de México: bebidas, snacks y alimentos frescos para tus huéspedes las 24 horas. Comodato, renta o venta, con factura.",
        intro="Tus huéspedes buscan algo de comer o de beber a cualquier hora, incluso cuando el restaurante ya cerró. Una máquina vending en el lobby o en los pasillos les resuelve al momento, sin cargar trabajo a tu personal.",
        razones=[
            ("ti-clock-24", "Servicio las 24 horas", "Bebidas y snacks disponibles de día y de noche, sin depender del horario del restaurante."),
            ("ti-device-desktop", "Buena presentación", "Equipos nuevos con pantalla de 22 o de 39 pulgadas, que lucen bien en el lobby."),
            ("ti-tools", "Mantenimiento en comodato", "En comodato la limpieza, las reparaciones y el surtido corren por nuestra cuenta."),
            PAGO,
        ],
        maquinas=["coollocker", "amscombo", "hiboupro"],
        cafe="Café y bebidas calientes a cualquier hora para huéspedes y personal: espresso, americano, capuchino, latte, chocolate y té.",
        msg="Hola, me interesa una máquina vending para un hotel",
    ),
    dict(
        slug="plazas-comerciales", nombre="Plazas comerciales", icono="ti-shopping-cart",
        foto="plazas.jpg", publicar=True,
        title="Máquinas vending para plazas y centros comerciales",
        h1="Máquinas vending para plazas y centros comerciales",
        desc="Máquinas vending para plazas y centros comerciales en CDMX y Estado de México. Equipos robustos para alto tráfico, con pago con tarjeta y efectivo. Comodato, renta o venta.",
        intro="Por los pasillos, estacionamientos y zonas de espera de una plaza pasa mucha gente. Una máquina vending aprovecha ese flujo con bebidas frías y botanas, sin necesidad de un local ni de personal.",
        razones=[
            ("ti-arrows-maximize", "Hecha para alto tráfico", "Equipos robustos y de gran capacidad, como la Vendo 821 para bebidas frías."),
            ("ti-device-desktop", "Impacto visual", "La AMS Combo 39\" llama la atención en pasillos con su pantalla grande."),
            ("ti-percentage", "Esquemas de comisión", "En espacios con alto flujo de personas podemos evaluar contigo un esquema de comisión sobre las ventas."),
            PAGO,
        ],
        maquinas=["vendo821", "amscombo", "hibou52"],
        msg="Hola, me interesa una máquina vending para una plaza comercial",
    ),
    dict(
        slug="agencias-automotrices", nombre="Agencias automotrices", icono="ti-car",
        foto="agencias.jpg", publicar=True,
        title="Máquinas vending para agencias automotrices",
        h1="Máquinas vending para agencias automotrices",
        desc="Máquinas vending para salas de espera de agencias automotrices y talleres de servicio en CDMX y Estado de México. Bebidas y snacks para tus clientes. Comodato, renta o venta.",
        intro="Mientras su auto está en servicio, tus clientes esperan. Una máquina vending en la sala de espera les ofrece bebidas y snacks, y también le da servicio a tu equipo de ventas y de taller.",
        razones=[
            ("ti-car", "Una espera más cómoda", "Bebidas frías y botanas a la mano mientras termina el servicio del auto."),
            ("ti-device-desktop", "Imagen cuidada", "Equipos nuevos de marcas reconocidas, con buena presentación para tu sala de exhibición."),
            ("ti-gift", "Sin inversión en comodato", "Instalamos la máquina sin costo, la surtimos y le damos mantenimiento; tú solo aportas el espacio."),
            PAGO,
        ],
        maquinas=["amscombo", "hibou52", "vendo821"],
        cafe="Buen café para tus clientes mientras esperan su auto: espresso, americano, capuchino, latte, chocolate y té.",
        msg="Hola, me interesa una máquina vending para una agencia automotriz",
    ),
]


# ---------------------------------------------------------------- guías
# El texto de cada guía vive en _fuentes/guias/<slug>.html. Mismas reglas: nada de cifras inventadas.
FECHA = "2026-12-18"           # fecha de las páginas que se regeneran
FECHA_LARGA = "18 de diciembre de 2026"
FECHA_AVISO = "2026-12-18"     # última actualización del aviso de privacidad
FECHA_CAFE = "2026-12-20"      # fecha de la página de máquinas de café

GUIAS = [
    dict(
        slug="comodato-renta-o-compra", icono="ti-adjustments", corto="Comodato, renta o compra",
        title="Comodato, renta o compra de una máquina vending: cuál conviene",
        h1="Comodato, renta o compra: ¿cuál le conviene a tu empresa?",
        desc="Compara las tres formas de tener una máquina vending en tu empresa: quién invierte, quién la surte, quién fija los precios y a quién le conviene cada una.",
        og_titulo="Comodato, renta o compra: ¿cuál te conviene?", og_foto="hibou-52-mixta.webp", og_ajuste="contain",
        msg="Hola, leí la guía de modalidades y quiero cotizar una máquina vending",
    ),
    dict(
        slug="como-funciona-el-comodato", icono="ti-gift", corto="Cómo funciona el comodato",
        title="Cómo funciona el comodato de máquinas vending",
        h1="Cómo funciona el comodato de máquinas vending",
        desc="Qué es el comodato de una máquina vending, qué pone cada parte, cómo se instala en menos de 48 horas hábiles y qué pasa si ya no la quieres.",
        og_titulo="Cómo funciona el comodato de máquinas vending", og_foto="hibou-pro-refrigerada.webp", og_ajuste="contain",
        msg="Hola, leí la guía del comodato y me interesa una máquina vending",
    ),
    dict(
        slug="vending-en-escuelas", icono="ti-school", corto="Vending en escuelas",
        title="Máquinas vending en escuelas: qué se puede vender según la SEP",
        h1="Máquinas vending en escuelas: qué se puede vender",
        desc="Qué dicen los lineamientos de la SEP y Salud sobre la venta de alimentos en escuelas, por qué aplican a las máquinas vending y qué productos sí se pueden ofrecer.",
        og_titulo="Máquinas vending en escuelas: qué se puede vender", og_foto="sectores/escuelas.jpg", og_ajuste="cover",
        msg="Hola, leí la guía de escuelas y me interesa una máquina vending para una escuela",
    ),
]

# Preguntas tomadas tal cual de la sección de preguntas frecuentes de index.html
PREGUNTAS = [
    ("¿Cuánto cuesta tener una máquina vending?",
     "Depende de la modalidad. En <strong>comodato</strong> no pagas nada: nosotros ponemos la máquina, la surtimos y le damos mantenimiento; solo necesitas ceder el espacio. En <strong>renta</strong> pagas una mensualidad fija y tu empresa surte la máquina; en <strong>venta</strong> adquieres el equipo. En renta y venta, la instalación se cotiza. Te enviamos una cotización a la medida."),
    ("¿Quién se encarga del mantenimiento y el surtido?",
     "Depende de la modalidad. En <strong>comodato</strong>, nosotros: el mantenimiento preventivo, las reparaciones y el reabastecimiento de productos corren por nuestra cuenta. En <strong>renta</strong>, tu empresa surte la máquina y se hace cargo de ella. En <strong>venta</strong>, la máquina es tuya: puedes contratarnos el mantenimiento y el surtido, con costo aparte y con factura."),
    ("¿Cuánto tiempo tarda la instalación?",
     "Una vez confirmado el acuerdo, instalamos la máquina en <strong>menos de 48 horas hábiles</strong>. El proceso de instalación en sí tarda aproximadamente 2-3 horas."),
    ("¿Hay contrato o plazo mínimo forzoso?",
     "En comodato y renta no manejamos contratos forzosos. Trabajamos con acuerdos flexibles basados en la confianza mutua. Si en algún momento deseas retirar la máquina, lo hacemos sin penalizaciones; en comodato solo te pedimos avisarnos con 30 días de anticipación."),
    ("¿En qué zonas tienen cobertura?",
     "Actualmente tenemos cobertura en <strong>CDMX y toda el área metropolitana</strong>, incluyendo municipios del Estado de México y zonas conurbadas."),
]

# ---------------------------------------------------------------- estilos
CSS_BASE = r"""/* Páginas por sector de vendingsolutions.mx — generado por _fuentes/sectores/generar.py; no editar a mano */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
:root { --blue-dark: #0D2472; --blue-mid: #1D4ED8; --blue-light: #3B82F6; --blue-pale: #DBEAFE; --blue-muted: #93C5FD; --green-accent: #22C55E; --text: #111827; --text-muted: #6b7280; --border: rgba(0,0,0,0.09); --bg-soft: #F0F4FF; --radius: 14px; --radius-sm: 8px; }
html { scroll-behavior: smooth; }
body { font-family: 'Inter', sans-serif; color: var(--text); background: white; font-size: 16px; line-height: 1.6; }
a { color: inherit; text-decoration: none; }
img { display: block; max-width: 100%; }
:focus-visible { outline: 3px solid var(--blue-light); outline-offset: 2px; }

/* NAV */
nav.top { background: white; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 200; box-shadow: 0 1px 8px rgba(0,0,0,0.06); }
.nav-inner { max-width: 1200px; margin: 0 auto; padding: 0 1.5rem; height: 68px; display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.nav-logo img { height: 52px; width: auto; }
.nav-links { display: flex; gap: 1.5rem; list-style: none; }
.nav-links a { font-size: 14px; color: var(--text-muted); font-weight: 500; white-space: nowrap; }
.nav-links a:hover { color: var(--blue-mid); }
.nav-actions { display: flex; align-items: center; gap: 10px; }
.nav-phone { display: flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 700; color: var(--blue-dark); white-space: nowrap; }
.nav-phone i { color: var(--blue-mid); }
.nav-cta { background: var(--blue-mid); color: white; padding: 9px 20px; border-radius: var(--radius-sm); font-size: 13px; font-weight: 700; white-space: nowrap; }
.nav-cta:hover { background: var(--blue-dark); }
.hamburger { display: none; background: none; border: none; cursor: pointer; font-size: 24px; color: var(--text); padding: 6px; }

/* HERO DEL SECTOR */
.s-hero { background: linear-gradient(135deg, var(--blue-dark) 0%, var(--blue-mid) 100%); color: white; padding: 3.5rem 1.5rem; }
.s-hero-inner { max-width: 1200px; margin: 0 auto; display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 3.5rem; align-items: center; }
.crumbs { font-size: 13px; color: rgba(255,255,255,0.7); margin-bottom: 1.25rem; }
.crumbs ol { list-style: none; display: flex; flex-wrap: wrap; gap: 6px; }
.crumbs li + li::before { content: '›'; margin-right: 6px; color: rgba(255,255,255,0.5); }
.crumbs a { text-decoration: underline; }
.s-badge { display: inline-flex; align-items: center; gap: 6px; background: rgba(255,255,255,0.12); color: #bfdbfe; font-size: 12px; font-weight: 600; letter-spacing: 1px; padding: 6px 14px; border-radius: 99px; margin-bottom: 1rem; border: 1px solid rgba(255,255,255,0.2); }
.s-hero h1 { font-size: clamp(28px, 3.4vw, 46px); font-weight: 800; line-height: 1.15; margin-bottom: 1rem; }
.s-hero .lead { font-size: 17px; color: rgba(255,255,255,0.82); line-height: 1.7; margin-bottom: 1.75rem; }
.s-btns { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 1.5rem; }
.btn-yellow { background: #fde047; color: var(--blue-dark); padding: 14px 28px; border-radius: var(--radius-sm); font-size: 15px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; gap: 8px; }
.btn-yellow:hover { box-shadow: 0 8px 24px rgba(253,224,71,0.4); }
.btn-wa { background: #25D366; color: white; padding: 14px 24px; border-radius: var(--radius-sm); font-size: 15px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; gap: 8px; }
.btn-wa:hover { opacity: 0.9; }
.s-trust { display: flex; gap: 0.5rem 1.5rem; flex-wrap: wrap; }
.s-trust span { display: flex; align-items: center; gap: 8px; font-size: 13px; color: rgba(255,255,255,0.75); }
.s-trust i { color: var(--green-accent); font-size: 16px; }
.s-photo img { width: 100%; height: auto; aspect-ratio: 3 / 2; object-fit: cover; border-radius: var(--radius); box-shadow: 0 20px 60px rgba(0,0,0,0.3); }

/* SECCIONES */
.section { padding: 4.5rem 1.5rem; }
.section-alt { background: var(--bg-soft); }
.container { max-width: 1200px; margin: 0 auto; }
.section-head { text-align: center; margin-bottom: 2.75rem; }
.eyebrow { font-size: 12px; font-weight: 700; letter-spacing: 2px; color: var(--blue-mid); margin-bottom: 0.75rem; }
.section-title { font-size: clamp(24px, 3vw, 34px); font-weight: 800; color: var(--blue-dark); line-height: 1.2; margin-bottom: 0.75rem; }
.section-desc { font-size: 16px; color: var(--text-muted); max-width: 620px; margin: 0 auto; line-height: 1.7; }

/* RAZONES */
.reasons { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.25rem; }
.reason { background: white; border: 1px solid var(--border); border-radius: var(--radius); padding: 1.75rem 1.5rem; }
.reason-icon { width: 52px; height: 52px; background: var(--blue-pale); border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 24px; color: var(--blue-mid); margin-bottom: 1rem; }
.reason h3 { font-size: 16px; font-weight: 800; color: var(--blue-dark); margin-bottom: 0.4rem; }
.reason p { font-size: 14px; color: var(--text-muted); line-height: 1.6; }

.s-note { display: flex; gap: 10px; align-items: flex-start; max-width: 880px; margin: 1.75rem auto 0; background: var(--bg-soft); border: 1px dashed var(--blue-muted); border-radius: var(--radius); padding: 1rem 1.25rem; font-size: 13.5px; color: var(--text-muted); line-height: 1.6; }
.s-note i { font-size: 20px; color: var(--blue-mid); margin-top: 1px; }
.s-note a { color: var(--blue-mid); font-weight: 600; text-decoration: underline; }

/* MÁQUINAS RECOMENDADAS */
.machines { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.5rem; }
.machine { background: white; border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; display: flex; flex-direction: column; }
.machine-photo { position: relative; height: 240px; background: #F3F4F6; }
.machine-photo img { width: 100%; height: 100%; object-fit: contain; padding: 36px 12px 8px; }
.m-brand { position: absolute; top: 12px; left: 12px; background: var(--blue-dark); color: white; font-size: 10px; font-weight: 800; padding: 4px 10px; border-radius: 99px; letter-spacing: 1px; }
.m-type { position: absolute; top: 12px; right: 12px; background: white; color: var(--blue-mid); font-size: 10px; font-weight: 800; padding: 4px 10px; border-radius: 99px; border: 1px solid var(--blue-pale); }
.machine-body { padding: 1.4rem; display: flex; flex-direction: column; flex: 1; }
.machine-body h3 { font-size: 17px; font-weight: 800; color: var(--blue-dark); margin-bottom: 0.4rem; }
.machine-body p { font-size: 13.5px; color: var(--text-muted); line-height: 1.6; margin-bottom: 1rem; flex: 1; }
.machine-cta { display: flex; gap: 8px; }
.machine-cta a:first-child { flex: 1; text-align: center; background: var(--blue-mid); color: white; padding: 10px; border-radius: var(--radius-sm); font-size: 13px; font-weight: 700; }
.machine-cta a:first-child:hover { background: var(--blue-dark); }
.machine-cta .m-wa { background: #25D366; color: white; padding: 10px 12px; border-radius: var(--radius-sm); font-size: 16px; display: flex; align-items: center; }
.machine-feature { grid-column: 1 / -1; flex-direction: row; border-color: #EAD7BF; box-shadow: 0 18px 50px rgba(120,72,28,0.10); }
.machine-feature .machine-photo { flex: 0 0 30%; height: auto; min-height: 340px; background: radial-gradient(circle at 50% 42%, #FFFFFF 0%, #FBF4EA 55%, #F1E2CC 100%); }
.machine-feature .machine-photo img { position: absolute; inset: 0; padding: 40px 16px 50px; mix-blend-mode: multiply; }
.machine-feature .m-type { color: #8A4B1C; border-color: #EAD7BF; }
.m-new { position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%); background: linear-gradient(100deg, #9A5524, #D9954F); color: #fff; font-size: 11px; font-weight: 800; letter-spacing: 2px; padding: 5px 14px; border-radius: 99px; box-shadow: 0 6px 18px rgba(154,85,36,0.35); }
.machine-feature .machine-body { justify-content: center; padding: 1.75rem 2rem; }
.m-kicker { display: flex; align-items: center; gap: 6px; font-size: 12px !important; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; color: #8A4B1C !important; margin-bottom: 0.4rem !important; flex: none !important; }
.machine-feature .machine-body h3 { font-size: 22px; }
.machine-feature .machine-body p:not(.m-kicker) { font-size: 15px; flex: none; }
.machine-feature .machine-cta { max-width: 420px; }
.more-link { text-align: center; margin-top: 1.75rem; font-size: 14px; }
.more-link a { color: var(--blue-mid); font-weight: 700; text-decoration: underline; }

/* MODALIDADES */
.modes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.25rem; max-width: 1000px; margin: 0 auto; }
.mode { background: white; border: 1px solid var(--border); border-radius: var(--radius); padding: 1.75rem 1.5rem; display: flex; flex-direction: column; }
.mode.featured { border: 2px solid var(--blue-mid); }
.mode-icon { font-size: 26px; color: var(--blue-mid); margin-bottom: 0.75rem; }
.mode h3 { font-size: 19px; font-weight: 800; color: var(--blue-dark); }
.mode .sub { font-size: 13px; font-weight: 600; color: var(--blue-mid); margin-bottom: 0.75rem; }
.mode p { font-size: 14px; color: var(--text-muted); line-height: 1.6; flex: 1; margin-bottom: 1rem; }
.mode-wa { display: flex; align-items: center; justify-content: center; gap: 6px; padding: 10px; border-radius: var(--radius-sm); font-size: 14px; font-weight: 700; border: 1.5px solid #25D366; color: #15803D; }
.mode-wa:hover { background: #25D366; color: white; }
.modes-note { text-align: center; margin-top: 1.5rem; font-size: 14px; color: var(--text-muted); }
.modes-note a { color: var(--blue-mid); font-weight: 700; text-decoration: underline; }

/* PROCESO */
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.25rem; counter-reset: paso; }
.step { text-align: center; padding: 0 0.5rem; }
.step-num { width: 60px; height: 60px; border-radius: 50%; background: var(--blue-mid); color: white; font-size: 20px; font-weight: 800; display: flex; align-items: center; justify-content: center; margin: 0 auto 1rem; }
.step h3 { font-size: 15px; font-weight: 700; color: var(--blue-dark); margin-bottom: 0.3rem; }
.step p { font-size: 13.5px; color: var(--text-muted); line-height: 1.5; }

/* CLIENTES */
.clients-line { max-width: 780px; margin: 0 auto; text-align: center; font-size: 16px; color: var(--text-muted); line-height: 1.7; }
.clients-line strong { color: var(--blue-dark); }
.clients-line a { color: var(--blue-mid); font-weight: 700; text-decoration: underline; }

/* PREGUNTAS */
.faq { max-width: 780px; margin: 0 auto; display: flex; flex-direction: column; gap: 12px; }
.faq details { background: white; border: 1px solid var(--border); border-radius: var(--radius); }
.faq summary { padding: 1.15rem 1.5rem; font-size: 15px; font-weight: 700; color: var(--blue-dark); cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
.faq summary::-webkit-details-marker { display: none; }
.faq summary i { font-size: 18px; color: var(--blue-mid); transition: transform 0.3s; flex-shrink: 0; }
.faq details[open] summary i { transform: rotate(45deg); }
.faq details p { font-size: 14px; color: var(--text-muted); line-height: 1.7; padding: 0 1.5rem 1.25rem; }

/* CONTACTO */
.contact-grid { display: grid; grid-template-columns: 1fr 1.2fr; gap: 3.5rem; align-items: start; }
.contact-left h2 { font-size: 30px; font-weight: 800; color: var(--blue-dark); margin-bottom: 1rem; line-height: 1.2; }
.contact-left > p { font-size: 15px; color: var(--text-muted); margin-bottom: 1.75rem; line-height: 1.7; }
.contact-items { display: flex; flex-direction: column; gap: 1.1rem; }
.contact-item { display: flex; align-items: center; gap: 14px; }
.ci-icon { width: 46px; height: 46px; background: var(--blue-pale); border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center; font-size: 20px; color: var(--blue-mid); flex-shrink: 0; }
.ci-label { font-size: 11px; color: var(--text-muted); font-weight: 500; }
.ci-value { font-size: 15px; font-weight: 700; color: var(--blue-dark); }
.ci-value a { color: var(--blue-mid); }
.form-card { background: white; border: 1px solid var(--border); border-radius: var(--radius); padding: 2.25rem; box-shadow: 0 4px 24px rgba(13,36,114,0.06); }
.form-card h3 { font-size: 21px; font-weight: 800; color: var(--blue-dark); margin-bottom: 0.3rem; }
.form-card .form-sub { font-size: 14px; color: var(--text-muted); margin-bottom: 1.5rem; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.form-group { margin-bottom: 1rem; }
.form-group label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
.form-group input, .form-group textarea, .form-group select { width: 100%; padding: 11px 14px; border: 1.5px solid var(--border); border-radius: var(--radius-sm); font-size: 14px; font-family: inherit; color: var(--text); background: var(--bg-soft); }
.form-group input:focus, .form-group textarea:focus, .form-group select:focus { outline: none; border-color: var(--blue-mid); background: white; }
.form-group textarea { resize: vertical; min-height: 96px; }
.btn-submit { width: 100%; background: var(--blue-mid); color: white; border: none; padding: 14px; border-radius: var(--radius-sm); font-size: 15px; font-weight: 800; cursor: pointer; font-family: inherit; display: flex; align-items: center; justify-content: center; gap: 8px; }
.btn-submit:hover { background: var(--blue-dark); }
.form-legal { font-size: 12px; color: var(--text-muted); text-align: center; margin-top: 10px; }
.form-legal a { color: var(--blue-mid); text-decoration: underline; }
.form-status { display: none; font-size: 14px; line-height: 1.5; padding: 12px 14px; border-radius: var(--radius-sm); margin-top: 10px; }
.form-status.ok { display: block; background: #DCFCE7; color: #14532D; }
.form-status.error { display: block; background: #FEE2E2; color: #7F1D1D; }

/* OTROS SECTORES */
.others { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; }
.others a { display: inline-flex; align-items: center; gap: 8px; background: white; border: 1px solid var(--border); border-radius: 99px; padding: 10px 18px; font-size: 14px; font-weight: 600; color: var(--blue-dark); }
.others a:hover { border-color: var(--blue-mid); color: var(--blue-mid); }
.others i { color: var(--blue-mid); }

/* CTA */
.cta { background: linear-gradient(135deg, var(--blue-dark) 0%, var(--blue-mid) 100%); padding: 4rem 1.5rem; text-align: center; color: white; }
.cta h2 { font-size: clamp(22px, 3vw, 34px); font-weight: 800; margin-bottom: 0.75rem; }
.cta p { font-size: 16px; color: rgba(255,255,255,0.78); margin-bottom: 2rem; }
.cta .s-btns { justify-content: center; margin-bottom: 0; }
.btn-ghost { border: 2px solid rgba(255,255,255,0.4); color: white; padding: 12px 24px; border-radius: var(--radius-sm); font-size: 15px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px; }
.btn-ghost:hover { border-color: white; }

/* FOOTER */
footer { background: #060e2e; color: rgba(255,255,255,0.55); padding: 3.5rem 2rem 2rem; }
.footer-top { max-width: 1200px; margin: 0 auto; display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 3rem; padding-bottom: 2.5rem; border-bottom: 1px solid rgba(255,255,255,0.08); margin-bottom: 2rem; }
.footer-logo { display: inline-block; background: white; border-radius: var(--radius-sm); padding: 10px 14px; margin-bottom: 1rem; }
.footer-logo img { height: 52px; width: auto; }
.footer-desc { font-size: 14px; line-height: 1.7; max-width: 280px; }
.footer-col h4 { font-size: 13px; font-weight: 700; color: white; margin-bottom: 1.1rem; letter-spacing: 0.5px; }
.footer-col ul { list-style: none; display: flex; flex-direction: column; gap: 0.7rem; }
.footer-col ul a { font-size: 14px; }
.footer-col ul a:hover { color: white; }
.footer-bottom { max-width: 1200px; margin: 0 auto; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 1rem; font-size: 13px; }

/* WHATSAPP FLOTANTE */
.wa-float { position: fixed; bottom: 24px; right: 24px; z-index: 400; background: #25D366; color: white; width: 58px; height: 58px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 28px; box-shadow: 0 4px 20px rgba(37,211,102,0.5); }
.wa-float:hover { transform: scale(1.08); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
"""

CSS_GUIAS = r"""
/* GUÍAS */
.g-hero { background: linear-gradient(135deg, var(--blue-dark) 0%, var(--blue-mid) 100%); color: white; padding: 3rem 1.5rem 3.25rem; }
.g-hero-inner { max-width: 760px; margin: 0 auto; }
.g-hero h1 { font-size: clamp(28px, 3.6vw, 42px); font-weight: 800; line-height: 1.15; margin-bottom: 1rem; }
.g-hero .lead { font-size: 17px; color: rgba(255,255,255,0.82); line-height: 1.7; }
.g-meta { display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; font-size: 13.5px; color: rgba(255,255,255,0.75); }
.g-meta span { display: inline-flex; align-items: center; gap: 6px; }
.g-meta i { color: #bfdbfe; }
.g-wrap { padding: 3rem 1.5rem 4rem; }
.g-body { max-width: 760px; margin: 0 auto; font-size: 17px; line-height: 1.75; color: #1f2937; }
.g-body > * + * { margin-top: 1.1rem; }
.g-body h2 { font-size: clamp(21px, 2.4vw, 26px); font-weight: 800; color: var(--blue-dark); line-height: 1.25; margin-top: 2.6rem; }
.g-body a { color: var(--blue-mid); font-weight: 600; text-decoration: underline; }
.g-body strong { color: var(--text); }
.g-lead { font-size: 19px; color: var(--text); line-height: 1.7; }
.g-box { background: var(--bg-soft); border: 1px solid var(--blue-pale); border-left: 4px solid var(--blue-mid); border-radius: var(--radius); padding: 1.25rem 1.5rem; font-size: 16px; }
.g-box-t { display: flex; align-items: center; gap: 8px; font-weight: 800; color: var(--blue-dark); margin-bottom: 0.6rem; }
.g-box-t i { color: var(--green-accent); font-size: 20px; }
.g-box ul, .g-list, .g-card ul { padding-left: 1.25rem; display: flex; flex-direction: column; gap: 0.55rem; }
.g-steps { padding-left: 1.5rem; display: flex; flex-direction: column; gap: 0.75rem; }
.g-steps li::marker { color: var(--blue-mid); font-weight: 800; }
.g-table { border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; }
.g-table table { width: 100%; border-collapse: collapse; font-size: 15px; line-height: 1.5; }
.g-table th, .g-table td { padding: 12px 14px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--border); }
.g-table thead th { background: var(--blue-dark); color: white; font-weight: 700; }
.g-table tbody th { background: var(--bg-soft); color: var(--blue-dark); font-weight: 700; }
.g-table tbody tr:last-child th, .g-table tbody tr:last-child td { border-bottom: none; }
.g-split { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.g-card { background: white; border: 1px solid var(--border); border-radius: var(--radius); padding: 1.25rem 1.4rem; font-size: 16px; }
.g-card-t { display: flex; align-items: center; gap: 8px; font-weight: 800; color: var(--blue-dark); margin-bottom: 0.6rem; }
.g-card-t i { color: var(--blue-mid); font-size: 20px; }
.g-more a { display: inline-flex; align-items: center; gap: 6px; font-weight: 700; }
.g-source { font-size: 14px; color: var(--text-muted); line-height: 1.65; border-top: 1px solid var(--border); padding-top: 1.25rem; margin-top: 2.5rem !important; }
.g-cta-box { max-width: 760px; margin: 3rem auto 0; background: linear-gradient(135deg, var(--blue-dark) 0%, var(--blue-mid) 100%); color: white; border-radius: var(--radius); padding: 1.75rem 2rem; display: flex; align-items: center; justify-content: space-between; gap: 1.25rem; flex-wrap: wrap; }
.g-cta-box .t { font-size: 19px; font-weight: 800; margin-bottom: 0.2rem; }
.g-cta-box .s { font-size: 14.5px; color: rgba(255,255,255,0.8); }
.g-cta-box .s-btns { margin: 0; }

/* LISTA DE GUÍAS */
.guides { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.25rem; }
.guides.two { grid-template-columns: repeat(2, 1fr); max-width: 840px; margin: 0 auto; }
.guide-card { background: white; border: 1px solid var(--border); border-radius: var(--radius); padding: 1.75rem 1.5rem; display: flex; flex-direction: column; transition: border-color 0.2s, box-shadow 0.2s; }
.guide-card:hover { border-color: var(--blue-mid); box-shadow: 0 8px 24px rgba(13,36,114,0.08); }
.guide-card h2, .guide-card h3 { font-size: 18px; font-weight: 800; color: var(--blue-dark); line-height: 1.3; margin-bottom: 0.5rem; }
.guide-card p { font-size: 14.5px; color: var(--text-muted); line-height: 1.6; flex: 1; margin-bottom: 1rem; }
.guide-more { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 700; color: var(--blue-mid); }
"""

CSS_CAFE = r"""
/* Página de máquinas de café */
.s-photo.s-cafe { position: relative; height: 470px; border-radius: var(--radius); background: radial-gradient(circle at 50% 42%, #FFFFFF 0%, #FBF4EA 55%, #F1E2CC 100%); box-shadow: 0 20px 60px rgba(0,0,0,0.3); }
.s-photo.s-cafe img { position: absolute; inset: 0; width: 100%; height: 100%; aspect-ratio: auto; object-fit: contain; padding: 34px 20px 58px; border-radius: 0; box-shadow: none; mix-blend-mode: multiply; }
.s-cafe .m-brand { position: absolute; top: 14px; left: 14px; background: var(--blue-dark); color: white; font-size: 11px; font-weight: 800; letter-spacing: 1px; padding: 4px 10px; border-radius: 99px; }
.cafe-bebidas { list-style: none; display: flex; flex-wrap: wrap; gap: 8px; margin: -0.5rem 0 1.6rem; }
.cafe-bebidas li { font-size: 13.5px; font-weight: 700; color: #FCE7C8; background: rgba(255,255,255,0.08); border: 1px solid rgba(243,201,142,0.45); padding: 6px 14px; border-radius: 99px; }
.cafe-ficha { display: grid; grid-template-columns: 260px 1fr; gap: 2.5rem; align-items: center; max-width: 900px; margin: 0 auto; background: white; border: 1px solid #EAD7BF; border-radius: var(--radius); padding: 2rem 2.25rem; box-shadow: 0 18px 50px rgba(120,72,28,0.10); }
.cafe-ficha-foto { height: 380px; border-radius: var(--radius-sm); background: radial-gradient(circle at 50% 42%, #FFFFFF 0%, #FBF4EA 60%, #F1E2CC 100%); display: flex; align-items: center; justify-content: center; }
.cafe-ficha-foto img { height: 340px; width: auto; mix-blend-mode: multiply; }
.cafe-ficha dl { display: grid; gap: 0; }
.cafe-ficha dl div { display: grid; grid-template-columns: 130px 1fr; gap: 1rem; padding: 0.85rem 0; border-bottom: 1px solid var(--border); }
.cafe-ficha dl div:last-child { border-bottom: none; }
.cafe-ficha dt { font-size: 12px; font-weight: 800; letter-spacing: 1px; text-transform: uppercase; color: #8A4B1C; padding-top: 2px; }
.cafe-ficha dd { font-size: 15px; color: var(--text); line-height: 1.55; }
.m-mas { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 700; color: #8A4B1C; margin: -0.5rem 0 1rem; }
.m-mas:hover { text-decoration: underline; }
@media (max-width: 900px) {
  .s-photo.s-cafe { height: 380px; max-width: 520px; width: 100%; }
  .cafe-ficha { grid-template-columns: 1fr; padding: 1.5rem; gap: 1.25rem; }
  .cafe-ficha-foto { height: 300px; }
  .cafe-ficha-foto img { height: 270px; }
}
@media (max-width: 600px) {
  .cafe-ficha dl div { grid-template-columns: 1fr; gap: 0.2rem; }
}
"""

CSS_GUIAS_RESPONSIVE = r"""
@media (max-width: 900px) {
  .guides, .guides.two { grid-template-columns: 1fr; max-width: 560px; margin: 0 auto; }
}
@media (max-width: 640px) {
  .g-hero { padding: 2rem 1.25rem 2.25rem; }
  .g-wrap { padding: 2.25rem 1.25rem 3rem; }
  .g-body { font-size: 16px; }
  .g-lead { font-size: 17.5px; }
  .g-split { grid-template-columns: 1fr; }
  .g-table { border: none; border-radius: 0; overflow: visible; }
  .g-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  .g-table tr { display: block; border: 1px solid var(--border); border-radius: var(--radius-sm); margin-bottom: 10px; overflow: hidden; }
  .g-table tbody th { display: block; border-bottom: 1px solid var(--border); }
  .g-table td { display: flex; justify-content: space-between; gap: 1rem; text-align: right; }
  .g-table td::before { content: attr(data-l); font-weight: 700; color: var(--blue-dark); text-align: left; }
  .g-table tbody tr:last-child td { border-bottom: 1px solid var(--border); }
  .g-table tbody tr td:last-child { border-bottom: none; }
  .g-cta-box { padding: 1.5rem; }
  .g-cta-box .s-btns { width: 100%; }
}
"""

CSS_RESPONSIVE = r"""
/* RESPONSIVE */
@media (max-width: 1024px) {
  .reasons { grid-template-columns: repeat(2, 1fr); }
  .nav-phone { display: none; }
}
@media (max-width: 900px) {
  .s-hero-inner { grid-template-columns: 1fr; gap: 2rem; }
  .s-photo { max-width: 520px; }
  .machines { grid-template-columns: 1fr; max-width: 460px; margin: 0 auto; }
  .machine-feature { flex-direction: column; }
  .machine-feature .machine-photo { flex: none; min-height: 0; height: 320px; }
  .machine-feature .machine-body { padding: 1.4rem; }
  .modes { grid-template-columns: 1fr; max-width: 460px; }
  .steps { grid-template-columns: repeat(2, 1fr); gap: 2rem 1rem; }
  .contact-grid { grid-template-columns: 1fr; gap: 2.5rem; }
  .footer-top { grid-template-columns: 1fr 1fr; gap: 2rem; }
  .nav-links { display: none; }
  .nav-links.open { display: flex; flex-direction: column; gap: 0; position: absolute; top: 100%; left: 0; right: 0; background: white; border-bottom: 1px solid var(--border); box-shadow: 0 12px 24px rgba(0,0,0,0.08); padding: 0.5rem 1.5rem 1rem; }
  .nav-links.open a { display: block; padding: 12px 0; font-size: 16px; border-bottom: 1px solid var(--border); }
  .hamburger { display: block; }
  .nav-cta { display: none; }
}
@media (max-width: 640px) {
  .nav-inner { height: 60px; }
  .nav-logo img { height: 42px; }
  .s-hero { padding: 2rem 1.25rem 2.5rem; }
  .s-hero .lead { font-size: 15.5px; margin-bottom: 1.25rem; }
  .s-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .s-btns a { padding: 14px 10px; font-size: 14.5px; }
  .reasons { grid-template-columns: 1fr; }
  .section { padding: 3.5rem 1.25rem; }
  .form-row { grid-template-columns: 1fr; }
  .form-card { padding: 1.5rem; }
  .footer-top { grid-template-columns: 1fr; }
  .cta .s-btns { grid-template-columns: 1fr; max-width: 320px; margin: 0 auto; }
  footer { padding-bottom: 6rem; }
}
"""


def iconos_desde_index() -> str:
    idx = (RAIZ / "index.html").read_text(encoding="utf-8")
    base = re.search(r"^\s*\.ti \{.*\}$", idx, re.M).group(0).strip()
    reglas = [r.strip() for r in re.findall(r"^\s*\.ti-[a-z0-9-]+\{--ti:.*\}$", idx, re.M)]
    assert reglas, "no encontré los íconos en index.html"
    return "\n/* ÍCONOS: Tabler Icons v3.48.0 (licencia MIT, tabler.io/icons), copiados de index.html */\n" + base + "\n" + "\n".join(reglas) + "\n"


# ---------------------------------------------------------------- plantilla
def nav() -> str:
    return f"""<nav class="top" aria-label="Principal">
  <div class="nav-inner">
    <a href="/" class="nav-logo" aria-label="Vending Solutions México — inicio">
      <img src="/img/logo-sm.webp" alt="Vending Solutions México" width="144" height="52" />
    </a>
    <ul class="nav-links" id="navLinks">
      <li><a href="/#maquinas">Máquinas</a></li>
      <li><a href="/#modalidades">Modalidades</a></li>
      <li><a href="/#sectores">Sectores</a></li>
      <li><a href="/#clientes">Clientes</a></li>
      <li><a href="/#faq">FAQ</a></li>
      <li><a href="#contacto">Contacto</a></li>
    </ul>
    <div class="nav-actions">
      <a href="https://wa.me/525580387757" target="_blank" rel="noopener" class="nav-phone" aria-label="Escribir por WhatsApp al {TEL}"><i class="ti ti-brand-whatsapp"></i> {TEL}</a>
      <a href="#contacto" class="nav-cta">Cotización gratis</a>
    </div>
    <button class="hamburger" id="menuBtn" aria-label="Abrir menú" aria-expanded="false" aria-controls="navLinks"><i class="ti ti-menu-2"></i></button>
  </div>
</nav>"""


def footer(publicados) -> str:
    sect = "\n".join(f'        <li><a href="/sectores/{s["slug"]}/">{e(s["nombre"])}</a></li>' for s in publicados)
    return f"""<footer>
  <div class="footer-top">
    <div>
      <div class="footer-logo"><img src="/img/logo-sm.webp" alt="Vending Solutions México" width="144" height="52" loading="lazy" /></div>
      <p class="footer-desc">Distribuidores de máquinas vending de botana mixta, refrigerada y de café para negocios y corporativos en CDMX y área metropolitana.</p>
    </div>
    <div class="footer-col">
      <h4>Navegación</h4>
      <ul>
        <li><a href="/">Inicio</a></li>
        <li><a href="/#maquinas">Máquinas</a></li>
        <li><a href="/maquinas-de-cafe/">Máquinas de café</a></li>
        <li><a href="/#modalidades">Modalidades</a></li>
        <li><a href="/guias/">Guías</a></li>
        <li><a href="/#clientes">Clientes</a></li>
        <li><a href="/#faq">Preguntas frecuentes</a></li>
      </ul>
    </div>
    <div class="footer-col">
      <h4>Sectores</h4>
      <ul>
{sect}
      </ul>
    </div>
    <div class="footer-col">
      <h4>Contacto</h4>
      <ul>
        <li><a href="https://wa.me/525580387757" target="_blank" rel="noopener">WhatsApp {TEL}</a></li>
        <li><a href="mailto:alvaroe@vendingsolutions.mx">alvaroe@vendingsolutions.mx</a></li>
        <li><a href="#contacto">Cotización gratis</a></li>
      </ul>
    </div>
  </div>
  <div class="footer-bottom">
    <span>© 2026 Vending Solutions México · Todos los derechos reservados</span>
    <span><a href="/aviso-de-privacidad.html" style="text-decoration:underline">Aviso de Privacidad</a> · CDMX y área metropolitana</span>
  </div>
</footer>"""


def bloque_contacto(titulo, asunto, campo, valor, m) -> str:
    return f"""<section class="section" id="contacto">
  <div class="container">
    <div class="contact-grid">
      <div class="contact-left">
        <p class="eyebrow">CONTACTO</p>
        <h2>{e(titulo)}</h2>
        <p>Déjanos tus datos y te enviamos una propuesta a la medida, sin compromiso. También puedes escribirnos por WhatsApp.</p>
        <div class="contact-items">
          <div class="contact-item"><div class="ci-icon"><i class="ti ti-brand-whatsapp"></i></div><div><p class="ci-label">WhatsApp</p><p class="ci-value"><a href="{wa(m)}" target="_blank" rel="noopener">{TEL}</a></p></div></div>
          <div class="contact-item"><div class="ci-icon"><i class="ti ti-mail"></i></div><div><p class="ci-label">Correo</p><p class="ci-value"><a href="mailto:alvaroe@vendingsolutions.mx">alvaroe@vendingsolutions.mx</a></p></div></div>
          <div class="contact-item"><div class="ci-icon"><i class="ti ti-map-pin"></i></div><div><p class="ci-label">Cobertura</p><p class="ci-value">CDMX y área metropolitana</p></div></div>
        </div>
      </div>
      <div class="form-card">
        <h3>Solicita tu cotización</h3>
        <p class="form-sub">Te respondemos a la brevedad.</p>
        <form class="js-form" action="{FORM}" method="POST">
          <input type="hidden" name="_subject" value="Nueva cotización desde vendingsolutions.mx ({e(asunto)})" />
          <input type="hidden" name="{campo}" value="{e(valor)}" />
          <input type="text" name="_gotcha" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none" />
          <div class="form-row">
            <div class="form-group"><label for="c-nombre">Nombre</label><input id="c-nombre" type="text" name="nombre" placeholder="Tu nombre" autocomplete="name" required /></div>
            <div class="form-group"><label for="c-empresa">Empresa</label><input id="c-empresa" type="text" name="empresa" placeholder="Nombre de tu empresa" autocomplete="organization" /></div>
          </div>
          <div class="form-row">
            <div class="form-group"><label for="c-email">Correo electrónico</label><input id="c-email" type="email" name="email" placeholder="tu@empresa.com" autocomplete="email" required /></div>
            <div class="form-group"><label for="c-telefono">Teléfono</label><input id="c-telefono" type="tel" name="telefono" placeholder="+52 55 0000 0000" autocomplete="tel" /></div>
          </div>
          <div class="form-group"><label for="c-modalidad">Modalidad de interés</label>
            <select id="c-modalidad" name="modalidad">
              <option value="">Selecciona una opción</option>
              <option>Comodato</option><option>Renta</option><option>Venta</option>
              <option>Esquema de comisión</option><option>Aún no lo sé</option>
            </select>
          </div>
          <div class="form-group"><label for="c-mensaje">Mensaje</label><textarea id="c-mensaje" name="mensaje" placeholder="Cuéntanos sobre tu espacio y qué necesitas..."></textarea></div>
          <button type="submit" class="btn-submit"><i class="ti ti-send"></i> Enviar cotización</button>
          <p class="form-legal">Al enviar este formulario aceptas nuestro <a href="/aviso-de-privacidad.html">Aviso de Privacidad</a>.</p>
          <p class="form-status" role="status"></p>
        </form>
      </div>
    </div>
  </div>
</section>"""


SCRIPT = """<script>
  // Menú en celular
  const menuBtn = document.getElementById('menuBtn');
  const navLinks = document.getElementById('navLinks');
  function setMenu(open) {
    navLinks.classList.toggle('open', open);
    menuBtn.setAttribute('aria-expanded', open);
    menuBtn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
    menuBtn.innerHTML = open ? '<i class="ti ti-x"></i>' : '<i class="ti ti-menu-2"></i>';
  }
  menuBtn.addEventListener('click', () => setMenu(!navLinks.classList.contains('open')));
  navLinks.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false)));

  // Medición (Google Analytics): clics en WhatsApp y en el teléfono
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href]');
    if (!a || typeof gtag !== 'function') return;
    const zona = a.closest('[id]');
    const donde = (zona && zona.id) || a.className.split(' ')[0] || 'pagina';
    if (a.href.includes('wa.me/')) gtag('event', 'clic_whatsapp', { ubicacion: donde, pagina: location.pathname });
    else if (a.href.startsWith('tel:')) gtag('event', 'clic_telefono', { ubicacion: donde, pagina: location.pathname });
  });

  // Formulario: envío sin salir de la página y mensaje en español
  document.querySelectorAll('.js-form').forEach(form => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const status = form.querySelector('.form-status');
      const btn = form.querySelector('button[type="submit"]');
      const btnHtml = btn.innerHTML;
      btn.disabled = true;
      btn.textContent = 'Enviando…';
      status.className = 'form-status';
      try {
        const res = await fetch(form.action, { method: 'POST', body: new FormData(form), headers: { 'Accept': 'application/json' } });
        if (!res.ok) throw new Error(res.status);
        form.reset();
        if (typeof gtag === 'function') gtag('event', 'generate_lead', { pagina: location.pathname });
        status.textContent = '¡Gracias! Recibimos tu mensaje y te contactaremos muy pronto.';
        status.classList.add('ok');
      } catch (err) {
        status.innerHTML = 'No pudimos enviar tu mensaje. Inténtalo de nuevo o escríbenos por <a href="https://wa.me/525580387757" target="_blank" rel="noopener" style="text-decoration:underline">WhatsApp</a>.';
        status.classList.add('error');
      } finally {
        btn.disabled = false;
        btn.innerHTML = btnHtml;
      }
    });
  });
</script>"""


def pagina(s, publicados) -> str:
    url = f"{SITIO}/sectores/{s['slug']}/"
    nombre = s["nombre"]
    title = f"{s['title']} | Vending Solutions México"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Service",
                "name": s["h1"],
                "serviceType": "Máquinas vending",
                "description": s["desc"],
                "url": url,
                "areaServed": ["Ciudad de México", "Estado de México"],
                "provider": {
                    "@type": "LocalBusiness",
                    "name": "Vending Solutions México",
                    "url": f"{SITIO}/",
                },
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITIO}/"},
                    {"@type": "ListItem", "position": 2, "name": nombre, "item": url},
                ],
            },
        ],
    }
    ld_txt = "\n".join("  " + l for l in json.dumps(ld, ensure_ascii=False, indent=2).split("\n"))

    razones = "\n".join(
        f"""      <div class="reason">
        <div class="reason-icon"><i class="ti {ic}"></i></div>
        <h3>{e(t)}</h3>
        <p>{e(p)}</p>
      </div>""" for ic, t, p in s["razones"])

    maqs = []
    for k in s["maquinas"]:
        img, nom, marca, tipo, txt = MAQUINAS[k]
        limpio = nom.replace('"', "")
        maqs.append(f"""      <div class="machine">
        <div class="machine-photo">
          <img src="/img/{img}" alt="Máquina {e(limpio)}" width="700" height="700" loading="lazy" />
          <span class="m-brand">{marca}</span><span class="m-type">{tipo}</span>
        </div>
        <div class="machine-body">
          <h3>{e(nom)}</h3>
          <p>{e(txt)}</p>
          <div class="machine-cta">
            <a href="#contacto">Solicitar cotización</a>
            <a href="{wa('Hola, me interesa la máquina ' + limpio + ' para ' + nombre.lower())}" target="_blank" rel="noopener" class="m-wa" aria-label="Preguntar por WhatsApp por la {e(limpio)}"><i class="ti ti-brand-whatsapp"></i></a>
          </div>
        </div>
      </div>""")
    if s.get("cafe"):
        maqs.insert(0, f"""      <div class="machine machine-feature">
        <div class="machine-photo">
          <img src="/img/necta-opera.webp" alt="Máquina de café Necta Opera" width="358" height="1032" loading="lazy" />
          <span class="m-brand">NECTA</span><span class="m-type">CAFÉ</span><span class="m-new">NUEVA</span>
        </div>
        <div class="machine-body">
          <p class="m-kicker"><i class="ti ti-coffee"></i> Novedad · Máquina de café</p>
          <h3>Necta Opera</h3>
          <p>{e(s["cafe"])} De la marca italiana Necta, en comodato, renta o venta.</p>
          <a href="/maquinas-de-cafe/" class="m-mas">Conoce la máquina de café <i class="ti ti-arrow-right"></i></a>
          <div class="machine-cta">
            <a href="#contacto">Solicitar cotización</a>
            <a href="{wa('Hola, me interesa la máquina de café Necta Opera para ' + nombre.lower())}" target="_blank" rel="noopener" class="m-wa" aria-label="Preguntar por WhatsApp por la máquina de café Necta Opera"><i class="ti ti-brand-whatsapp"></i></a>
          </div>
        </div>
      </div>""")
    maqs = "\n".join(maqs)
    marcas = "Hibou, AMS, Jofemar, IMP, Vendo y Necta" if s.get("cafe") else "Hibou, AMS, Jofemar, IMP y Vendo"

    nota = f'\n    <p class="s-note"><i class="ti ti-file-invoice"></i> <span>{s["nota"]}</span></p>' if s.get("nota") else ""

    preguntas = "\n".join(
        f"""      <details>
        <summary>{e(q)} <i class="ti ti-plus" aria-hidden="true"></i></summary>
        <p>{a}</p>
      </details>""" for q, a in PREGUNTAS)

    otros = "\n".join(
        f'      <a href="/sectores/{o["slug"]}/"><i class="ti {o["icono"]}"></i> {e(o["nombre"])}</a>'
        for o in publicados if o["slug"] != s["slug"])

    m = s["msg"]
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(s['desc'])}" />
  <link rel="canonical" href="{url}" />
  <meta name="theme-color" content="#0D2472" />
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon.png" />
  <link rel="apple-touch-icon" href="/img/apple-touch-icon.png" />

  <!-- Vista previa al compartir (WhatsApp, Facebook, LinkedIn) -->
  <meta property="og:type" content="website" />
  <meta property="og:locale" content="es_MX" />
  <meta property="og:site_name" content="Vending Solutions México" />
  <meta property="og:title" content="{e(s['h1'])} — Vending Solutions México" />
  <meta property="og:description" content="{e(s['desc'])}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{SITIO}/img/og/{s['slug']}.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />

  <!-- Datos para Google: servicio por sector y ruta de navegación -->
  <script type="application/ld+json">
{ld_txt}
  </script>

{GA_HEAD}  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/sectores.css" />
  <link rel="stylesheet" href="/css/animaciones.css" />
  <script src="/js/animaciones.js" defer></script>
  <script src="/js/novedad.js" defer></script>
</head>
<body>

{nav()}

<header class="s-hero">
  <div class="s-hero-inner">
    <div>
      <nav class="crumbs" aria-label="Ruta de navegación">
        <ol><li><a href="/">Inicio</a></li><li><a href="/#sectores">Sectores</a></li><li aria-current="page">{e(nombre)}</li></ol>
      </nav>
      <div class="s-badge"><i class="ti ti-map-pin"></i> CDMX y Estado de México</div>
      <h1>{e(s['h1'])}</h1>
      <p class="lead">{e(s['intro'])}</p>
      <div class="s-btns">
        <a href="#contacto" class="btn-yellow">Cotizar gratis</a>
        <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
      </div>
      <div class="s-trust">
        <span><i class="ti ti-check"></i> Comodato sin inversión</span>
        <span><i class="ti ti-check"></i> Renta y venta con factura</span>
        <span><i class="ti ti-check"></i> Instalación en menos de 48 h hábiles</span>
      </div>
    </div>
    <div class="s-photo">
      <img src="/img/sectores/{s['foto']}" alt="{e(nombre)}" width="600" height="400" />
    </div>
  </div>
</header>

<main>
<section class="section">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">{e(nombre.upper())}</p>
      <h2 class="section-title">¿Por qué una máquina vending en tu espacio?</h2>
    </div>
    <div class="reasons">
{razones}
    </div>{nota}
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">MÁQUINAS RECOMENDADAS</p>
      <h2 class="section-title">Los equipos que mejor funcionan aquí</h2>
      <p class="section-desc">Equipos nuevos de {marcas}. Te ayudamos a elegir el modelo según tu espacio y tu gente.</p>
    </div>
    <div class="machines">
{maqs}
    </div>
    <p class="more-link"><a href="/#maquinas">Ver el catálogo completo</a></p>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">MODALIDADES</p>
      <h2 class="section-title">Elige cómo quieres tu máquina</h2>
    </div>
    <div class="modes">
      <div class="mode featured">
        <i class="ti ti-gift mode-icon"></i>
        <h3>Comodato</h3>
        <p class="sub">Sin inversión</p>
        <p>Instalamos la máquina sin costo; nosotros la surtimos y le damos mantenimiento. Tú solo aportas el espacio. Sin contrato forzoso.</p>
        <a href="{wa('Hola, me interesa una máquina vending en comodato para ' + nombre.lower())}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
      <div class="mode">
        <i class="ti ti-calendar-repeat mode-icon"></i>
        <h3>Renta</h3>
        <p class="sub">Pago mensual fijo</p>
        <p>Rentas el equipo y tu empresa lo opera: lo surtes y decides qué productos ofrecer y a qué precio. Sin contrato forzoso.</p>
        <a href="{wa('Hola, quiero cotizar la renta de una máquina vending para ' + nombre.lower())}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
      <div class="mode">
        <i class="ti ti-shopping-bag mode-icon"></i>
        <h3>Venta</h3>
        <p class="sub">Equipo propio</p>
        <p>Compras la máquina nueva. Si lo necesitas, te damos el mantenimiento y el surtido con costo aparte.</p>
        <a href="{wa('Hola, quiero cotizar la compra de una máquina vending para ' + nombre.lower())}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
    </div>
    <p class="modes-note">En las tres: instalación en menos de 48 horas hábiles y factura CFDI. <a href="/guias/comodato-renta-o-compra/">¿Cuál te conviene? Lee la guía</a></p>
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">CÓMO FUNCIONA</p>
      <h2 class="section-title">Instalado en 4 pasos</h2>
    </div>
    <div class="steps">
      <div class="step"><div class="step-num">1</div><h3>Nos contactas</h3><p>Cuéntanos el tamaño de tu espacio y cuántas personas lo usan.</p></div>
      <div class="step"><div class="step-num">2</div><h3>Cotización</h3><p>Propuesta personalizada sin compromiso en menos de 24 hrs.</p></div>
      <div class="step"><div class="step-num">3</div><h3>Instalación</h3><p>Instalamos la máquina en menos de 48 horas hábiles; en comodato, también la surtimos.</p></div>
      <div class="step"><div class="step-num">4</div><h3>¡Listo!</h3><p>Tu gente disfruta los productos. En comodato, nosotros gestionamos todo.</p></div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <p class="clients-line"><strong>Más de 50 clientes en CDMX</strong> ya tienen nuestras máquinas, entre ellos El Palacio de Hierro, WolfSellers y el Club de Golf La Hacienda. <a href="/#clientes">Conoce a nuestros clientes</a></p>
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">PREGUNTAS FRECUENTES</p>
      <h2 class="section-title">Lo que más nos preguntan</h2>
    </div>
    <div class="faq">
{preguntas}
    </div>
    <p class="more-link"><a href="/#faq">Ver todas las preguntas</a></p>
  </div>
</section>

{bloque_contacto("Cotiza tu máquina vending para " + nombre.lower(), "sector: " + nombre, "sector", nombre, m)}

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">OTROS SECTORES</p>
      <h2 class="section-title">También atendemos</h2>
    </div>
    <div class="others">
{otros}
    </div>
  </div>
</section>

<div class="cta">
  <h2>¿Listo para tener tu máquina vending?</h2>
  <p>En comodato: instalación gratuita en menos de 48 horas hábiles, sin contrato forzoso y sin inversión.</p>
  <div class="s-btns">
    <a href="#contacto" class="btn-yellow">Solicitar cotización gratis</a>
    <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
  </div>
</div>
</main>

{footer(publicados)}

<a href="{wa(m)}" target="_blank" rel="noopener" class="wa-float" aria-label="Escribir por WhatsApp"><i class="ti ti-brand-whatsapp"></i></a>

{SCRIPT}

</body>
</html>
"""


# ---------------------------------------------------------------- página de máquinas de café
# Solo datos confirmados por Álvaro (2026-12-20) y de la ficha oficial de Necta: no agregar precios ni cifras.
CAFE = dict(
    slug="maquinas-de-cafe",
    title="Máquinas de café para oficina en comodato, CDMX",
    h1="Máquinas de café para oficina en CDMX y Estado de México",
    desc="Máquina de café Necta Opera para oficinas, fábricas, clínicas y hoteles en CDMX y Estado de México. Café de grano molido al momento. Comodato, renta o venta.",
    intro="La Necta Opera prepara café de grano molido al momento y otras bebidas calientes en una sola máquina. En comodato te la instalamos sin costo y nosotros la surtimos y le damos mantenimiento; también la puedes rentar o comprar nueva.",
    bebidas=["Espresso", "Americano", "Capuchino", "Latte", "Chocolate", "Té"],
    razones=[
        ("ti-coffee", "Café de grano, recién molido", "Muele el grano para cada taza: espresso, americano, capuchino y latte con sabor de cafetería, sin salir de tu edificio."),
        ("ti-clock-24", "Lista a cualquier hora", "Tu equipo y tus visitas se sirven solos, sin preparar café a mano ni lavar jarras."),
        ("ti-gift", "Sin costo en comodato", "La instalamos sin costo; nosotros la surtimos y le damos mantenimiento. Tu empresa solo aporta el espacio."),
        ("ti-adjustments", "20 bebidas a un botón", "Teclado con 20 selecciones directas, pantalla y sensor que detecta el vaso antes de servir."),
    ],
    ficha=[
        ("Marca", "Necta, marca italiana del grupo Evoca"),
        ("Bebidas", "Espresso, americano, capuchino, latte, chocolate y té"),
        ("Café", "De grano, molido al momento para cada taza"),
        ("Selecciones", "20 directas, con teclado iluminado y pantalla"),
        ("Medidas", "1.83 m de alto, 60 cm de ancho y 74 cm de fondo"),
        ("Modalidades", "Comodato, renta o venta de equipo nuevo"),
    ],
    sectores=["corporativos", "fabricas", "clinicas-y-hospitales", "hoteles", "agencias-automotrices"],
    preguntas=[
        ("¿Qué bebidas prepara la máquina de café?",
         "La Necta Opera prepara <strong>espresso, americano, capuchino, latte, chocolate y té</strong>. El café es de grano y se muele al momento para cada taza."),
        ("¿Qué espacio necesita?",
         "Mide <strong>1.83 m de alto, 60 cm de ancho y 74 cm de fondo</strong>. Antes de instalarla revisamos contigo el lugar y la conexión eléctrica."),
    ],
    msg="Hola, me interesa la máquina de café Necta Opera para mi empresa",
)


def pagina_cafe(publicados) -> str:
    c = CAFE
    url = f"{SITIO}/{c['slug']}/"
    title = f"{c['title']} | Vending Solutions México"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Service",
                "name": c["h1"],
                "serviceType": "Máquinas de café para oficina",
                "description": c["desc"],
                "url": url,
                "areaServed": ["Ciudad de México", "Estado de México"],
                "provider": {"@type": "LocalBusiness", "name": "Vending Solutions México", "url": f"{SITIO}/"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITIO}/"},
                    {"@type": "ListItem", "position": 2, "name": "Máquinas de café", "item": url},
                ],
            },
        ],
    }
    ld_txt = "\n".join("  " + l for l in json.dumps(ld, ensure_ascii=False, indent=2).split("\n"))
    m = c["msg"]
    bebidas = "".join(f"<li>{e(b)}</li>" for b in c["bebidas"])
    razones = "\n".join(
        f"""      <div class="reason">
        <div class="reason-icon"><i class="ti {ic}"></i></div>
        <h3>{e(t)}</h3>
        <p>{e(p)}</p>
      </div>""" for ic, t, p in c["razones"])
    ficha = "\n".join(f"        <div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in c["ficha"])
    por_slug = {x["slug"]: x for x in publicados}
    donde = "\n".join(
        f'      <a href="/sectores/{x["slug"]}/"><i class="ti {x["icono"]}"></i> {e(x["nombre"])}</a>'
        for x in (por_slug[k] for k in c["sectores"] if k in por_slug))
    preguntas = "\n".join(
        f"""      <details>
        <summary>{e(q)} <i class="ti ti-plus" aria-hidden="true"></i></summary>
        <p>{a}</p>
      </details>""" for q, a in c["preguntas"] + PREGUNTAS)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(c['desc'])}" />
  <link rel="canonical" href="{url}" />
  <meta name="theme-color" content="#0D2472" />
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon.png" />
  <link rel="apple-touch-icon" href="/img/apple-touch-icon.png" />

  <!-- Vista previa al compartir (WhatsApp, Facebook, LinkedIn) -->
  <meta property="og:type" content="website" />
  <meta property="og:locale" content="es_MX" />
  <meta property="og:site_name" content="Vending Solutions México" />
  <meta property="og:title" content="{e(c['h1'])} — Vending Solutions México" />
  <meta property="og:description" content="{e(c['desc'])}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{SITIO}/img/og/{c['slug']}.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />

  <!-- Datos para Google: servicio y ruta de navegación -->
  <script type="application/ld+json">
{ld_txt}
  </script>

{GA_HEAD}  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/sectores.css" />
  <link rel="stylesheet" href="/css/animaciones.css" />
  <script src="/js/animaciones.js" defer></script>
</head>
<body>

{nav()}

<header class="s-hero">
  <div class="s-hero-inner">
    <div>
      <nav class="crumbs" aria-label="Ruta de navegación">
        <ol><li><a href="/">Inicio</a></li><li><a href="/#maquinas">Máquinas</a></li><li aria-current="page">Máquinas de café</li></ol>
      </nav>
      <div class="s-badge"><i class="ti ti-coffee"></i> Nuevo · CDMX y Estado de México</div>
      <h1>{e(c['h1'])}</h1>
      <p class="lead">{e(c['intro'])}</p>
      <ul class="cafe-bebidas" aria-label="Bebidas que prepara">{bebidas}</ul>
      <div class="s-btns">
        <a href="#contacto" class="btn-yellow">Cotizar gratis</a>
        <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
      </div>
      <div class="s-trust">
        <span><i class="ti ti-check"></i> Comodato sin inversión</span>
        <span><i class="ti ti-check"></i> Renta y venta con factura</span>
        <span><i class="ti ti-check"></i> Instalación en menos de 48 h hábiles</span>
      </div>
    </div>
    <div class="s-photo s-cafe">
      <img src="/img/necta-opera.webp" alt="Máquina de café Necta Opera" width="358" height="1032" />
      <span class="m-brand">NECTA</span><span class="m-new">NUEVA</span>
    </div>
  </div>
</header>

<main>
<section class="section">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">CAFÉ EN TU EMPRESA</p>
      <h2 class="section-title">¿Por qué una máquina de café?</h2>
    </div>
    <div class="reasons">
{razones}
    </div>
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">LA MÁQUINA</p>
      <h2 class="section-title">Necta Opera</h2>
      <p class="section-desc">Equipo nuevo de la marca italiana Necta. Te ayudamos a ver si es la adecuada para tu espacio y tu gente.</p>
    </div>
    <div class="cafe-ficha">
      <div class="cafe-ficha-foto"><img src="/img/necta-opera.webp" alt="Necta Opera de frente" width="358" height="1032" loading="lazy" /></div>
      <dl>
{ficha}
      </dl>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">MODALIDADES</p>
      <h2 class="section-title">Elige cómo quieres tu máquina de café</h2>
    </div>
    <div class="modes">
      <div class="mode featured">
        <i class="ti ti-gift mode-icon"></i>
        <h3>Comodato</h3>
        <p class="sub">Sin inversión</p>
        <p>Instalamos la máquina sin costo; nosotros la surtimos y le damos mantenimiento. Tú solo aportas el espacio. Sin contrato forzoso.</p>
        <a href="{wa('Hola, me interesa la máquina de café Necta Opera en comodato')}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
      <div class="mode">
        <i class="ti ti-calendar-repeat mode-icon"></i>
        <h3>Renta</h3>
        <p class="sub">Pago mensual fijo</p>
        <p>Rentas el equipo y tu empresa lo opera: lo surtes y decides qué bebidas ofrecer y a qué precio. Sin contrato forzoso.</p>
        <a href="{wa('Hola, quiero cotizar la renta de la máquina de café Necta Opera')}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
      <div class="mode">
        <i class="ti ti-shopping-bag mode-icon"></i>
        <h3>Venta</h3>
        <p class="sub">Equipo propio</p>
        <p>Compras la máquina nueva. Si lo necesitas, te damos el mantenimiento y el surtido con costo aparte.</p>
        <a href="{wa('Hola, quiero cotizar la compra de la máquina de café Necta Opera')}" target="_blank" rel="noopener" class="mode-wa"><i class="ti ti-brand-whatsapp"></i> Preguntar por WhatsApp</a>
      </div>
    </div>
    <p class="modes-note">En las tres: instalación en menos de 48 horas hábiles y factura CFDI. <a href="/guias/comodato-renta-o-compra/">¿Cuál te conviene? Lee la guía</a></p>
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">DÓNDE FUNCIONA</p>
      <h2 class="section-title">Café para oficinas, plantas y salas de espera</h2>
      <p class="section-desc">Mira cómo funciona en tu tipo de negocio.</p>
    </div>
    <div class="others">
{donde}
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <p class="clients-line"><strong>Más de 50 clientes en CDMX</strong> ya tienen nuestras máquinas, entre ellos El Palacio de Hierro, WolfSellers y el Club de Golf La Hacienda. <a href="/#clientes">Conoce a nuestros clientes</a></p>
  </div>
</section>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">PREGUNTAS FRECUENTES</p>
      <h2 class="section-title">Lo que más nos preguntan</h2>
    </div>
    <div class="faq">
{preguntas}
    </div>
    <p class="more-link"><a href="/#faq">Ver todas las preguntas</a></p>
  </div>
</section>

{bloque_contacto("Cotiza tu máquina de café", "máquina de café Necta Opera", "sector", "Máquina de café", m)}

<div class="cta">
  <h2>¿Listo para tener café de grano en tu empresa?</h2>
  <p>En comodato: instalación gratuita en menos de 48 horas hábiles, sin contrato forzoso y sin inversión.</p>
  <div class="s-btns">
    <a href="#contacto" class="btn-yellow">Solicitar cotización gratis</a>
    <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
  </div>
</div>
</main>

{footer(publicados)}

<a href="{wa(m)}" target="_blank" rel="noopener" class="wa-float" aria-label="Escribir por WhatsApp"><i class="ti ti-brand-whatsapp"></i></a>

{SCRIPT}

</body>
</html>
"""


def cabeza(title, desc, url, og_titulo, og_img, ld) -> str:
    ld_txt = "\n".join("  " + l for l in json.dumps(ld, ensure_ascii=False, indent=2).split("\n"))
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}" />
  <link rel="canonical" href="{url}" />
  <meta name="theme-color" content="#0D2472" />
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon.png" />
  <link rel="apple-touch-icon" href="/img/apple-touch-icon.png" />

  <!-- Vista previa al compartir (WhatsApp, Facebook, LinkedIn) -->
  <meta property="og:type" content="article" />
  <meta property="og:locale" content="es_MX" />
  <meta property="og:site_name" content="Vending Solutions México" />
  <meta property="og:title" content="{e(og_titulo)}" />
  <meta property="og:description" content="{e(desc)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{og_img}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />

  <!-- Datos para Google -->
  <script type="application/ld+json">
{ld_txt}
  </script>

{GA_HEAD}  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/sectores.css" />
  <link rel="stylesheet" href="/css/animaciones.css" />
  <script src="/js/animaciones.js" defer></script>
</head>"""


def cola(publicados, m) -> str:
    return f"""<div class="cta">
  <h2>¿Listo para tener tu máquina vending?</h2>
  <p>En comodato: instalación gratuita en menos de 48 horas hábiles, sin contrato forzoso y sin inversión.</p>
  <div class="s-btns">
    <a href="#contacto" class="btn-yellow">Solicitar cotización gratis</a>
    <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
  </div>
</div>
</main>

{footer(publicados)}

<a href="{wa(m)}" target="_blank" rel="noopener" class="wa-float" aria-label="Escribir por WhatsApp"><i class="ti ti-brand-whatsapp"></i></a>

{SCRIPT}

</body>
</html>
"""


def tarjeta_guia(g, h="h3") -> str:
    return f"""      <a class="guide-card" href="/guias/{g['slug']}/">
        <div class="reason-icon"><i class="ti {g['icono']}"></i></div>
        <{h}>{e(g['h1'])}</{h}>
        <p>{e(g['desc'])}</p>
        <span class="guide-more">Leer la guía <i class="ti ti-arrow-right"></i></span>
      </a>"""


def pagina_guia(g, publicados) -> str:
    url = f"{SITIO}/guias/{g['slug']}/"
    cuerpo = (FUENTES / "guias" / f"{g['slug']}.html").read_text(encoding="utf-8").strip()
    palabras = len(re.sub(r"<[^>]+>", " ", cuerpo).split())
    minutos = max(1, math.ceil(palabras / 200))
    og = f"{SITIO}/img/og/guia-{g['slug']}.jpg"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": g["h1"],
                "description": g["desc"],
                "url": url,
                "mainEntityOfPage": url,
                "image": og,
                "inLanguage": "es-MX",
                "datePublished": FECHA,
                "dateModified": FECHA,
                "author": {"@type": "Organization", "name": "Vending Solutions México", "url": f"{SITIO}/"},
                "publisher": {"@type": "Organization", "name": "Vending Solutions México", "url": f"{SITIO}/",
                              "logo": {"@type": "ImageObject", "url": f"{SITIO}/img/logo.png"}},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITIO}/"},
                    {"@type": "ListItem", "position": 2, "name": "Guías", "item": f"{SITIO}/guias/"},
                    {"@type": "ListItem", "position": 3, "name": g["corto"], "item": url},
                ],
            },
        ],
    }
    otras = "\n".join(tarjeta_guia(o) for o in GUIAS if o["slug"] != g["slug"])
    m = g["msg"]
    return cabeza(f"{g['title']} | Vending Solutions México", g["desc"], url, g["og_titulo"], og, ld) + f"""
<body>

{nav()}

<header class="g-hero">
  <div class="g-hero-inner">
    <nav class="crumbs" aria-label="Ruta de navegación">
      <ol><li><a href="/">Inicio</a></li><li><a href="/guias/">Guías</a></li><li aria-current="page">{e(g['corto'])}</li></ol>
    </nav>
    <div class="s-badge"><i class="ti ti-book"></i> GUÍA</div>
    <h1>{e(g['h1'])}</h1>
    <p class="g-meta"><span><i class="ti ti-refresh"></i> Actualizada el {FECHA_LARGA}</span><span><i class="ti ti-clock-24"></i> {minutos} min de lectura</span></p>
  </div>
</header>

<main>
<div class="g-wrap">
  <article class="g-body">
{cuerpo}
  </article>
  <div class="g-cta-box">
    <div>
      <p class="t">¿No sabes qué modalidad te conviene?</p>
      <p class="s">Responde tres preguntas y te decimos cuál elegir.</p>
    </div>
    <div class="s-btns">
      <a href="/#cuestionario" class="btn-yellow"><i class="ti ti-help-circle"></i> Responder</a>
      <a href="{wa(m)}" target="_blank" rel="noopener" class="btn-wa"><i class="ti ti-brand-whatsapp"></i> WhatsApp</a>
    </div>
  </div>
</div>

<section class="section section-alt">
  <div class="container">
    <div class="section-head">
      <p class="eyebrow">MÁS GUÍAS</p>
      <h2 class="section-title">Sigue leyendo</h2>
    </div>
    <div class="guides two">
{otras}
    </div>
  </div>
</section>

{bloque_contacto("Cotiza tu máquina vending", "guía: " + g["corto"], "guia", g["corto"], m)}

""" + cola(publicados, m)


def pagina_guias(publicados) -> str:
    url = f"{SITIO}/guias/"
    desc = "Guías para elegir y operar una máquina vending en tu empresa: comodato, renta o compra, cómo funciona el comodato y qué se puede vender en escuelas."
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITIO}/"},
            {"@type": "ListItem", "position": 2, "name": "Guías", "item": url},
        ],
    }
    tarjetas = "\n".join(tarjeta_guia(g, "h2") for g in GUIAS)
    m = "Hola, me interesa una máquina vending"
    return cabeza("Guías sobre máquinas vending | Vending Solutions México", desc, url,
                  "Guías para elegir tu máquina vending", f"{SITIO}/img/og/guias.jpg", ld) + f"""
<body>

{nav()}

<header class="g-hero">
  <div class="g-hero-inner">
    <nav class="crumbs" aria-label="Ruta de navegación">
      <ol><li><a href="/">Inicio</a></li><li aria-current="page">Guías</li></ol>
    </nav>
    <div class="s-badge"><i class="ti ti-book"></i> GUÍAS</div>
    <h1>Guías para elegir tu máquina vending</h1>
    <p class="lead">Lo que conviene saber antes de poner una máquina en tu empresa: cómo funciona cada modalidad, qué pone cada parte y qué reglas aplican.</p>
  </div>
</header>

<main>
<section class="section">
  <div class="container">
    <div class="guides">
{tarjetas}
    </div>
  </div>
</section>

{bloque_contacto("Cotiza tu máquina vending", "guías", "guia", "Lista de guías", m)}

""" + cola(publicados, m)


# ---------------------------------------------------------------- imágenes para compartir (1200 × 630)
OG_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { width: 1200px; height: 630px; overflow: hidden; font-family: 'Inter', sans-serif; background: white; }
.w { display: grid; grid-template-columns: 650px 550px; height: 630px; }
.l { padding: 50px 40px 70px 64px; display: flex; flex-direction: column; }
.logo { height: 92px; width: auto; align-self: flex-start; }
.txt { margin-top: auto; }
.eb { font-size: 21px; font-weight: 800; letter-spacing: 3px; color: #1D4ED8; margin-bottom: 14px; }
h1 { font-size: 56px; font-weight: 800; line-height: 1.08; color: #0D2472; letter-spacing: -1px; }
h1.largo { font-size: 46px; }
.sub { margin-top: 22px; font-size: 22px; font-weight: 600; color: #475569; }
.r { background: linear-gradient(135deg, #0D2472 0%, #1D4ED8 100%); display: flex; align-items: center; justify-content: center; }
.foto { width: 460px; height: 320px; border-radius: 20px; object-fit: cover; box-shadow: 0 24px 60px rgba(0,0,0,0.35); }
.foto.contain { width: 400px; height: 440px; object-fit: contain; background: white; padding: 22px; }
.bar { position: absolute; left: 0; right: 0; bottom: 0; height: 30px; background: #1D4ED8; }
.bar span { position: absolute; left: 64px; top: 4px; font-size: 15px; font-weight: 700; color: white; letter-spacing: 1px; }
"""


def og_html(eyebrow, titulo, foto, ajuste, sub) -> str:
    raiz = RAIZ.as_uri()
    largo = ' class="largo"' if len(titulo) > 34 else ""
    clase = "foto contain" if ajuste == "contain" else "foto"
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@600;800&display=swap" rel="stylesheet">
<style>{OG_CSS}</style></head><body>
<div class="w">
  <div class="l">
    <img class="logo" src="{raiz}/img/logo.png" alt="">
    <div class="txt">
      <p class="eb">{e(eyebrow)}</p>
      <h1{largo}>{e(titulo)}</h1>
      <p class="sub">{e(sub)}</p>
    </div>
  </div>
  <div class="r"><img class="{clase}" src="{raiz}/img/{foto}" alt=""></div>
</div>
<div class="bar"><span>VENDINGSOLUTIONS.MX</span></div>
</body></html>"""


def imagenes_og(publicados):
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not Path(chrome).exists():
        sys.exit("No encontré Google Chrome; sin él no puedo dibujar las imágenes.")
    sub = "Comodato sin inversión · Renta · Venta"
    piezas = [(s["slug"], "MÁQUINAS VENDING PARA", s["nombre"], f"sectores/{s['foto']}", "cover", sub) for s in publicados]
    piezas += [(f"guia-{g['slug']}", "GUÍA", g["og_titulo"], g["og_foto"], g["og_ajuste"], "CDMX y Estado de México") for g in GUIAS]
    piezas.append((CAFE["slug"], "NUEVO · MÁQUINA DE CAFÉ", "Café de grano para tu oficina", "necta-opera.webp", "contain", "Necta Opera · Comodato, renta o venta"))
    piezas.append(("guias", "GUÍAS", "Para elegir tu máquina vending", "jofemar-vision-plus.webp", "contain", "Comodato, renta, compra y escuelas"))
    destino = RAIZ / "img" / "og"
    destino.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for nombre, eb, titulo, foto, ajuste, sub_txt in piezas:
            pagina_og = tmp / f"{nombre}.html"
            pagina_og.write_text(og_html(eb, titulo, foto, ajuste, sub_txt), encoding="utf-8")
            png = tmp / f"{nombre}.png"
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp / 'perfil'}",
                            "--window-size=1200,630", "--virtual-time-budget=6000", f"--screenshot={png}", pagina_og.as_uri()],
                           check=True, capture_output=True)
            jpg = destino / f"{nombre}.jpg"
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", str(png), "--out", str(jpg)],
                           check=True, capture_output=True)
            print("ok", jpg.relative_to(RAIZ))


# ---------------------------------------------------------------- mapa del sitio
def mapa_del_sitio(publicados) -> str:
    urls = [("/", FECHA, "weekly", "1.0")]
    urls.append((f"/{CAFE['slug']}/", FECHA_CAFE, "monthly", "0.9"))
    urls += [(f"/sectores/{s['slug']}/", FECHA, "monthly", "0.8") for s in publicados]
    urls.append(("/guias/", FECHA, "monthly", "0.7"))
    urls += [(f"/guias/{g['slug']}/", FECHA, "monthly", "0.7") for g in GUIAS]
    urls.append(("/aviso-de-privacidad.html", FECHA_AVISO, "yearly", "0.3"))
    filas = "\n".join(f"""  <url>
    <loc>{SITIO}{u}</loc>
    <lastmod>{f}</lastmod>
    <changefreq>{c}</changefreq>
    <priority>{p}</priority>
  </url>""" for u, f, c, p in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{filas}
</urlset>
"""


def main():
    publicados = [s for s in SECTORES if s["publicar"]]
    (RAIZ / "css").mkdir(exist_ok=True)
    (RAIZ / "css" / "sectores.css").write_text(CSS_BASE + CSS_GUIAS + iconos_desde_index() + CSS_RESPONSIVE + CSS_GUIAS_RESPONSIVE + CSS_CAFE, encoding="utf-8")
    for s in publicados:
        d = RAIZ / "sectores" / s["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina(s, publicados), encoding="utf-8")
        print("ok", f"sectores/{s['slug']}/index.html")
    d = RAIZ / CAFE["slug"]
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(pagina_cafe(publicados), encoding="utf-8")
    print("ok", f"{CAFE['slug']}/index.html")
    (RAIZ / "guias").mkdir(exist_ok=True)
    (RAIZ / "guias" / "index.html").write_text(pagina_guias(publicados), encoding="utf-8")
    print("ok guias/index.html")
    for g in GUIAS:
        d = RAIZ / "guias" / g["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_guia(g, publicados), encoding="utf-8")
        print("ok", f"guias/{g['slug']}/index.html")
    (RAIZ / "sitemap.xml").write_text(mapa_del_sitio(publicados), encoding="utf-8")
    print("ok sitemap.xml")
    if "--og" in sys.argv:
        imagenes_og(publicados)


if __name__ == "__main__":
    main()
