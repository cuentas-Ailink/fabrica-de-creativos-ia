/* Fábrica de creativos · la galería del lote (y la demo).
   Modos: normal (galería), ?solo=ID&f=formato&l=0 (una pieza a tamaño real, para el PNG),
   ?render (lo usa el render rápido) y ?medir (mide todas las piezas y escribe el resultado). */
(function () {
  'use strict';
  var DATOS = window.DATOS, F = window.Fabrica;
  F.preparar(DATOS);
  var lote = DATOS.lote, kit = DATOS.kit, revision = DATOS.revision || null;
  var qs = new URLSearchParams(location.search);
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var esc = F.esc;

  function fuentesListas() {
    var fams = [kit.fuentes.titulares, kit.fuentes.texto];
    var pt = (kit.estilo && kit.estilo.titulares && kit.estilo.titulares.peso) || 700;
    var cargas = fams.map(function (f) { return document.fonts.load('400 40px ' + f).catch(function () {}); });
    cargas.push(document.fonts.load(pt + ' 40px ' + kit.fuentes.titulares).catch(function () {}));
    cargas.push(document.fonts.load('600 40px ' + kit.fuentes.texto).catch(function () {}));
    if (kit.fuentes.display) cargas.push(document.fonts.load((kit.fuentes.peso_display || 800) + ' 40px ' + kit.fuentes.display).catch(function () {}));
    return Promise.all(cargas).then(function () { return document.fonts.ready; });
  }

  /* ---------- Modos para el render a PNG ---------- */
  function buscar(id) { return lote.creativos.filter(function (c) { return c.id === id; })[0]; }
  function mostrarSolo(id, f, l) {
    var c = buscar(id), solo = $('#solo');
    solo.innerHTML = '';
    var el = F.crear(c, f, +l || 0);
    solo.appendChild(el);
    var aj = F.ajustar(el);
    return { ajustes: aj, zona: F.zonasHistoria(el), medida: F.medir(el) };
  }
  function medirTodo() {
    var out = {}, taller = $('#taller');
    F.piezas(lote).forEach(function (p) {
      var el = F.crear(p.creativo, p.formato, p.lamina);
      taller.appendChild(el);
      var aj = F.ajustar(el);
      out[p.creativo.id + '|' + p.formato + '|' + p.lamina] = { ajustes: aj, zona: F.zonasHistoria(el), medida: F.medir(el) };
      taller.removeChild(el);
    });
    return out;
  }
  window.mostrarSolo = mostrarSolo;
  window.medirTodo = medirTodo;

  if (qs.get('solo') || qs.has('render') || qs.has('medir')) {
    document.body.classList.add('modo-solo');
    fuentesListas().then(function () {
      if (qs.get('solo')) mostrarSolo(qs.get('solo'), qs.get('f') || 'cuadrado', qs.get('l') || 0);
      if (qs.has('medir')) { var m = $('#medidas'); m.textContent = JSON.stringify(medirTodo()); }
      document.body.dataset.listo = '1';
    });
    return;
  }

  /* ---------- Galería ---------- */
  var piezas = F.piezas(lote);
  var tarjetas = [];   // una por creativo y formato (el carrusel es una tarjeta con sus láminas)
  lote.creativos.forEach(function (c) {
    c.formatos.forEach(function (f) {
      tarjetas.push({ c: c, f: f, orden: c.formatos.indexOf(f), laminas: piezas.filter(function (p) { return p.creativo === c && p.formato === f; }) });
    });
  });
  // Primero un formato de cada concepto y después el resto: así la rejilla no repite la misma pieza seguida.
  tarjetas = tarjetas.map(function (t, i) { t.pos = i; return t; }).sort(function (a, b) { return a.orden - b.orden || a.pos - b.pos; });
  var filtro = { formato: 'todos', angulo: 'todos' };
  var notasDe = function (id) { return (revision && revision.por_creativo[id]) || []; };
  var nivelDe = function (id) {
    var n = notasDe(id);
    return n.some(function (x) { return x.nivel === 'error'; }) ? 'error' : (n.some(function (x) { return x.nivel === 'aviso'; }) ? 'aviso' : 'ok');
  };
  var ratio = { cuadrado: '1:1', vertical: '4:5', historia: '9:16', carrusel: '1:1 ×5' };

  document.body.hidden = false;
  $('#app').hidden = false;
  document.title = kit.nombre + ' · ' + (lote.nombre || 'Lote');

  function bgPrimario() { return kit.colores.primario; }
  function avatar(cl) {
    if (kit.avatar) return '<span class="' + (cl || 'avatar') + '">' + kit.avatar.replace(/\s(width|height)="[\d.]+"/g, '') + '</span>';
    // Sin avatar, el símbolo entero centrado sobre el color fuerte de la marca (recortar el logo deja medio símbolo).
    if (kit.simbolo) return '<span class="' + (cl || 'avatar') + '" style="background:' + (kit.colores.destacado || kit.colores.texto) + ';color:' + kit.colores.fondo + ';display:flex;align-items:center;justify-content:center;box-shadow:inset 0 0 0 1px rgba(255,255,255,.14)">' +
      '<span style="display:block;width:60%;height:60%;color:inherit">' + kit.simbolo.replace(/\s(width|height)="[\d.]+"/g, '') + '</span></span>';
    return '<span class="' + (cl || 'avatar') + '" style="background:' + kit.colores.fondo + ';color:' + kit.colores.texto + '">' + marcaLogo() + '</span>';
  }
  // El símbolo del logo (sin la palabra), para avatares.
  function marcaLogo() {
    var m = kit.logo.match(/viewBox="([\d.\s-]+)"/);
    var vb = m ? m[1].split(/\s+/).map(Number) : [0, 0, 100, 100];
    var h = vb[3];
    return kit.logo.replace(/viewBox="[^"]+"/, 'viewBox="' + vb[0] + ' ' + vb[1] + ' ' + h + ' ' + h + '"');
  }

  function cabecera() {
    $('#cab-logo').outerHTML = avatar('cliente-logo');
    $('#cab-nombre').textContent = kit.nombre;
    $('#cab-lote').textContent = (lote.nombre || '') + ' · ' + fechaLarga(lote.fecha);
    $('#cab-lote').title = $('#cab-lote').textContent;   // si no cabe se corta con «…» y se lee entera al pasar el ratón
    $('#kit-logo').innerHTML = kit.logo;
    var cols = ['fondo', 'claro', 'superficie', 'acento', 'primario', 'secundario', 'texto'];
    $('#kit-colores').innerHTML = cols.map(function (k) {
      var nom = (kit.nombres_colores && kit.nombres_colores[k]) || k;
      return '<i title="' + esc(nom) + ' · ' + kit.colores[k] + '" style="background:' + kit.colores[k] + '"></i>';
    }).join('');
    var fam = function (s) { return s.split(',')[0].replace(/'/g, ''); };
    $('#kit-fuentes').innerHTML = '<div><b style="font-family:' + esc(kit.fuentes.titulares) + '">Aa</b><span>' + esc(fam(kit.fuentes.titulares)) + ' · titulares</span></div>' +
      '<div><b style="font-family:' + esc(kit.fuentes.texto) + '">Aa</b><span>' + esc(fam(kit.fuentes.texto)) + ' · textos</span></div>';
    if (lote.ejemplo || kit.ejemplo) $('#nota-ejemplo').hidden = false;
    // La demo lleva varios clientes de ejemplo: uno cada vez, con sus datos, su kit y sus fotos.
    var CL = window.CLIENTES;
    if (CL && CL.length > 1) {
      $('#clientes-demo').hidden = false;
      $('#f-clientes').innerHTML = CL.map(function (x, j) {
        return '<button data-cliente="' + esc(x.id) + '" class="' + (j === window.CLIENTE ? 'on' : '') + '"' + (j === window.CLIENTE ? ' aria-current="true"' : '') +
          '><span>' + esc(x.nombre) + '</span><span class="n">' + esc(String(x.png)) + '</span></button>';
      }).join('');
    }
    var t = DATOS.tiempos || {};
    var ngs = {}; lote.creativos.forEach(function (c) { ngs[c.angulo] = 1; });
    var cif = [['Anuncios', lote.creativos.length], ['Imágenes PNG', piezas.length], ['Ángulos', Object.keys(ngs).length], ['Plantillas', uniq(lote.creativos.map(function (c) { return c.plantilla; })).length]];
    var h = cif.map(function (x) { return '<div><dt>' + x[0] + '</dt><dd>' + x[1] + '</dd></div>'; }).join('');
    if (t.total) h += '<div class="ancho"><dt>Tiempo real del lote (medido)</dt><dd>' + seg(t.total) + ' · ' + esc(t.motor_nombre || '') + '</dd></div>';
    $('#cifras').innerHTML = h;
  }
  function uniq(a) { return a.filter(function (x, i) { return a.indexOf(x) === i; }); }
  function seg(s) { s = +s; return s < 60 ? s.toFixed(1).replace('.', ',') + ' s' : Math.floor(s / 60) + ' min ' + Math.round(s % 60) + ' s'; }
  function fechaLarga(iso) {
    if (!iso) return '';
    var m = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var p = iso.split('-'); return (+p[2]) + ' de ' + m[+p[1] - 1] + ' de ' + p[0];
  }

  function pintarFiltros() {
    var cuenta = function (k, v) { return tarjetas.filter(function (t) { return (k === 'formato' ? t.f : t.c.angulo) === v || v === 'todos'; }).length; };
    var forma = { cuadrado: 10, vertical: 12.5, historia: 17.8, carrusel: 10 };
    var fs = ['todos'].concat(Object.keys(F.FORMATOS).filter(function (f) { return cuenta('formato', f); }));
    $('#f-formatos').innerHTML = fs.map(function (f) {
      var ico = f === 'todos' ? '' : '<span class="forma" style="height:' + forma[f] + 'px' + (f === 'carrusel' ? ';box-shadow:3px 0 0 -1.5px var(--g-bg),3px 0 0 0 currentColor' : '') + '"></span>';
      return '<button data-k="formato" data-v="' + f + '" class="' + (filtro.formato === f ? 'on' : '') + '">' + ico + (f === 'todos' ? 'Todos' : F.FORMATOS[f].nombre) + '<span class="n">' + cuenta('formato', f) + '</span></button>';
    }).join('');
    var as = ['todos'].concat(Object.keys(F.ANGULOS).filter(function (a) { return cuenta('angulo', a); }));
    $('#f-angulos').innerHTML = as.map(function (a) {
      return '<button data-k="angulo" data-v="' + a + '" class="' + (filtro.angulo === a ? 'on' : '') + '"><span>' + (a === 'todos' ? 'Todos los ángulos' : F.ANGULOS[a]) + '</span><span class="n">' + cuenta('angulo', a) + '</span></button>';
    }).join('');
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.filtros button');
    if (!b) return;
    if (b.dataset.cliente) {   // demo con varios clientes: se cambia por la dirección (#cliente) y se recarga
      if (b.dataset.cliente !== window.CLIENTES[window.CLIENTE].id) location.hash = b.dataset.cliente;
      return;
    }
    filtro[b.dataset.k] = b.dataset.v;
    pintarFiltros(); colocar();
    if (vistaActual !== 'creativos') cambiarVista('creativos');
  });

  /* Rejilla en columnas (la más corta primero), para mezclar formatos sin huecos. */
  var rejilla = $('#rejilla');
  function crearTarjetas() {
    tarjetas.forEach(function (t, i) {
      var d = document.createElement('div');
      d.className = 'tarjeta pendiente';
      d.innerHTML = '<div class="miniatura"><div class="escala"></div><span class="etq">' + t.c.id + ' · ' + t.f + '</span></div>' +
        '<div class="pie"><span class="id">' + t.c.id + '</span><span class="ang">' + esc(F.ANGULOS[t.c.angulo] || t.c.angulo) + '</span>' +
        (nivelDe(t.c.id) !== 'ok' ? '<i class="alerta" title="Tiene avisos de la revisión"></i>' : '') + '<span class="fmt">' + ratio[t.f] + '</span></div>';
      d.addEventListener('click', function () { if (t.listo) abrirCaja(i, 0); });
      t.el = d;
      rejilla.appendChild(d);
    });
  }
  function rellenar(t) {
    var esc_ = $('.escala', t.el);
    if (t.laminas.length > 1) {
      var tira = document.createElement('div'); tira.className = 'tira';
      esc_.appendChild(tira); // primero en la página, para que F.ajustar pueda medir
      t.laminas.forEach(function (p) { var el = F.crear(t.c, t.f, p.lamina); tira.appendChild(el); F.ajustar(el); });
      var pts = document.createElement('div'); pts.className = 'puntos-car';
      pts.innerHTML = t.laminas.map(function (_, j) { return '<i class="' + (j ? '' : 'on') + '"></i>'; }).join('');
      $('.miniatura', t.el).appendChild(pts);
      t.tira = tira; t.lam = 0;
    } else {
      var el = F.crear(t.c, t.f, 0); esc_.appendChild(el); F.ajustar(el);
    }
    var etq = $('.etq', t.el); if (etq) etq.remove();
    t.el.classList.remove('pendiente'); t.el.classList.add('lista'); t.listo = true;
  }
  var ancho = 0;
  function colocar() {
    var W = rejilla.clientWidth; if (!W) return;
    var gap = W < 600 ? 12 : 18, min = W < 600 ? 150 : 232;
    var n = Math.max(2, Math.min(7, Math.floor((W + gap) / (min + gap))));
    var cw = (W - gap * (n - 1)) / n, alt = []; for (var i = 0; i < n; i++) alt.push(0);
    var k = cw / 1080;
    tarjetas.forEach(function (t) {
      var vis = (filtro.formato === 'todos' || filtro.formato === t.f) && (filtro.angulo === 'todos' || filtro.angulo === t.c.angulo);
      t.el.classList.toggle('oculta', !vis);
      var FF = F.FORMATOS[t.f], h = cw * FF.h / FF.w;
      var mini = $('.miniatura', t.el); mini.style.width = cw + 'px'; mini.style.height = h + 'px';
      $('.escala', t.el).style.transform = 'scale(' + k + ')';
      t.el.style.width = cw + 'px';
      if (t.tira) t.tira.style.transform = 'translateX(' + (-t.lam * 1080) + 'px)';
      if (!vis) return;
      var col = alt.indexOf(Math.min.apply(null, alt));
      t.el.style.transform = 'translate(' + (col * (cw + gap)) + 'px,' + alt[col] + 'px)';
      alt[col] += h + 36 + gap;
    });
    rejilla.style.height = Math.max.apply(null, alt) + 'px';
    ancho = W;
  }
  if (window.CLIENTES) window.addEventListener('hashchange', function () { location.reload(); });
  window.addEventListener('resize', function () { if (rejilla.clientWidth !== ancho) colocar(); escalarTelefonos(); });
  setInterval(function () {   // los carruseles pasan solos
    tarjetas.forEach(function (t) {
      if (!t.tira) return;
      t.lam = (t.lam + 1) % t.laminas.length;
      t.tira.style.transition = 'transform .6s cubic-bezier(.2,.7,.2,1)';
      t.tira.style.transform = 'translateX(' + (-t.lam * 1080) + 'px)';
      t.el.querySelectorAll('.puntos-car i').forEach(function (p, j) { p.classList.toggle('on', j === t.lam); });
    });
  }, 2600);

  function generar(demo) {
    var est = $('#estado'), txt = $('#estado-txt'), bar = $('#progreso'), i = 0, n = tarjetas.length;
    est.classList.remove('listo');
    function paso() {
      if (i >= n) {
        est.classList.add('listo');
        txt.textContent = 'Lote listo · ' + lote.creativos.length + ' anuncios · ' + piezas.length + ' imágenes';
        bar.style.width = '100%';
        return;
      }
      rellenar(tarjetas[i]); i++;
      txt.textContent = 'Generando · ' + i + ' / ' + n + ' piezas';
      bar.style.width = (i / n * 100) + '%';
      if (demo) setTimeout(paso, i < 4 ? 260 : 120); else paso();
    }
    if (demo) setTimeout(paso, 500); else paso();
  }

  /* ---------- Vista ampliada ---------- */
  var caja = $('#caja'), actual = null;
  function visibles() { return tarjetas.filter(function (t) { return !t.el.classList.contains('oculta'); }); }
  function abrirCaja(i, lam) {
    actual = { i: i, lam: lam || 0 };
    caja.hidden = false; document.body.style.overflow = 'hidden';
    pintarCaja();
  }
  function cerrarCaja() { caja.hidden = true; document.body.style.overflow = ''; actual = null; }
  function pintarCaja() {
    var t = tarjetas[actual.i], c = t.c, an = c.anuncio || {};
    var esc_ = $('#caja-escenario'); esc_.innerHTML = '';
    var FF = F.FORMATOS[t.f];
    var ancho = esc_.clientWidth - (innerWidth < 820 ? 96 : 144), alto = esc_.clientHeight - (innerWidth < 820 ? 32 : 80);
    var nL = t.laminas.length;
    var k = Math.min(alto / FF.h, (ancho - (nL > 1 ? 0 : 0)) / FF.w);
    var marco = document.createElement('div'); marco.className = 'marco';
    marco.style.width = FF.w * k + 'px'; marco.style.height = FF.h * k + 'px';
    var e = document.createElement('div'); e.className = 'escala'; e.style.transform = 'scale(' + k + ')';
    var el = F.crear(c, t.f, actual.lam); e.appendChild(el); marco.appendChild(e); esc_.appendChild(marco); F.ajustar(el);

    var otros = tarjetas.map(function (x, j) { return { x: x, j: j }; }).filter(function (o) { return o.x.c === c; });
    var fmts = otros.map(function (o) { return '<button data-j="' + o.j + '" class="' + (o.j === actual.i ? 'on' : '') + '">' + F.FORMATOS[o.x.f].nombre + ' · ' + ratio[o.x.f] + '</button>'; }).join('');
    var lams = nL > 1 ? '<div class="formatos">' + t.laminas.map(function (_, j) { return '<button data-l="' + j + '" class="' + (j === actual.lam ? 'on' : '') + '">Lámina ' + (j + 1) + '</button>'; }).join('') + '</div>' : '';
    var campo = function (nom, v, max) {
      if (!v) return '';
      var n = v.length;
      return '<div class="campo"><span>' + nom + (max ? '<em class="' + (n > max ? 'pasa' : '') + '">' + n + ' / ' + max + '</em>' : '') + '</span><p>' + esc(v) + '</p></div>';
    };
    var notas = notasDe(c.id);
    var arch = t.laminas.map(function (p) { return p.archivo; });
    $('#caja-panel').innerHTML =
      '<div class="meta">' + c.id + ' · ' + esc(F.NOMBRES[c.plantilla] || c.plantilla) + '</div>' +
      '<h2>' + esc(F.ANGULOS[c.angulo] || c.angulo) + '</h2>' +
      '<div class="meta">' + F.FORMATOS[t.f].medida + ' px</div>' +
      '<div class="formatos">' + fmts + '</div>' + lams +
      '<h4>Texto del anuncio</h4>' + campo('Titular', an.titular, 40) + campo('Texto principal', an.texto_principal, 125) + campo('Descripción', an.descripcion, 30) + campo('Botón', an.cta) +
      '<h4>Revisión</h4>' + (notas.length ? notas.map(function (x) { return '<div class="nota ' + x.nivel + '"><i></i><span>' + esc(x.mensaje) + '</span></div>'; }).join('') : '<div class="nota ok"><i></i><span>Sin avisos.</span></div>') +
      '<h4>Archivo' + (arch.length > 1 ? 's' : '') + '</h4><div class="arch">' + arch.map(esc).join('<br>') + '</div>' +
      '<div class="acc"><button class="btn btn-claro" id="caja-png"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg><span>Descargar PNG</span></button>' +
      '<button class="btn" id="caja-movil"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/></svg><span>Ver en el móvil</span></button></div>';
    $('#caja-panel').scrollTop = 0;
  }
  $('#caja-x').onclick = cerrarCaja;
  function mover(d) {
    var t = tarjetas[actual.i];
    if (t.laminas.length > 1) {
      var nl = actual.lam + d;
      if (nl >= 0 && nl < t.laminas.length) { actual.lam = nl; pintarCaja(); return; }
    }
    var v = visibles(), pos = v.indexOf(t), sig = v[(pos + d + v.length) % v.length];
    actual = { i: tarjetas.indexOf(sig), lam: d < 0 && sig.laminas.length > 1 ? sig.laminas.length - 1 : 0 };
    pintarCaja();
  }
  $('#caja-ant').onclick = function () { mover(-1); };
  $('#caja-sig').onclick = function () { mover(1); };
  caja.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-j]'); if (b) { actual = { i: +b.dataset.j, lam: 0 }; pintarCaja(); return; }
    var l = e.target.closest('button[data-l]'); if (l) { actual.lam = +l.dataset.l; pintarCaja(); return; }
    if (e.target.closest('#caja-png')) {
      var t = tarjetas[actual.i], p = t.laminas[actual.lam];
      var bt = e.target.closest('#caja-png'); bt.disabled = true;
      aPNG(t.c, t.f, actual.lam).then(function (blob) { descargar(blob, p.archivo.split('/').pop()); bt.disabled = false; });
      return;
    }
    if (e.target.closest('#caja-movil')) { var c = tarjetas[actual.i].c; cerrarCaja(); cambiarVista('movil'); irAMovil(c); return; }
    if (e.target === caja || e.target.id === 'caja-escenario') cerrarCaja();
  });
  document.addEventListener('keydown', function (e) {
    if (caja.hidden) return;
    if (e.key === 'Escape') cerrarCaja();
    if (e.key === 'ArrowRight') mover(1);
    if (e.key === 'ArrowLeft') mover(-1);
  });
  if (window.CLIENTES) window.addEventListener('hashchange', function () { location.reload(); });
  window.addEventListener('resize', function () { if (actual) pintarCaja(); });

  /* ---------- Pestañas ---------- */
  var vistaActual = 'creativos';
  function cambiarVista(v) {
    vistaActual = v; document.body.dataset.vista = v;
    document.querySelectorAll('#pestanas button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.vista === v ? 'true' : 'false'); });
    document.querySelectorAll('.vista').forEach(function (s) { s.classList.toggle('activa', s.id === 'v-' + v); });
    if (v === 'creativos') colocar();
    if (v === 'movil') { iniciarMovil(); escalarTelefonos(); }
    if (v !== 'videos') document.querySelectorAll('#videos-g video').forEach(function (x) { x.pause(); });
    window.scrollTo(0, 0);
  }
  $('#pestanas').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) cambiarVista(b.dataset.vista); });

  /* ---------- En el móvil (feed e historias simulados) ---------- */
  var ICO = {
    cora: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M12 20s-7.5-4.6-9.2-9.3C1.6 7.2 3.9 4 7.2 4c2 0 3.6 1.1 4.8 2.8C13.2 5.1 14.8 4 16.8 4c3.3 0 5.6 3.2 4.4 6.7C19.5 15.4 12 20 12 20z"/></svg>',
    com: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M20.5 11.5a8.5 8.5 0 0 1-12.6 7.4L3.5 20l1.2-4.1A8.5 8.5 0 1 1 20.5 11.5z"/></svg>',
    env: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M21.5 3.5L10 14M21.5 3.5l-7 17-4.5-6.5-6.5-4.5z"/></svg>',
    gua: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M6 3.5h12v17l-6-4.5-6 4.5z"/></svg>',
    der: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>',
    arr: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 14l6-6 6 6"/></svg>'
  };
  var movilListo = false, posts = [], historias = [], hIdx = 0, hTimer = null, hInicio = 0, HDUR = 5200, feedTimer = null, feedPausa = 0;
  function formatoFeed(c) { return c.formatos.indexOf('vertical') >= 0 ? 'vertical' : (c.formatos.indexOf('carrusel') >= 0 ? 'carrusel' : (c.formatos.indexOf('cuadrado') >= 0 ? 'cuadrado' : null)); }
  function iniciarMovil() {
    if (movilListo) return; movilListo = true;
    var feed = $('#feed'), k = 390 / 1080;
    lote.creativos.forEach(function (c) {
      var f = formatoFeed(c); if (!f) return;
      var FF = F.FORMATOS[f], an = c.anuncio || {}, n = f === 'carrusel' ? c.imagen.laminas.length : 1;
      var post = document.createElement('article'); post.className = 'post';
      post.innerHTML = '<div class="post-cab">' + avatar() + '<div><b>' + esc(kit.usuario) + '</b><small>Publicidad</small></div><span class="mas">···</span></div>' +
        '<div class="post-media" style="height:' + (FF.h * k) + 'px"><div class="escala" style="transform:scale(' + k + ')"><div class="tira"></div></div>' + (n > 1 ? '<span class="cont">1/' + n + '</span>' : '') + '</div>' +
        '<div class="post-cta" style="background:' + kit.colores.fondo + ';color:' + kit.colores.texto + '"><span>' + esc(an.cta || 'Más información') + '</span>' + ICO.der + '</div>' +
        '<div class="post-acc">' + ICO.cora + ICO.com + ICO.env + '<span class="gu">' + ICO.gua + '</span></div>' +
        (n > 1 ? '<div class="post-puntos">' + Array(n + 1).join('<i></i>') + '</div>' : '') +
        '<div class="post-txt"><b>' + esc(kit.usuario) + '</b> ' + esc(recorta(an.texto_principal || '', 92)) + (an.texto_principal && an.texto_principal.length > 92 ? ' <span class="gris">más</span>' : '') + '</div>';
      var tira = $('.tira', post);
      feed.appendChild(post); // primero en la página: si no, F.ajustar no puede medir y el texto no encoge
      for (var l = 0; l < n; l++) { var el = F.crear(c, f, l); tira.appendChild(el); F.ajustar(el); }
      var p = { c: c, f: f, el: post, n: n, lam: 0, tira: tira };
      if (n > 1) { post.querySelectorAll('.post-puntos i')[0].classList.add('on'); }
      posts.push(p);
    });
    feed.addEventListener('wheel', function () { feedPausa = Date.now(); }, { passive: true });
    feed.addEventListener('touchstart', function () { feedPausa = Date.now(); }, { passive: true });
    feed.addEventListener('scroll', infoMovil, { passive: true });
    var fi = 0;
    feedTimer = setInterval(function () {
      if (vistaActual !== 'movil' || Date.now() - feedPausa < 6000) return;
      var p = posts[fi % posts.length];
      if (p.n > 1 && p.lam < p.n - 1) { pasarLamina(p, p.lam + 1); return; }
      if (p.n > 1) pasarLamina(p, 0);
      fi = (fi + 1) % posts.length;
      feed.scrollTop = posts[fi].el.offsetTop - 0;
    }, 2600);

    lote.creativos.forEach(function (c) { if (c.formatos.indexOf('historia') >= 0) historias.push(c); });
    var h = $('#historia');
    h.innerHTML = '<div class="hist" id="hist-lienzo"></div><div class="zona arriba" style="height:' + (250 * k) + 'px"></div><div class="zona abajo" style="top:' + (1580 * k) + 'px;bottom:auto;height:' + (340 * k) + 'px"><span>Rayado: lo que tapa Instagram<br>arriba 250 px · abajo 340 px</span></div>' +
      '<div class="hist-barras">' + historias.map(function () { return '<i><b></b></i>'; }).join('') + '</div>' +
      '<div class="hist-cab">' + avatar() + '<div><b>' + esc(kit.usuario) + '</b> <small>Publicidad</small></div><span class="x">×</span></div>' +
      '<div class="hist-cta">' + ICO.arr + '<span id="hist-boton"></span></div><div class="hist-toque izq"></div><div class="hist-toque der"></div>';
    $('.hist-toque.izq', h).onclick = function () { verHistoria(hIdx - 1); };
    $('.hist-toque.der', h).onclick = function () { verHistoria(hIdx + 1); };
    $('#zonas').onchange = function () { h.classList.toggle('con-zonas', this.checked); };
    verHistoria(0);
    hTimer = setInterval(function () {
      if (vistaActual !== 'movil') { hInicio += 60; return; }
      var t = (Date.now() - hInicio) / HDUR;
      var bs = h.querySelectorAll('.hist-barras b');
      bs.forEach(function (b, j) { b.style.width = (j < hIdx ? 100 : j === hIdx ? Math.min(100, t * 100) : 0) + '%'; });
      if (t >= 1) verHistoria(hIdx + 1);
    }, 60);
    infoMovil();
  }
  function pasarLamina(p, l) {
    p.lam = l; p.tira.style.transform = 'translateX(' + (-l * 1080) + 'px)';
    p.el.querySelectorAll('.post-puntos i').forEach(function (x, j) { x.classList.toggle('on', j === l); });
    var ct = $('.cont', p.el); if (ct) ct.textContent = (l + 1) + '/' + p.n;
  }
  function verHistoria(i) {
    if (!historias.length) return;
    hIdx = (i + historias.length) % historias.length; hInicio = Date.now();
    var c = historias[hIdx], lz = $('#hist-lienzo'), k = 390 / 1080;
    lz.innerHTML = '';
    var e = document.createElement('div'); e.className = 'escala'; e.style.transform = 'scale(' + k + ')';
    var el = F.crear(c, 'historia', 0); e.appendChild(el); lz.appendChild(e); F.ajustar(el);
    $('#hist-boton').textContent = (c.anuncio && c.anuncio.cta) || 'Más información';
    $('#hist-pos').textContent = c.id + ' · ' + (hIdx + 1) + '/' + historias.length;
    infoMovil();
  }
  function irAMovil(c) {
    var hi = historias.indexOf(c); if (hi >= 0) verHistoria(hi);
    var p = posts.filter(function (x) { return x.c === c; })[0];
    if (p) { feedPausa = Date.now(); $('#feed').scrollTop = p.el.offsetTop; }
  }
  function postVisible() {
    var feed = $('#feed'), y = feed.scrollTop + 60, mejor = posts[0];
    posts.forEach(function (p) { if (p.el.offsetTop <= y) mejor = p; });
    return mejor;
  }
  function infoMovil() {
    var p = postVisible(), hc = historias[hIdx];
    if (p) $('#feed-pos').textContent = p.c.id + ' · ' + (posts.indexOf(p) + 1) + '/' + posts.length;
    var ficha = function (tit, c) {
      if (!c) return '';
      var an = c.anuncio || {};
      return '<div class="ficha"><small>' + tit + ' · ' + c.id + ' · ' + esc(F.ANGULOS[c.angulo]) + '</small><h4>' + esc(an.titular || '') + '</h4><p>' + esc(an.texto_principal || '') + '</p><span class="boton">' + esc(an.cta || '') + '</span></div>';
    };
    $('#movil-info').innerHTML = ficha('En el feed', p && p.c) + ficha('En historias', hc) +
      '<p class="leyenda">Vista simulada del móvil, a escala. Activa «Zonas seguras» para ver lo que tapan el nombre y el botón en historias y reels: el texto importante queda fuera.</p>';
  }
  function escalarTelefonos() {
    document.querySelectorAll('.telefono').forEach(function (t) {
      var disp = t.parentElement.parentElement.clientWidth || innerWidth;
      var k = Math.min(1, (Math.min(innerWidth, disp) - 32) / 404);
      t.style.transform = k < 1 ? 'scale(' + k + ')' : '';
      t.style.marginBottom = k < 1 ? (-854 * (1 - k)) + 'px' : '';
      t.style.marginLeft = t.style.marginRight = k < 1 ? (-404 * (1 - k) / 2) + 'px' : '';
    });
  }
  function recorta(s, n) { return s.length > n ? s.slice(0, n).replace(/\s+\S*$/, '') + '…' : s; }

  /* ---------- Tabla de textos ---------- */
  function pintarTabla() {
    var cab = '<thead><tr><th>ID</th><th>Ángulo</th><th>Formatos</th><th>Titular</th><th>Texto principal</th><th>Descripción</th><th>Botón</th><th>Revisión</th></tr></thead>';
    var cnt = function (v, max) { var n = (v || '').length; return '<span class="cuenta ' + (n > max ? 'pasa' : '') + '">' + n + ' / ' + max + '</span>'; };
    var filas = lote.creativos.map(function (c) {
      var an = c.anuncio || {}, nv = nivelDe(c.id), nn = notasDe(c.id).length;
      return '<tr data-id="' + c.id + '"><td class="mono">' + c.id + '</td><td>' + esc(F.ANGULOS[c.angulo]) + '</td><td>' + c.formatos.map(function (f) { return '<span class="chip">' + ratio[f] + '</span>'; }).join('') + '</td>' +
        '<td class="tit">' + esc(an.titular) + cnt(an.titular, 40) + '</td><td class="tp">' + esc(an.texto_principal) + cnt(an.texto_principal, 125) + '</td>' +
        '<td>' + esc(an.descripcion || '') + '</td><td class="mono">' + esc(an.cta) + '</td>' +
        '<td><span class="est ' + nv + '"><i></i>' + (nv === 'ok' ? 'Lista' : nn + (nn === 1 ? ' aviso' : ' avisos')) + '</span></td></tr>';
    }).join('');
    $('#tabla').innerHTML = cab + '<tbody>' + filas + '</tbody>';
    $('#tabla').onclick = function (e) {
      var tr = e.target.closest('tr[data-id]'); if (!tr) return;
      var i = tarjetas.findIndex(function (t) { return t.c.id === tr.dataset.id; });
      if (i >= 0 && tarjetas[i].listo) abrirCaja(i, 0);
    };
  }

  /* ---------- Revisión ---------- */
  function pintarRevision() {
    var r = revision;
    if (!r) { $('#kpis').innerHTML = '<div><small>Revisión</small><b>—</b></div>'; return; }
    var t = r.totales;
    $('#kpis').innerHTML = [['Comprobaciones', t.comprobaciones, ''], ['Errores', t.errores, t.errores ? 'e' : 'o'], ['Avisos', t.avisos, t.avisos ? 'a' : 'o'],
      ['Ángulos', r.cobertura.angulos.length + ' / 10', ''], ['Corregido por Claude', (lote.revision_claude || []).length, '']]
      .map(function (x) { return '<div><small>' + x[0] + '</small><b class="' + x[2] + '">' + x[1] + '</b></div>'; }).join('');
    var flecha = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M14 6l6 6-6 6"/></svg>';
    var cor = lote.revision_claude || [];
    $('#correcciones').innerHTML = cor.length ? cor.map(function (x) {
      return '<li><span class="cid">' + esc(x.id) + '</span><div class="ad"><p class="antes">' + esc(x.antes) + '</p>' + flecha + '<p>' + esc(x.despues) + '</p></div><span class="mot">' + esc(x.campo) + ' · ' + esc(x.motivo) + '</span></li>';
    }).join('') : '<li><span class="cid">—</span><span>Aún no hay correcciones.</span></li>';
    var av = [];
    Object.keys(r.por_creativo).forEach(function (id) { r.por_creativo[id].forEach(function (x) { av.push([id, x]); }); });
    (r.generales || []).forEach(function (x) { av.push(['Lote', x]); });
    $('#avisos').innerHTML = av.length ? av.map(function (a) { return '<li><span class="cid">' + esc(a[0]) + '</span><p><i style="background:var(--g-' + (a[1].nivel === 'error' ? 'error' : 'aviso') + ')"></i>' + esc(a[1].mensaje) + '</p></li>'; }).join('') : '<li><span class="cid">—</span><p>Nada pendiente.</p></li>';
    $('#contraste').innerHTML = '<thead><tr><th>Fondo</th><th>Qué</th><th>Muestra</th><th>Contraste</th></tr></thead><tbody>' + r.contraste.map(function (x) {
      var col = x.colores || ['#000', '#fff'];
      return '<tr><td class="mono">' + esc(x.tema) + '</td><td>' + esc(x.par) + '</td><td><span class="sw" style="color:' + col[0] + ';background:' + col[1] + '">Aa</span></td>' +
        '<td class="mono"><span class="est ' + (x.nivel === 'ok' ? 'ok' : x.nivel) + '"><i></i>' + Number(x.ratio).toFixed(2).replace('.', ',') + ' : 1</span></td></tr>';
    }).join('') + '</tbody>';
    var tm = DATOS.tiempos || {};
    var filas = (tm.pasos || []).map(function (p) { return '<div><dt>' + esc(p[0]) + '</dt><dd>' + seg(p[1]) + '</dd></div>'; }).join('');
    var otros = (DATOS.mediciones || []).map(function (m) { return '<div><dt>' + esc(m[0]) + '</dt><dd>' + seg(m[1]) + '</dd></div>'; }).join('');
    $('#tiempos').innerHTML = (filas ? filas + '<div><dt><b>Total · ' + esc(tm.motor_nombre || '') + '</b></dt><dd><b>' + seg(tm.total) + '</b></dd></div>' + (tm.maquina ? '<div><dt>Medido en</dt><dd>' + esc(tm.maquina) + '</dd></div>' : '') : '<div><dt>Sin medir todavía</dt><dd>—</dd></div>') +
      (otros ? '<div><dt style="color:var(--g-dim)">Otros motores, mismo lote</dt><dd></dd></div>' + otros : '');
  }

  /* ---------- Exportar desde el navegador (PNG y ZIP) ---------- */
  var CSS_EXPORT = null;
  function aPNG(c, f, l) {
    if (!CSS_EXPORT) CSS_EXPORT = $('#css-fuentes').textContent + $('#css-piezas').textContent;
    var FF = F.FORMATOS[f], taller = $('#taller');
    var el = F.crear(c, f, l); taller.appendChild(el); F.ajustar(el);
    var html = new XMLSerializer().serializeToString(el); taller.removeChild(el);
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + FF.w + '" height="' + FF.h + '"><foreignObject x="0" y="0" width="100%" height="100%">' +
      '<div xmlns="http://www.w3.org/1999/xhtml"><style>' + CSS_EXPORT.replace(/</g, '\\3C ') + '</style>' + html + '</div></foreignObject></svg>';
    return new Promise(function (ok, mal) {
      var img = new Image();
      img.onload = function () {
        setTimeout(function () {   // un respiro para que la imagen tenga sus fuentes
          var cv = document.createElement('canvas'); cv.width = FF.w; cv.height = FF.h;
          var cx = cv.getContext('2d'); cx.drawImage(img, 0, 0);
          cv.toBlob(function (b) { b ? ok(b) : mal(new Error('No se pudo crear el PNG')); }, 'image/png');
        }, 60);
      };
      img.onerror = function () { mal(new Error('El navegador no pudo dibujar la pieza')); };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
    });
  }
  window.aPNG = aPNG;
  function descargar(blob, nombre) {
    var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre;
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  }
  var CRC = (function () { var t = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(u) { var c = 0xFFFFFFFF; for (var i = 0; i < u.length; i++) c = CRC[(c ^ u[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }
  function zip(archivos) {   // ZIP sin comprimir (los PNG ya van comprimidos)
    var ah = new Date(), HORA = (ah.getHours() << 11) | (ah.getMinutes() << 5) | (ah.getSeconds() >> 1), DIA = ((ah.getFullYear() - 1980) << 9) | ((ah.getMonth() + 1) << 5) | ah.getDate();
    var partes = [], central = [], off = 0, enc = new TextEncoder();
    archivos.forEach(function (a) {
      var nom = enc.encode(a.nombre), d = a.datos, crc = crc32(d);
      var h = new DataView(new ArrayBuffer(30));
      h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true); h.setUint16(10, HORA, true); h.setUint16(12, DIA, true);
      h.setUint32(14, crc, true); h.setUint32(18, d.length, true); h.setUint32(22, d.length, true); h.setUint16(26, nom.length, true);
      partes.push(h, nom, d);
      var c = new DataView(new ArrayBuffer(46));
      c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true);
      c.setUint16(12, HORA, true); c.setUint16(14, DIA, true); c.setUint32(16, crc, true); c.setUint32(20, d.length, true); c.setUint32(24, d.length, true); c.setUint16(28, nom.length, true); c.setUint32(42, off, true);
      central.push(c, nom);
      off += 30 + nom.length + d.length;
    });
    var tam = central.reduce(function (s, x) { return s + x.byteLength; }, 0);
    var fin = new DataView(new ArrayBuffer(22));
    fin.setUint32(0, 0x06054b50, true); fin.setUint16(8, archivos.length, true); fin.setUint16(10, archivos.length, true); fin.setUint32(12, tam, true); fin.setUint32(16, off, true);
    return new Blob(partes.concat(central, [fin]), { type: 'application/zip' });
  }
  $('#btn-zip').onclick = function () {
    var b = this, txt = $('#btn-zip-txt'), i = 0, salida = [];
    b.disabled = true;
    (function sig() {
      if (i >= piezas.length) {
        salida.push({ nombre: 'textos-del-anuncio.csv', datos: new TextEncoder().encode('﻿' + (DATOS.csv || '')) });
        descargar(zip(salida), (lote.cliente || 'cliente') + '_' + (lote.fecha || 'lote') + '_creativos.zip');
        txt.textContent = 'Descargar PNG'; b.disabled = false; return;
      }
      var p = piezas[i]; txt.textContent = 'Preparando ' + (i + 1) + ' / ' + piezas.length;
      aPNG(p.creativo, p.formato, p.lamina).then(function (blob) { return blob.arrayBuffer(); }).then(function (ab) {
        salida.push({ nombre: p.archivo, datos: new Uint8Array(ab) }); i++; sig();
      }).catch(function (e) { txt.textContent = 'Error: ' + e.message; b.disabled = false; });
    })();
  };
  function bajarCSV() { descargar(new Blob(['﻿' + (DATOS.csv || '')], { type: 'text/csv;charset=utf-8' }), 'textos-del-anuncio.csv'); }
  $('#btn-csv').onclick = bajarCSV; $('#btn-csv-2').onclick = bajarCSV;

  /* ---------- Arranque ---------- */

  /* ---------- Competencia y Resultados (competencia.py, medir.py, variar.py) ---------- */
  var INT = DATOS.inteligencia || {};
  function h(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function num(x, d) { return (+x).toFixed(d == null ? 2 : d).replace('.', ','); }
  var NOMBRE_ANG = function (a) { return (F.ANGULOS[a] || a); };
  function barras(lista, otra) {
    var o = {}; (otra || []).forEach(function (x) { o[x.valor] = x.pct; });
    return lista.map(function (x) {
      return '<div class="barrita"><span>' + h(NOMBRE_ANG(x.valor)) + '</span><i><b style="width:' + x.pct + '%"></b>' +
        (otra ? '<em style="width:' + (o[x.valor] || 0) + '%"></em>' : '') + '</i><small>' + x.pct + ' %' + (otra ? ' · ' + (o[x.valor] || 0) + ' %' : '') + '</small></div>';
    }).join('');
  }
  function kpis(lista) { return lista.map(function (k) { return '<div><small>' + k[0] + '</small><b>' + k[1] + '</b></div>'; }).join(''); }
  function abrirCreativo(id) {
    for (var i = 0; i < tarjetas.length; i++) if (tarjetas[i].c.id === id) { cambiarVista('creativos'); abrirCaja(i, 0); return; }
  }
  if (INT.competencia) {
    var C = INT.competencia, ci = C.cifras;
    document.querySelector('#pestanas [data-vista="competencia"]').hidden = false;
    $('#comp-intro').textContent = 'Estudio del ' + fechaLarga(C.fecha) + ' · ' + C.fuente + '. Búsqueda: ' + ((C.busqueda || {}).palabras || []).join(', ') + '.' + (C.nota ? ' ' + C.nota : '');
    $('#comp-kpis').innerHTML = kpis([['Anuncios', ci.anuncios], ['Anunciantes', ci.anunciantes], ['Activos hoy', ci.activos], ['Aguantan +' + ci.dias_para_aguantar + ' días', ci.aguantan], ['Con precio', ci.con_precio]]);
    $('#comp-angulos').innerHTML = barras(C.angulos, C.angulos_de_los_que_aguantan);
    $('#comp-formatos').innerHTML = barras(C.formatos, C.formatos_de_los_que_aguantan);
    var hu = C.huecos || {}, li = [];
    if (hu.nadie_usa && hu.nadie_usa.length) li.push('Nadie anuncia con estos ángulos: <b>' + hu.nadie_usa.map(NOMBRE_ANG).join(', ') + '</b>.');
    if (hu.nosotros_si_ellos_no && hu.nosotros_si_ellos_no.length) li.push('Solo los usamos nosotros: ' + hu.nosotros_si_ellos_no.map(NOMBRE_ANG).join(', ') + '.');
    if (hu.ellos_si_nosotros_no && hu.ellos_si_nosotros_no.length) li.push('Ellos sí y nosotros no: ' + hu.ellos_si_nosotros_no.map(NOMBRE_ANG).join(', ') + '.');
    $('#comp-huecos').innerHTML = li.map(function (x) { return '<li>' + x + '</li>'; }).join('');
    $('#comp-ideas').innerHTML = (C.ideas || []).map(function (x) {
      return '<li><b>' + h(NOMBRE_ANG(x.angulo)) + ' · ' + h(x.gancho) + '</b><span>' + h(x.porque) + '</span>' + (x.basado_en ? '<small>Se basa en ' + x.basado_en.map(h).join(', ') + '</small>' : '') + '</li>';
    }).join('');
    $('#comp-top').innerHTML = C.top.map(function (a) {
      return '<article class="ad"><header><span class="ad-id">' + h(a.id) + '</span><span>' + h(a.anunciante) + '</span></header>' +
        '<p class="ad-gancho">' + h(a.gancho) + '</p><p class="ad-texto">' + h(a.texto || '') + '</p>' +
        '<footer><span class="tag ' + (a.activo ? 'ok' : '') + '">' + (a.activo ? 'Activo' : 'Parado') + ' · ' + a.dias + ' días</span><span class="tag">' + h(a.formato) + '</span><span class="tag">' + h(NOMBRE_ANG(a.angulo)) + '</span>' +
        ((a.versiones || 1) > 1 ? '<span class="tag">' + a.versiones + ' versiones</span>' : '') + (a.oferta ? '<span class="tag">' + h(a.oferta) + '</span>' : '') + '</footer></article>';
    }).join('');
    $('#comp-anunciantes').innerHTML = '<tr><th>Anunciante</th><th>Anuncios</th><th>Activos</th><th>Días de media</th><th>Formatos</th><th>Ángulos</th></tr>' + C.anunciantes.map(function (x) {
      var f = function (o, fn) { return Object.keys(o).map(function (k) { return (fn ? fn(k) : k) + ' ' + o[k]; }).join(' · '); };
      return '<tr><td>' + h(x.nombre) + '</td><td>' + x.anuncios + '</td><td>' + x.activos + '</td><td>' + x.dias_medio + '</td><td>' + h(f(x.formatos)) + '</td><td>' + h(f(x.angulos, NOMBRE_ANG)) + '</td></tr>';
    }).join('');
    $('#comp-aviso').textContent = C.aviso;
  }
  if (INT.resultados) {
    var R = INT.resultados, t = R.total, ta = R.total_anterior, m = R.reglas.moneda;
    document.querySelector('#pestanas [data-vista="resultados"]').hidden = false;
    var dif = function (a, b, menos) { if (!b || b === 0 || a == null || b == null) return ''; var d = Math.round(100 * (a / b - 1)); return ' <small class="' + ((menos ? d < 0 : d > 0) ? 'sube' : 'baja') + '">' + (d > 0 ? '+' : '') + d + ' %</small>'; };
    $('#res-intro').innerHTML = 'Del ' + fechaLarga(R.desde) + ' al ' + fechaLarga(R.hasta) + ', frente a los ' + R.dias + ' días anteriores. Objetivo: ' + num(R.reglas.coste_objetivo) + ' ' + m + ' por resultado.' + (R.demo ? ' <b>Datos de ejemplo (ficticios), no de una cuenta real.</b>' : '');
    $('#res-kpis').innerHTML = kpis([['Gasto', num(t.gasto) + ' ' + m + dif(t.gasto, ta && ta.gasto)], ['Resultados', t.resultados + dif(t.resultados, ta && ta.resultados)],
      ['Coste por resultado', (t.coste ? num(t.coste) + ' ' + m : '—') + dif(t.coste, ta && ta.coste, true)], ['CTR', num(t.ctr) + ' %' + dif(t.ctr, ta && ta.ctr)]]);
    var S = R.serie, W = 900, H2 = 150, mx = Math.max.apply(null, S.map(function (x) { return x.gasto; })) || 1, mr = Math.max.apply(null, S.map(function (x) { return x.resultados; })) || 1, bw = W / S.length;
    $('#res-grafico').innerHTML = '<svg viewBox="0 0 ' + W + ' ' + (H2 + 26) + '" role="img" aria-label="Gasto y resultados por día">' + S.map(function (x, i) {
      var hb = x.gasto / mx * H2, y = H2 - x.resultados / mr * H2, rec = x.dia >= R.desde;
      return '<rect x="' + (i * bw + bw * 0.18) + '" y="' + (H2 - hb) + '" width="' + bw * 0.64 + '" height="' + hb + '" rx="3" class="' + (rec ? 'rec' : '') + '"><title>' + x.dia + ': ' + num(x.gasto) + ' ' + m + ', ' + x.resultados + ' resultados</title></rect>' +
        '<circle cx="' + (i * bw + bw / 2) + '" cy="' + y + '" r="4"></circle><text x="' + (i * bw + bw / 2) + '" y="' + (H2 + 18) + '">' + x.dia.slice(8) + '</text>';
    }).join('') + '</svg><div class="leyenda"><span><i class="l-g"></i>Gasto por día</span><span><i class="l-r"></i>Resultados</span></div>';
    var EST = { ganador: 'Ganador', prometedor: 'Prometedor', flojo: 'Flojo', cansado: 'Cansado', perdedor: 'Perdedor', aprendiendo: 'Aprendiendo' };
    $('#res-anuncios').innerHTML = R.anuncios.map(function (a) {
      var r = a.reciente, ver = a.creativo && buscar(a.creativo) ? '<button class="btn-mini" data-ver="' + h(a.creativo) + '">Ver</button>' : '';
      return '<div class="res-ad e-' + a.estado + '"><header><span class="estado-ad">' + EST[a.estado] + '</span><b>' + h(a.anuncio) + '</b>' + ver + '</header>' +
        '<div class="res-cif"><span>' + num(r.gasto) + ' ' + m + '</span><span>' + r.resultados + ' result.</span><span>' + (r.coste ? num(r.coste) + ' ' + m + '/res.' : '—') + '</span><span>CTR ' + num(r.ctr) + ' %</span><span>frec. ' + num(r.frecuencia, 1) + '</span></div>' +
        '<p>' + h(a.motivo) + '</p></div>';
    }).join('');
    var ACC = { pausar: 'Pausar', escalar: 'Subir presupuesto', variar: 'Variar', esperar: 'Esperar' };
    $('#res-propuestas').innerHTML = R.propuestas.map(function (p) {
      var st = p.estado === 'propuesta' ? '<span class="tag">Pendiente de aprobar</span>' : '<span class="tag ' + (p.estado === 'aprobada' ? 'ok' : '') + '">' + (p.estado === 'aprobada' ? 'Aprobada' : 'Descartada') + ' por ' + h(p.aprobado_por) + '</span>';
      return '<li class="p-' + p.accion + '"><b>' + p.id + ' · ' + ACC[p.accion] + '</b><span>' + h(p.texto) + '</span><small>' + h(p.motivo) + '</small>' + st + '</li>';
    }).join('');
    var V = INT.variaciones;
    if (V) {
      var url = DATOS.demo ? V.galeria_desde_raiz : V.galeria_desde_lote;
      $('#res-variaciones').innerHTML = '<p class="mut">' + V.items.length + ' variaciones, una sola cosa cambiada en cada una, en el lote del ' + fechaLarga(V.lote) + '.</p><ul class="variaciones">' +
        V.items.map(function (v) { return '<li><b>' + h(v.id) + '</b> ' + h(v.variacion) + '</li>'; }).join('') + '</ul>' +
        (V.hecha ? '<a class="btn" href="' + h(url) + '" target="_blank" rel="noopener">Abrir el lote de variaciones</a>' : '');
    } else $('#res-variaciones').innerHTML = '<p class="mut">Aún no hay variaciones: python3 herramientas/variar.py clientes/&lt;cliente&gt;</p>';
    $('#res-aviso').textContent = R.aviso;
    $('#res-anuncios').addEventListener('click', function (e) { var b = e.target.closest('[data-ver]'); if (b) abrirCreativo(b.dataset.ver); });
  }
  /* ---------- Vídeos 9:16 (video.py) ---------- */
  var VID = DATOS.videos;
  if (VID && VID.items && VID.items.length) {
    var base = DATOS.demo ? VID.desde_raiz : VID.desde_lote;
    document.querySelector('#pestanas [data-vista="videos"]').hidden = false;
    var conIA = VID.items.filter(function (v) { return v.ia; }).length;
    $('#vid-intro').textContent = VID.items.length + ' vídeos 9:16, cada uno a partir de un anuncio de la competencia que funciona. El logo, las letras y el precio los pone la fábrica con el kit de la marca.' +
      (conIA ? ' ' + conIA + ' llevan planos hechos con IA: lo dice su ficha.' : '');
    $('#vid-pagina').href = base + VID.pagina;
    $('#videos-g').innerHTML = VID.items.map(function (v) {
      return '<article class="video-g"><div class="video-marco"><video controls playsinline preload="none"' + (v.portada ? ' poster="' + h(base + v.portada) + '"' : '') + ' src="' + h(base + v.archivo) + '"></video></div>' +
        '<div class="video-info"><header><span class="ad-id">' + h(v.id) + '</span><span>' + h(NOMBRE_ANG(v.angulo)) + '</span>' + (v.segundos ? '<span class="mut">' + num(v.segundos, 0) + ' s</span>' : '') +
        (v.ia ? '<span class="tag">Con planos de IA</span>' : '') + '</header>' +
        '<p class="video-texto">' + h(v.texto_principal) + '</p>' +
        '<p class="mut"><b>' + h(v.titular) + '</b>' + (v.cta ? ' · ' + h(v.cta) : '') + '</p>' +
        (v.idea ? '<details><summary>De dónde sale</summary><p class="mut">' + h(v.idea) + (v.referencia ? ' (anuncios ' + h(v.referencia) + ')' : '') + '</p></details>' : '') +
        '<a class="btn-mini" href="' + h(base + v.archivo) + '" download>Descargar MP4</a></div></article>';
    }).join('');
  }
  document.body.dataset.vista = 'creativos';
  cabecera(); pintarFiltros(); crearTarjetas(); colocar(); pintarTabla(); pintarRevision();
  fuentesListas().then(function () { colocar(); generar(!!DATOS.demo); });
  if (qs.get('vista')) cambiarVista(qs.get('vista'));
})();
