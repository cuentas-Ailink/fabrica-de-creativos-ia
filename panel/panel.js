// Panel de la fábrica. Sin librerías: una página que pinta el estado que da /api/estado y llama a /api/… para cada acción.
// Toda acción que cambia algo lleva la cabecera X-Fabrica (el servidor rechaza las que no la traen).
"use strict";

const app = document.getElementById("app");
let E = null;                 // el estado que da el servidor
let vista = "puesta";         // «puesta» o «clientes»
let abierto = null;           // el paso abierto de la puesta en marcha
let modoClaude = null;        // la opción de Claude elegida antes de guardarla
let fotosNuevas = [];         // fotos elegidas en el alta de cliente: {nombre, datos, alt, url}
let logoNuevo = null;
let clienteLote = null;       // el cliente elegido en el paso del lote
const tareas = {};            // zona → {id, estado, lineas}

const ICO = {
  ok: '<svg class="ico ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.7 2.7L16.5 9.5"/></svg>',
  mal: '<svg class="ico mal" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.01"/></svg>',
  opc: '<svg class="ico opc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M8 12h8"/></svg>',
  flecha: '<svg class="flecha" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>',
  app: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="14" rx="3"/><path d="M8 21h8M7.5 9.5h9M7.5 13h6"/></svg>',
  llave: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l2 2M14 9l2 2"/></svg>',
};

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// La oferta viene en Markdown sencillo (cliente.md): negritas y una línea por punto.
const textoOferta = (s) => esc(s).split("\n").map((l) => l.replace(/^\s*[-*]\s+/, "").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")).filter((l) => l.trim()).join("<br>");

async function api(ruta, datos) {
  const opciones = datos === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json", "X-Fabrica": "1" }, body: JSON.stringify(datos),
  };
  const r = await fetch(ruta, opciones);
  let j = {};
  try { j = await r.json(); } catch (e) { /* vacío */ }
  if (!r.ok) throw new Error(j.error || "Algo ha fallado. Vuelve a probar.");
  return j;
}

async function cargar() {
  E = await api("/api/estado");
  document.getElementById("carpeta").textContent = E.carpeta.replace(/^\/Users\/[^/]+/, "~");
  if (abierto === null) abierto = primerPendiente();
  pintar();
}

function propios() { return E.clientes.filter((c) => !c.ejemplo); }

function primerPendiente() {
  const p = E.pasos, o = E.ordenador;
  if (!o.navegador.ok || !o.python.ok) return "ordenador";
  if (!p.claude) return "claude";
  if (!p.cliente) return "cliente";
  if (!p.lote) return "lote";
  return null;
}

// ─── Pintar ─────────────────────────────────────────────────────────────────────────────────────

function pintar() {
  document.querySelectorAll(".pestanas button").forEach((b) => b.setAttribute("aria-current", b.dataset.vista === vista ? "page" : "false"));
  app.innerHTML = vista === "puesta" ? vistaPuesta() : vistaClientes();
  for (const zona of Object.keys(tareas)) pintarTarea(zona);
}

function paso(id, numero, titulo, sub, estado, cuerpo) {
  const clase = estado === "ok" ? "hecho" : estado === "toca" ? "toca" : "";
  const pastilla = { ok: '<span class="pastilla ok">Hecho</span>', toca: '<span class="pastilla toca">Te toca</span>',
    opc: '<span class="pastilla gris">Opcional</span>', luego: '<span class="pastilla gris">Después</span>' }[estado] || "";
  return `<details class="paso ${clase}" data-paso="${id}" ${abierto === id ? "open" : ""}>
    <summary><span class="num">${estado === "ok" ? "✓" : numero}</span><span class="titulo"><h2>${titulo}</h2><small>${sub}</small></span>${pastilla}${ICO.flecha}</summary>
    <div class="cuerpo">${cuerpo}</div></details>`;
}

function vistaPuesta() {
  const p = E.pasos, o = E.ordenador, c = E.conexiones;
  const ordenadorOk = o.python.ok && o.navegador.ok;
  const st = (hecho, previo) => (hecho ? "ok" : previo ? "toca" : "luego");
  return `<p class="etiqueta">Puesta en marcha</p>
    <h1>Vamos a dejar tu fábrica lista</h1>
    <p class="entradilla">Cada semana prepara de 20 a 30 anuncios por cliente, con sus textos, listos para subir a Meta. Son 4 pasos y 2 opcionales. Cada uno dice si ya está hecho.</p>
    <div class="pasos">
      ${paso("ordenador", 1, "Tu ordenador", "Lo que necesita para hacer las piezas. Lo que falte, lo instala la fábrica.", ordenadorOk ? "ok" : "toca", pasoOrdenador())}
      ${paso("claude", 2, "Claude", "Quién escribe los ángulos y los textos: la app de Claude o tu clave.", st(p.claude, ordenadorOk), pasoClaude())}
      ${paso("cliente", 3, "Tu primer cliente", "Su negocio, sus precios, su marca y sus fotos.", st(p.cliente, p.claude), pasoCliente())}
      ${paso("lote", 4, "El primer lote", "Escribe los textos, hace las piezas y las revisa. No publica nada.", st(p.lote, p.cliente), pasoLote())}
      ${paso("meta", 5, "Meta Ads", "Para que los resultados de los anuncios se bajen solos.", c.meta.conectado ? "ok" : "opc", pasoMeta())}
      ${paso("noche", 6, "Cada semana, sola", "Los lotes de todos tus clientes, de noche, sin que estés.", p.noche ? "ok" : "opc", pasoNoche())}
    </div>
    <p class="pie">¿Lo dejas a medias? Cierra esta ventana. Para volver, doble clic en «Abrir fábrica» dentro de la carpeta: sigue donde lo dejaste.</p>`;
}

function fila(ok, titulo, detalle, boton, opcional) {
  return `<div class="fila">${ok ? ICO.ok : opcional ? ICO.opc : ICO.mal}<div class="que">${titulo}<small>${detalle}</small></div>${boton || ""}</div>`;
}

function pasoOrdenador() {
  const o = E.ordenador;
  const mac = o.sistema === "Darwin";
  return `<div class="filas">
      ${fila(o.python.ok, "Python", o.python.ok ? `${esc(o.python.texto)}: listo.` : `${esc(o.python.texto)}: hace falta 3.9 o superior.`)}
      ${fila(o.navegador.ok, "Navegador para hacer las piezas", o.navegador.ok ? `${esc(o.navegador.texto)}.` : "Este ordenador no tiene Chrome, Edge ni Brave. La fábrica instala su propio Chrome sin ventanas (unos 90 MB, solo dentro de esta carpeta).",
        o.navegador.ok ? "" : `<button class="btn" data-accion="instalar-navegador">Instalar</button>`)}
      ${fila(o.internet.ok, "Letras de cada marca", o.internet.ok ? "Se bajan solas de Google Fonts la primera vez." : "Sin conexión con Google Fonts: las piezas usarán una letra de respaldo hasta que haya internet.")}
      ${fila(o.recortador.ok, "Recortador de fotos", o.recortador.ok ? "Instalado: quita el fondo de un producto, gratis y en este ordenador." :
        `Opcional, para los anuncios de producto recortado. Gratis y en este ordenador (la primera vez baja ~1 GB).${mac ? " También vale Vista Previa → «Eliminar fondo»." : ""}`,
        o.recortador.ok ? "" : `<button class="btn claro" data-accion="instalar-recortador">Instalar</button>`, true)}
    </div>
    <div data-tarea="ordenador"></div>`;
}

function pasoClaude() {
  const c = E.conexiones.claude;
  const modo = modoClaude || c.modo;
  let guardado = "";
  if (c.modo === "clave") guardado = `<div class="guardada">${ICO.ok}<div class="que" style="flex:1">Clave de Claude guardada · termina en …${esc(c.termina)}<br><small class="sec">Modelo: ${esc(c.modelo)}. El panel escribe los lotes con un botón.</small></div><button class="enlace sec" data-accion="claude-quitar">Quitar</button></div>`;
  if (c.modo === "app") guardado = `<div class="guardada">${ICO.ok}<div class="que" style="flex:1">Con la app de Claude<br><small class="sec">Le pides el lote en la app de Claude, en esta carpeta. Sin coste aparte de tu plan.</small></div></div>`;
  return `${guardado}
    <div class="opciones">
      <button class="opcion" data-accion="claude-modo" data-modo="app" aria-pressed="${modo === "app"}"><span class="icono">${ICO.app}</span><span><b>Con la app de Claude <span class="pastilla ok">Sin coste extra</span></b><span>Con tu plan Pro o Max. Abres Claude en esta carpeta y le dices «haz el lote de esta semana». La fábrica hace las piezas y las revisa.</span></span></button>
      <button class="opcion" data-accion="claude-modo" data-modo="clave" aria-pressed="${modo === "clave"}"><span class="icono">${ICO.llave}</span><span><b>Con tu clave de Claude (API)</b><span>El lote se escribe desde este panel con un botón, sin abrir la app. Se paga por uso en la cuenta de la clave: unos céntimos por lote.</span></span></button>
    </div>
    ${modo === "clave" && c.modo !== "clave" ? `
      <ol class="pasos-mano">
        <li>Entra en <a href="https://platform.claude.com/settings/keys" target="_blank" rel="noopener">platform.claude.com → API Keys</a> y pulsa <b>Create Key</b>.</li>
        <li>Añade saldo en <b>Billing</b> (con 5 € hay para muchos lotes).</li>
        <li>Copia la clave (empieza por «sk-ant-») y pégala aquí. Se comprueba al momento.</li>
      </ol>
      <div class="campo"><label for="clave">Clave de Claude</label><input id="clave" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-…"></div>
      <div class="acciones"><button class="btn" data-accion="claude-guardar">Comprobar y guardar</button></div>
      <p class="peque sec" style="margin-top:10px">Se guarda solo en este ordenador (ajustes/conexiones.json, nada más que para tu usuario) y no se vuelve a enseñar entera.</p>` : ""}
    ${modo === "app" && c.modo !== "app" ? `<div class="acciones"><button class="btn" data-accion="claude-app">Usar la app de Claude</button></div>` : ""}
    <div data-tarea="claude"></div>`;
}

function ejemplos() { return E.clientes.filter((c) => c.ejemplo); }

function probarEjemplo() {
  const ej = ejemplos();
  if (!ej.length) return "";
  ej.sort((a, b) => (b.carpeta === "mala-pinta") - (a.carpeta === "mala-pinta"));   // el del vídeo, primero
  const nombres = ej.slice(0, 3).map((c) => esc(c.nombre)).join(", ") + (ej.length > 3 ? "…" : "");
  return `<div class="probar"><div><b>¿Lo pruebas antes con un ejemplo?</b><span class="sec">Trae negocios de ejemplo con sus anuncios ya hechos (${nombres}). Puedes dar de alta el tuyo después.</span></div>
    <button type="button" class="btn claro" data-accion="probar-ejemplo">Probar con un ejemplo</button></div>`;
}

function pasoCliente() {
  const ps = propios();
  const lista = ps.length ? `<div class="filas">${ps.map((c) => fila(c.listo, esc(c.nombre), c.listo ? `${c.fotos.length} fotos · ${c.lotes.length} lotes` : esc(c.errores.join(" · ")))).join("")}</div>
      <p class="sec">Puedes dar de alta todos los que quieras: cada uno va en su carpeta y no se mezclan.</p>` : `<p class="sec">Da de alta el negocio de tu cliente: son unos minutos.</p>`;
  return `${lista}${probarEjemplo()}${formCliente()}<div data-tarea="cliente"></div>`;
}

function formCliente() {
  const L = E.letras;
  const perfiles = E.perfiles.map((p) => `<option value="${p}" ${p === "generico" ? "selected" : ""}>${{ "academia": "Academia o formación", "estudio-deporte": "Estudio de deporte o bienestar", "generico": "Otro tipo de negocio", "restaurante-cafeteria": "Restaurante, bar o cafetería", "servicios-locales": "Servicios locales (taller, peluquería, gestoría…)", "tienda-online": "Tienda" }[p] || p}</option>`).join("");
  return `<form id="form-cliente" autocomplete="off">
    <fieldset><legend>El negocio</legend>
      <div class="campos">
        <div class="campo"><label for="c-nombre">Nombre</label><input id="c-nombre" name="nombre" type="text" placeholder="Hamburguesería Mala Pinta" required></div>
        <div class="campo"><label for="c-perfil">Tipo de negocio</label><select id="c-perfil" name="perfil">${perfiles}</select></div>
        <div class="campo ancho"><label for="c-que">A qué se dedica, en una frase</label><input id="c-que" name="que_hace" type="text" placeholder="Hamburguesas smash a la plancha, para comer allí o pedir para llevar." required></div>
        <div class="campo"><label for="c-donde">Dónde</label><input id="c-donde" name="donde" type="text" placeholder="Calle, barrio y ciudad"></div>
        <div class="campo"><label for="c-contacto">Contacto</label><input id="c-contacto" name="contacto" type="text" placeholder="WhatsApp, teléfono o correo"></div>
        <div class="campo"><label for="c-insta">Instagram</label><input id="c-insta" name="instagram" type="text" placeholder="@usuario"></div>
        <div class="campo"><label for="c-enlace">Enlace de los anuncios</label><input id="c-enlace" name="enlace" type="url" placeholder="https://… (web, reservas o WhatsApp)"></div>
        <div class="campo ancho"><label for="c-quien">A quién le habla y qué le frena</label><input id="c-quien" name="a_quien" type="text" placeholder="Gente de 20 a 40 años del barrio. Les frena: «seguro que es caro», «habrá cola»."></div>
      </div>
    </fieldset>
    <fieldset class="bloque"><legend>Precios</legend>
      <p class="sec peque">Los anuncios solo pueden decir estos precios: la revisión no deja pasar ninguno que no esté aquí.</p>
      <div class="precios" id="precios">${filaPrecio()}${filaPrecio()}</div>
      <button type="button" class="enlace" data-accion="precio-mas">Añadir otro precio</button>
      <div class="campo ancho" style="margin-top:16px"><label for="c-oferta">La oferta de este lote</label><textarea id="c-oferta" name="oferta" placeholder="Qué se anuncia esta vez, con precio y condiciones. Ej.: Menú doble smash 14,90 €, de lunes a jueves."></textarea><small>Si lleva un precio, ponlo también arriba.</small></div>
      <div class="campo ancho" style="margin-top:12px"><label for="c-datos">Lo que se puede decir tal cual</label><textarea id="c-datos" name="datos" placeholder="Un dato real por línea: años abiertos, horario, nota en Google, reseñas…"></textarea></div>
    </fieldset>
    <fieldset class="bloque"><legend>Su marca</legend>
      <div class="colores">
        ${color("fondo", "Fondo", "#F7EFE2")}${color("texto", "Texto", "#17130F")}${color("primario", "Botón", "#FFB21A")}${color("acento", "Acento", "#E8402A")}
      </div>
      <div class="muestra" id="muestra"><b>Así se verán sus anuncios</b><span>Un texto de ejemplo con sus colores.</span><span class="btn-m">Pide ahora</span></div>
      <p class="leyenda" style="margin:18px 0 8px">Letras</p>
      <div class="elegir">${Object.entries(L).map(([k, v], i) => `<label><input type="radio" name="letras" value="${k}" ${i === 2 ? "checked" : ""}><b>${esc(v.titulares)}</b><small>${esc(v.para)}</small></label>`).join("")}</div>
      <p class="leyenda" style="margin:18px 0 8px">Carácter de las piezas</p>
      <div class="elegir">
        <label><input type="radio" name="caracter" value="contundente"><b>Contundente</b><small>Mayúsculas, botón en bloque, bandas.</small></label>
        <label><input type="radio" name="caracter" value="cercano" checked><b>Cercano</b><small>Minúsculas, botón redondeado, limpio.</small></label>
        <label><input type="radio" name="caracter" value="sobrio"><b>Sobrio</b><small>Ordenado, retícula, botón en bloque.</small></label>
      </div>
      <p class="leyenda" style="margin:18px 0 8px">Logo</p>
      <label class="soltar" id="soltar-logo">${logoNuevo ? `Logo: ${esc(logoNuevo.nombre)} · <span class="enlace">cambiar</span>` : "Sube su logo en SVG (mejor) o PNG con fondo transparente. Sin logo, se usa su nombre con su letra."}<input type="file" accept=".svg,image/svg+xml,image/png" hidden data-accion="logo"></label>
    </fieldset>
    <fieldset class="bloque"><legend>Fotos del negocio</legend>
      <p class="sec peque">Fotos reales del sitio, del producto y del trabajo, con permiso de quien sale. Son lo que más funciona en un anuncio. Sin fotos, las piezas salen con su color y su letra.</p>
      <label class="soltar" id="soltar-fotos">Arrastra aquí las fotos o haz clic para elegirlas (JPG, PNG o WebP)<input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden data-accion="fotos"></label>
      <div class="miniaturas" id="miniaturas">${miniaturas()}</div>
    </fieldset>
    <fieldset class="bloque"><legend>Cómo suena</legend>
      <div class="campos">
        <div class="campo"><label for="c-trato">Trato</label><select id="c-trato" name="trato"><option value="tu">De tú</option><option value="usted">De usted</option></select></div>
        <div class="campo"></div>
        <div class="campo"><label for="c-si">Palabras que sí usa</label><input id="c-si" name="palabras_si" type="text" placeholder="smash, plancha, barrio (separadas por comas)"></div>
        <div class="campo"><label for="c-no">Palabras que nunca usa</label><input id="c-no" name="palabras_no" type="text" placeholder="gourmet, premium, experiencia"></div>
      </div>
    </fieldset>
    <div class="acciones"><button class="btn" type="submit">Dar de alta el cliente</button></div>
  </form>`;
}

function filaPrecio(q = "", p = "", c = "") {
  return `<div class="precio"><input type="text" placeholder="Qué (ej.: Doble smash)" value="${esc(q)}"><input type="text" placeholder="10,90 €" value="${esc(p)}"><input type="text" placeholder="Condiciones (opcional)" value="${esc(c)}"><button type="button" data-accion="precio-menos" aria-label="Quitar">×</button></div>`;
}

function color(id, nombre, valor) {
  return `<label class="color"><input type="color" name="col-${id}" value="${valor}" data-accion="color"><div>${nombre}<small>${valor.toUpperCase()}</small></div></label>`;
}

function miniaturas() {
  return fotosNuevas.map((f, i) => `<div class="mini"><img src="${f.url}" alt=""><input type="text" placeholder="Qué se ve" value="${esc(f.alt)}" data-foto="${i}"></div>`).join("");
}

function pasoLote() {
  const todos = [...propios(), ...ejemplos()];   // los tuyos primero; los de ejemplo, para probar
  if (!todos.length) return `<p class="sec">Primero, da de alta un cliente.</p>`;
  if (!clienteLote || !todos.some((c) => c.carpeta === clienteLote)) clienteLote = todos[0].carpeta;
  const c = todos.find((x) => x.carpeta === clienteLote);
  const modo = E.conexiones.claude.modo;
  const sel = `<div class="campo" style="max-width:360px;margin-bottom:14px"><label for="lote-cliente">Cliente</label><select id="lote-cliente" data-accion="lote-cliente">${todos.map((x) => `<option value="${x.carpeta}" ${x.carpeta === clienteLote ? "selected" : ""}>${esc(x.nombre)}${x.ejemplo ? " (ejemplo)" : ""}</option>`).join("")}</select></div>`;
  const oferta = c.oferta ? `<div class="oferta-c"><b>La oferta</b><br>${textoOferta(c.oferta)}</div>` : `<div class="aviso toca">Falta la oferta de este lote: escríbela en Clientes → ${esc(c.nombre)}.</div>`;
  let como;
  if (modo === "clave") {
    como = `<div class="acciones"><button class="btn" data-accion="lote-escribir" data-cliente="${c.carpeta}" ${c.listo ? "" : "disabled"}>Escribir y generar el lote</button>
      <span class="sec peque">Tarda unos minutos. Claude escribe, la fábrica hace las piezas, las revisa y le devuelve a Claude lo que haya que corregir.</span></div>`;
  } else {
    const frase = `Haz el lote de esta semana de ${c.nombre}`;
    como = `<p>Abre la app de Claude, entra en <b>Code</b> con la carpeta de la fábrica y escribe:</p>
      <div class="frase"><code>${esc(frase)}</code><button class="btn claro" data-accion="copiar" data-texto="${esc(frase)}">Copiar</button></div>
      <p class="sec peque">Claude escribe los textos, genera las piezas y las revisa. Si prefieres que lo haga este panel sin abrir la app, pega tu clave de Claude en el paso 2.</p>
      <div class="acciones"><button class="btn claro" data-accion="lote-generar" data-cliente="${c.carpeta}" ${c.lotes.length ? "" : "disabled"}>Volver a generar las piezas del último lote</button></div>`;
  }
  return `${sel}${c.listo ? "" : `<div class="aviso error">${esc(c.errores.join(" · "))}</div>`}${oferta}${como}<div data-tarea="lote"></div>${lotesDe(c)}`;
}

function lotesDe(c) {
  if (!c.lotes.length) return "";
  return `<div class="lotes">${c.lotes.map((l) => `<div class="lote"><span class="f">${esc(l.fecha)}</span><span class="d">${l.png ? `${l.png} piezas` : "Sin generar"}${l.errores ? ` · <span class="pastilla error">${l.errores} errores</span>` : l.png ? ` · <span class="pastilla ok">revisado</span>` : ""}${l.avisos ? ` <span class="sec peque">${l.avisos} avisos</span>` : ""}${l.coste != null ? ` <span class="sec peque">· Claude: ${String(l.coste.toFixed(2)).replace(".", ",")} €</span>` : ""}</span>
    ${l.galeria ? `<a class="btn claro" href="${l.galeria}" target="_blank" rel="noopener">Abrir la galería</a>` : c.ejemplo ? `<a class="btn claro" href="/ver/DEMO.html" target="_blank" rel="noopener">Ver sus anuncios en la demo</a>` : ""}${l.videos ? `<a class="btn claro" href="${l.videos}" target="_blank" rel="noopener">Ver los vídeos</a>` : ""}<button class="enlace sec" data-accion="abrir-carpeta" data-cliente="${c.carpeta}" data-lote="${esc(l.fecha)}">Carpeta</button></div>`).join("")}</div>`;
}

function pasoMeta() {
  const m = E.conexiones.meta;
  if (!m.conectado) {
    return `<p class="sec">Opcional. Sin esto, los resultados se exportan a mano del Administrador de anuncios. Con el token, la fábrica los baja sola, dice qué anuncio funciona y propone qué pausar o variar. <b>Nunca cambia nada en Meta.</b></p>
      <ol class="pasos-mano">
        <li>Entra en <a href="https://business.facebook.com/settings/system-users" target="_blank" rel="noopener">Configuración del negocio → Usuarios del sistema</a> y crea uno (rol: empleado).</li>
        <li>En <b>Asignar activos</b>, dale las cuentas publicitarias de tus clientes con permiso para <b>ver el rendimiento</b>.</li>
        <li>Pulsa <b>Generar token</b>, elige tu app, caducidad «Nunca» y marca el permiso <b>ads_read</b>.</li>
        <li>Copia el token y pégalo aquí.</li>
      </ol>
      <div class="campo"><label for="token-meta">Token de Meta</label><input id="token-meta" type="password" autocomplete="off" spellcheck="false" placeholder="EAA…"></div>
      <div class="acciones"><button class="btn" data-accion="meta-guardar">Comprobar y guardar</button></div>
      <div data-tarea="meta"></div>`;
  }
  const ps = propios();
  return `<div class="guardada">${ICO.ok}<div class="que" style="flex:1">Conectado como ${esc(m.nombre)} · token que termina en …${esc(m.termina)}<br><small class="sec">${m.cuentas.length} cuentas publicitarias. Solo lectura.</small></div><button class="enlace sec" data-accion="meta-quitar">Quitar</button></div>
    ${ps.length ? `<p class="leyenda">La cuenta publicitaria de cada cliente</p>${ps.map((c) => cuentaCliente(c, m)).join("")}` : `<p class="sec">Cuando des de alta un cliente, aquí eliges su cuenta publicitaria.</p>`}
    <div data-tarea="meta"></div>`;
}

function cuentaCliente(c, m) {
  const cfg = c.meta || {};
  return `<div class="campos" style="grid-template-columns:1.2fr 1.4fr 1.2fr auto;align-items:end">
    <div class="campo"><label>${esc(c.nombre)}</label><select data-meta-cuenta="${c.carpeta}"><option value="">Sin cuenta</option>${m.cuentas.map((x) => `<option value="${x.id}" ${x.id === cfg.cuenta ? "selected" : ""}>${esc(x.nombre)} (${x.id.replace("act_", "")})${x.activa ? "" : " · inactiva"}</option>`).join("")}</select></div>
    <div class="campo"><label>Qué cuenta como resultado</label><select data-meta-resultado="${c.carpeta}">${Object.entries(E.resultados_meta).map(([k, v]) => `<option value="${k}" ${k === (cfg.resultado || "conversaciones") ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></div>
    <button class="btn claro" data-accion="meta-cuenta" data-cliente="${c.carpeta}">Guardar</button>
    <button class="btn claro" data-accion="meta-bajar" data-cliente="${c.carpeta}" ${cfg.cuenta ? "" : "disabled"}>Bajar resultados</button></div>`;
}

function pasoNoche() {
  const clave = E.conexiones.claude.modo === "clave";
  const texto = "Genera los lotes de esta semana de todos mis clientes: ángulos y textos nuevos con la oferta de cada cliente.md, genera con la tanda de la noche, revisa y deja el resumen." + (E.conexiones.meta.conectado ? " Antes, baja los resultados de Meta de cada cliente con herramientas/meta.py." : "");
  return `<p>En la app de Claude: <b>Tareas programadas → Nueva tarea</b>, elige esta carpeta, el día y la hora (por ejemplo, el domingo a las 23:00) y pega:</p>
    <div class="frase"><code>${esc(texto)}</code><button class="btn claro" data-accion="copiar" data-texto="${esc(texto)}">Copiar</button></div>
    <p class="sec peque">El ordenador tiene que estar encendido y con la app de Claude abierta a esa hora. Por la mañana solo revisas cada galería y entregas.${clave ? " Con tu clave, también puedes hacer cada lote cuando quieras desde Clientes." : ""}</p>
    <div class="campos" style="grid-template-columns:1fr auto;align-items:end;max-width:460px">
      <div class="campo"><label for="rutina">¿Cuándo la has puesto?</label><input id="rutina" type="text" value="${esc(E.rutina)}" placeholder="domingo 23:00"></div>
      <button class="btn claro" data-accion="rutina">Guardar</button></div>`;
}

function vistaClientes() {
  const cs = E.clientes;
  const ps = cs.filter((c) => !c.ejemplo), ej = cs.filter((c) => c.ejemplo);
  return `<p class="etiqueta">Clientes</p><h1>Tus clientes</h1>
    <p class="entradilla">Cada uno con su marca, su oferta y sus lotes. ${E.conexiones.claude.modo === "clave" ? "Pulsa «Nuevo lote» y en unos minutos lo tienes revisado." : "Para un lote nuevo, pídeselo a Claude en su app: «haz el lote de esta semana de …»."}</p>
    <div class="clientes">${ps.length ? ps.map(tarjetaCliente).join("") : `<div class="vacio">Aún no tienes clientes propios. <button class="enlace" data-accion="ir-alta">Da de alta el primero</button>.</div>`}</div>
    ${ej.length ? `<h3 style="margin:40px 0 12px" class="sec">De ejemplo (ficticios, para probar)</h3><div class="clientes">${ej.map(tarjetaCliente).join("")}</div>` : ""}`;
}

function tarjetaCliente(c) {
  const col = c.colores || {};
  const clave = E.conexiones.claude.modo === "clave";
  return `<article class="cliente" data-cliente="${c.carpeta}">
    <div class="cab"><div class="logo-c" style="color:${esc(col.texto || "#141414")}">${c.logo || ""}</div>
      <div class="titulo"><h2>${esc(c.nombre)}</h2><span class="sec peque">${esc(c.letras[0].split(",")[0].replace(/'/g, ""))} · ${c.fotos.length} fotos${c.meta && c.meta.cuenta ? " · Meta conectado" : ""}${c.medido ? ` · ${c.medido.propuestas} propuestas` : ""}</span></div>
      <div class="paleta">${["fondo", "texto", "primario", "acento"].map((k) => (col[k] ? `<i style="background:${esc(col[k])}" title="${k}"></i>` : "")).join("")}</div></div>
    ${c.listo ? "" : `<div class="aviso error">${esc(c.errores.join(" · "))}</div>`}
    ${c.fotos.length ? `<div class="fotos-c">${c.fotos.map((f) => `<img src="${f.url}" alt="${esc(f.alt)}" loading="lazy">`).join("")}</div>` : ""}
    ${c.ejemplo ? `<div class="oferta-c"><b>La oferta</b><br>${textoOferta(c.oferta || "—")}</div>` : `
      <div class="campo ancho"><label>La oferta de este lote</label><textarea data-oferta="${c.carpeta}">${esc(c.oferta)}</textarea></div>
      <div class="acciones" style="margin:8px 0 4px"><button class="btn claro" data-accion="oferta" data-cliente="${c.carpeta}">Guardar la oferta</button>
        <label class="btn claro">Añadir fotos<input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden data-accion="fotos-cliente" data-cliente="${c.carpeta}"></label>
        ${clave ? `<button class="btn" data-accion="lote-escribir" data-cliente="${c.carpeta}" ${c.listo ? "" : "disabled"}>Nuevo lote</button>` : ""}
        ${c.meta && c.meta.cuenta ? `<button class="btn claro" data-accion="meta-bajar" data-cliente="${c.carpeta}">Bajar resultados</button>` : ""}
      </div>`}
    <div data-tarea="cliente-${c.carpeta}"></div>
    ${lotesDe(c)}</article>`;
}

// ─── Tareas largas ──────────────────────────────────────────────────────────────────────────────

async function seguir(zona, promesa, alAcabar) {
  let r;
  try { r = await promesa; } catch (e) { tareas[zona] = { estado: "error", lineas: [e.message] }; pintarTarea(zona); return; }
  tareas[zona] = { id: r.tarea, estado: "en-marcha", lineas: [] };
  pintarTarea(zona);
  for (;;) {
    await new Promise((ok) => setTimeout(ok, 700));
    let t;
    try { t = await api("/api/tareas/" + r.tarea); } catch (e) { tareas[zona] = { estado: "error", lineas: [e.message] }; break; }
    tareas[zona] = t;
    pintarTarea(zona);
    if (t.estado !== "en-marcha") break;
  }
  const t = tareas[zona];
  if (t.estado === "hecho" && alAcabar) await alAcabar(t);
  else if (t.estado === "hecho") await cargar();
}

function pintarTarea(zona) {
  const el = app.querySelector(`[data-tarea="${zona}"]`);
  const t = tareas[zona];
  if (!el || !t) return;
  const ultima = t.lineas[t.lineas.length - 1] || "";
  const cabecera = t.estado === "en-marcha" ? `<div class="progreso"><i></i></div>` :
    t.estado === "error" ? `<div class="aviso error" style="margin-top:12px">${esc(ultima || "Algo ha fallado.")}</div>` :
    `<div class="aviso ok" style="margin-top:12px">Hecho.</div>`;
  el.innerHTML = cabecera + (t.lineas.length > (t.estado === "error" ? 1 : 0) ? `<pre class="registro">${esc(t.lineas.join("\n"))}</pre>` : "");
  const pre = el.querySelector(".registro");
  if (pre) pre.scrollTop = pre.scrollHeight;
}

function aviso(zona, texto, tipo = "error") {
  tareas[zona] = { estado: tipo === "error" ? "error" : "hecho", lineas: [texto] };
  const el = app.querySelector(`[data-tarea="${zona}"]`);
  if (el) el.innerHTML = `<div class="aviso ${tipo}" style="margin-top:12px">${esc(texto)}</div>`;
}

// ─── Archivos ───────────────────────────────────────────────────────────────────────────────────

function leerArchivo(f) {
  return new Promise((ok, mal) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = () => mal(new Error("No se ha podido leer " + f.name)); r.readAsDataURL(f); });
}

async function anadirFotos(lista) {
  for (const f of lista) {
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) continue;
    const datos = await leerArchivo(f);
    fotosNuevas.push({ nombre: f.name, datos, alt: "", url: datos });
  }
  const m = document.getElementById("miniaturas");
  if (m) m.innerHTML = miniaturas();
}

function muestra() {
  const f = document.getElementById("form-cliente");
  const m = document.getElementById("muestra");
  if (!f || !m) return;
  const v = (k) => f.querySelector(`[name="col-${k}"]`).value;
  m.style.background = v("fondo"); m.style.color = v("texto");
  const b = m.querySelector(".btn-m");
  b.style.background = v("primario"); b.style.color = v("texto");
  b.style.borderRadius = (f.querySelector('[name="caracter"]:checked') || {}).value === "cercano" ? "999px" : "0";
  m.querySelector("b").style.color = v("texto");
  f.querySelectorAll(".color").forEach((c) => { c.querySelector("small").textContent = c.querySelector("input").value.toUpperCase(); });
}

// ─── Acciones ───────────────────────────────────────────────────────────────────────────────────

document.querySelector(".pestanas").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-vista]");
  if (!b) return;
  vista = b.dataset.vista; pintar(); window.scrollTo(0, 0);
});

app.addEventListener("toggle", (e) => {
  const d = e.target;
  if (d.matches && d.matches("details.paso") && d.open) {
    abierto = d.dataset.paso;
    app.querySelectorAll("details.paso[open]").forEach((o) => { if (o !== d) o.open = false; });
  }
}, true);

app.addEventListener("input", (e) => {
  if (e.target.dataset.accion === "color") muestra();
  if (e.target.dataset.foto !== undefined) fotosNuevas[+e.target.dataset.foto].alt = e.target.value;
});

app.addEventListener("change", async (e) => {
  const t = e.target;
  if (t.name === "caracter") muestra();
  if (t.dataset.accion === "fotos") { await anadirFotos(t.files); t.value = ""; }
  if (t.dataset.accion === "logo" && t.files[0]) {
    logoNuevo = { nombre: t.files[0].name, datos: await leerArchivo(t.files[0]) };
    document.getElementById("soltar-logo").firstChild.textContent = `Logo: ${logoNuevo.nombre} · cámbialo haciendo clic`;
  }
  if (t.dataset.accion === "lote-cliente") { clienteLote = t.value; pintar(); }
  if (t.dataset.accion === "fotos-cliente" && t.files.length) {
    const fotos = [];
    for (const f of t.files) fotos.push({ nombre: f.name, datos: await leerArchivo(f), alt: "" });
    seguir("cliente-" + t.dataset.cliente, api("/api/cliente/fotos", { cliente: t.dataset.cliente, fotos }));
  }
});

["dragover", "dragleave", "drop"].forEach((ev) => app.addEventListener(ev, async (e) => {
  const z = e.target.closest && e.target.closest("#soltar-fotos");
  if (!z) return;
  e.preventDefault();
  z.classList.toggle("encima", ev === "dragover");
  if (ev === "drop") await anadirFotos(e.dataTransfer.files);
}));

app.addEventListener("submit", async (e) => {
  if (e.target.id !== "form-cliente") return;
  e.preventDefault();
  const f = e.target;
  const g = (n) => (f.querySelector(`[name="${n}"]`) || {}).value || "";
  const datos = {
    nombre: g("nombre"), perfil: g("perfil"), que_hace: g("que_hace"), donde: g("donde"), contacto: g("contacto"), instagram: g("instagram"),
    enlace: g("enlace"), a_quien: g("a_quien"), oferta: g("oferta"), datos: g("datos"), trato: g("trato"), palabras_si: g("palabras_si"), palabras_no: g("palabras_no"),
    letras: (f.querySelector('[name="letras"]:checked') || {}).value, caracter: (f.querySelector('[name="caracter"]:checked') || {}).value,
    colores: { fondo: g("col-fondo"), texto: g("col-texto"), primario: g("col-primario"), acento: g("col-acento") },
    precios: [...f.querySelectorAll(".precio")].map((p) => { const i = p.querySelectorAll("input"); return { que: i[0].value, precio: i[1].value, condiciones: i[2].value }; }).filter((p) => p.que || p.precio),
    fotos: fotosNuevas.map((x) => ({ nombre: x.nombre, datos: x.datos, alt: x.alt })), logo: logoNuevo,
  };
  const malos = datos.precios.filter((p) => !/^\s*\d{1,6}([.,]\d{1,2})?\s*(€|eur)?\s*$/i.test(p.precio) || !p.que.trim());
  if (malos.length) return aviso("cliente", "Revisa los precios: cada uno con su «qué» y un número (por ejemplo 10,90).");
  const boton = f.querySelector('button[type="submit"]');
  boton.disabled = true;
  await seguir("cliente", api("/api/cliente", datos), async (t) => {
    fotosNuevas = []; logoNuevo = null;
    const carpeta = t.resultado && t.resultado.carpeta;
    await cargar();
    if (carpeta) { clienteLote = carpeta; abierto = "lote"; pintar(); }
  });
  boton.disabled = false;
});

app.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-accion]");
  if (!b || b.tagName === "INPUT" || b.tagName === "SELECT") return;
  const a = b.dataset.accion;
  try {
    if (a === "instalar-navegador") return seguir("ordenador", api("/api/ordenador/navegador", {}));
    if (a === "instalar-recortador") return seguir("ordenador", api("/api/ordenador/recortador", {}));
    if (a === "claude-modo") { modoClaude = b.dataset.modo; pintar(); return; }
    if (a === "claude-app") { await api("/api/claude", { modo: "app" }); modoClaude = null; abierto = "cliente"; return cargar(); }
    if (a === "claude-quitar") { await api("/api/claude", { modo: "quitar" }); modoClaude = "clave"; return cargar(); }
    if (a === "claude-guardar") {
      const clave = document.getElementById("clave").value.trim();
      b.disabled = true; b.textContent = "Comprobando…";
      try { await api("/api/claude", { modo: "clave", clave }); modoClaude = null; abierto = "cliente"; await cargar(); }
      catch (err) { b.disabled = false; b.textContent = "Comprobar y guardar"; aviso("claude", err.message); }
      return;
    }
    if (a === "meta-guardar") {
      const token = document.getElementById("token-meta").value.trim();
      b.disabled = true; b.textContent = "Comprobando…";
      try { await api("/api/meta", { token }); await cargar(); }
      catch (err) { b.disabled = false; b.textContent = "Comprobar y guardar"; aviso("meta", err.message); }
      return;
    }
    if (a === "meta-quitar") { await api("/api/meta", { quitar: true }); return cargar(); }
    if (a === "meta-cuenta") {
      const c = b.dataset.cliente;
      await api("/api/meta/cuenta", { cliente: c, cuenta: app.querySelector(`[data-meta-cuenta="${c}"]`).value, resultado: app.querySelector(`[data-meta-resultado="${c}"]`).value });
      await cargar(); return aviso("meta", "Guardado.", "ok");
    }
    if (a === "meta-bajar") return seguir(vista === "clientes" ? "cliente-" + b.dataset.cliente : "meta", api("/api/meta/resultados", { cliente: b.dataset.cliente }));
    if (a === "precio-mas") { document.getElementById("precios").insertAdjacentHTML("beforeend", filaPrecio()); return; }
    if (a === "precio-menos") { b.closest(".precio").remove(); return; }
    if (a === "lote-escribir") { b.disabled = true; return seguir(vista === "clientes" ? "cliente-" + b.dataset.cliente : "lote", api("/api/lote/escribir", { cliente: b.dataset.cliente })); }
    if (a === "lote-generar") { b.disabled = true; return seguir("lote", api("/api/lote/generar", { cliente: b.dataset.cliente })); }
    if (a === "oferta") {
      const c = b.dataset.cliente;
      const r = await api("/api/cliente/oferta", { cliente: c, oferta: app.querySelector(`[data-oferta="${c}"]`).value });
      await cargar();
      return aviso("cliente-" + c, r.aviso || "Oferta guardada.", r.aviso ? "toca" : "ok");
    }
    if (a === "abrir-carpeta") { await api("/api/abrir", { cliente: b.dataset.cliente, lote: b.dataset.lote }); return; }
    if (a === "copiar") { await navigator.clipboard.writeText(b.dataset.texto); b.textContent = "Copiado"; setTimeout(() => { b.textContent = "Copiar"; }, 1600); return; }
    if (a === "rutina") { await api("/api/rutina", { rutina: document.getElementById("rutina").value }); return cargar(); }
    if (a === "ir-alta") { vista = "puesta"; abierto = "cliente"; pintar(); return; }
    if (a === "probar-ejemplo") {
      const ej = ejemplos();
      clienteLote = (ej.find((c) => c.carpeta === "mala-pinta") || ej[0] || {}).carpeta || null;
      vista = "puesta"; abierto = "lote"; pintar();
      const d = app.querySelector('details[data-paso="lote"]');
      if (d) d.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
      return;
    }
  } catch (err) {
    const zona = b.closest("[data-cliente]") ? "cliente-" + b.closest("[data-cliente]").dataset.cliente : (b.closest("details.paso") || {}).dataset?.paso || "cliente";
    aviso(zona, err.message);
  }
});

cargar().then(muestra).catch((e) => { app.innerHTML = `<div class="aviso error">${esc(e.message)}</div>`; });
