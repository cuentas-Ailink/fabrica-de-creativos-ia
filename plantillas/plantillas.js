/* Fábrica de creativos · las plantillas.
   Cada plantilla es una composición distinta que se adapta a cada formato.
   Lo usan la galería, la demo y el render a PNG (el mismo código en los tres sitios).
   Uso: Fabrica.preparar(datos) y después Fabrica.crear(creativo, formato, lamina) → elemento. */
(function () {
  'use strict';

  var FORMATOS = {
    cuadrado: { w: 1080, h: 1080, nombre: 'Cuadrado', medida: '1080 × 1080' },
    vertical: { w: 1080, h: 1350, nombre: 'Vertical', medida: '1080 × 1350' },
    historia: { w: 1080, h: 1920, nombre: 'Historia / reel', medida: '1080 × 1920' },
    carrusel: { w: 1080, h: 1080, nombre: 'Carrusel', medida: '5 × 1080 × 1080' }
  };

  var ANGULOS = {
    'dolor': 'Dolor',
    'oferta': 'Precio y oferta',
    'prueba-social': 'Prueba social',
    'objecion': 'Objeción',
    'urgencia': 'Urgencia honesta',
    'antes-despues': 'Antes y después',
    'testimonio': 'Testimonio',
    'comparativa': 'Comparativa',
    'como-funciona': 'Cómo funciona',
    'faq': 'Preguntas frecuentes'
  };

  var D = { kit: null, temas: null, fotos: {}, grano: '', logo: '' };

  /* ---------- utilidades ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  // *palabra* → color de acento (nunca cursiva). Salto de línea con \n.
  function t(s) { return esc(s).replace(/\*([^*]+)\*/g, '<span class="m">$1</span>').replace(/\n/g, '<br>'); }
  function hex(h) { h = h.replace('#', ''); if (h.length === 3) h = h.replace(/./g, '$&$&'); return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mezcla(a, b, k) {
    var x = hex(a), y = hex(b);
    return '#' + x.map(function (v, i) { var c = Math.round(v * k + y[i] * (1 - k)); return (c < 16 ? '0' : '') + c.toString(16); }).join('');
  }
  function color(v) {
    var c = D.kit.colores;
    if (Array.isArray(v)) return mezcla(c[v[0]], c[v[1]], v[2]);
    return c[v];
  }
  function lum(h) { return hex(h).map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }).reduce(function (s, x, i) { return s + x * [0.2126, 0.7152, 0.0722][i]; }, 0); }
  function contraste(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function mejor(fondo, roles) { var c = D.kit.colores; return roles.map(function (r) { return c[r]; }).sort(function (a, b) { return contraste(b, fondo) - contraste(a, fondo); })[0]; }
  // Mismas reglas que revisar_lote.py: el texto siempre elige el color que más contraste da.
  function tema(nombre) {
    var r = D.temas[nombre] || D.temas.claro, c = D.kit.colores, o = {};
    o.bg = color(r.bg);
    o.tx = r.tx === 'auto' ? mejor(o.bg, ['claro', 'texto']) : color(r.tx);
    o.sub = Array.isArray(r.sub) && r.sub[0] === 'auto' ? mezcla(o.tx, o.bg, r.sub[1]) : color(r.sub);
    if (Array.isArray(r.ac) && r.ac[0] === 'elige') {
      var cand = r.ac.slice(1), ok = cand.filter(function (k) { return contraste(c[k], o.bg) >= 3; });
      o.ac = ok.length ? c[ok[0]] : mejor(o.bg, cand);
    } else o.ac = color(r.ac);
    o.sac = r.sac === 'auto' ? mejor(o.ac, ['claro', 'texto']) : color(r.sac);
    o.ln = Array.isArray(r.ln) && r.ln[0] === 'auto' ? mezcla(o.tx, o.bg, r.ln[1]) : color(r.ln);
    o.sf = color(r.sf);
    return o;
  }

  var I = {
    flecha: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M14 6l6 6-6 6"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M7.5 12.4l3 3 6-6.4"/></svg>',
    mas: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><path d="M12 7.5v9M7.5 12h9"/></svg>',
    si: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    no: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 12h12"/></svg>',
    estrella: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.6l2.9 6.1 6.6.8-4.9 4.6 1.3 6.6L12 17.4l-5.9 3.3 1.3-6.6-4.9-4.6 6.6-.8z"/></svg>'
  };
  function estrellas(n) { var s = ''; for (var i = 0; i < (n || 5); i++) s += I.estrella; return '<div class="estrellas">' + s + '</div>'; }
  function logo() { return '<div class="logo">' + D.logo + '</div>'; }
  function cta(texto, linea) {
    if (!texto) return '';
    return '<span class="' + (linea ? 'cta-linea' : 'cta') + '" data-campo="cta">' + esc(texto) + I.flecha + '</span>';
  }
  function fit(etiqueta, clase, campo, max, html, min) {
    return '<' + etiqueta + ' class="' + clase + '" data-campo="' + campo + '" data-fit="' + max + '"' + (min ? ' data-min="' + min + '"' : '') + '>' + html + '</' + etiqueta + '>';
  }

  /* ---------- huecos de foto: foto real del cliente o ilustración con la marca ---------- */
  function motivo(nombre) {
    var c = D.kit.colores, tx = c.texto, cl = c.claro, sf = c.superficie, fo = c.fondo, pr = c.primario, se = c.secundario, ac = c.acento;
    var a = '<svg viewBox="0 0 1000 1000" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">';
    switch (nombre) {
      case 'reformer':
        return a + '<rect width="1000" height="1000" fill="' + sf + '"/>' +
          '<path d="M560 520V250a150 150 0 0 1 300 0v270z" fill="' + cl + '" opacity=".75"/>' +
          '<path d="M560 520L420 1000h560L860 520z" fill="' + cl + '" opacity=".28"/>' +
          '<rect y="700" width="1000" height="300" fill="' + mezcla(sf, tx, .9) + '"/>' +
          '<ellipse cx="500" cy="712" rx="420" ry="16" fill="' + tx + '" opacity=".14"/>' +
          '<g fill="none" stroke="' + tx + '" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">' +
          '<rect x="110" y="590" width="780" height="34" rx="17"/>' +
          '<path d="M150 624v76M850 624v76M500 624v76"/>' +
          '<rect x="340" y="546" width="250" height="44" rx="10" fill="' + cl + '"/>' +
          '<path d="M350 546c-4-30 6-48 34-52h34"/><path d="M560 546v-52M590 546v-52"/>' +
          '<path d="M190 590L232 410"/><path d="M200 410h64"/>' +
          '<path d="M232 604l12-12 12 12 12-12 12 12 12-12 12 12 12-12 12 12 12-12 12 12 12-12 12 12 12-12"/>' +
          '<path d="M860 590V400M860 420L600 512M860 440L612 520"/></g>' +
          '<circle cx="232" cy="410" r="13" fill="' + pr + '"/></svg>';
      case 'esfera':
        return a + '<rect width="1000" height="1000" fill="' + ac + '"/>' +
          '<rect y="690" width="1000" height="310" fill="' + mezcla(ac, tx, .86) + '"/>' +
          '<ellipse cx="520" cy="704" rx="250" ry="22" fill="' + tx + '" opacity=".18"/>' +
          '<circle cx="520" cy="470" r="236" fill="' + pr + '"/>' +
          '<path d="M300 420c120 60 320 60 440 0" fill="none" stroke="' + cl + '" stroke-width="4" opacity=".55"/>' +
          '<circle cx="806" cy="642" r="52" fill="' + se + '"/>' +
          '<circle cx="180" cy="260" r="90" fill="none" stroke="' + tx + '" stroke-width="4" opacity=".5"/></svg>';
      case 'ondas':
        var o = ''; for (var i = 0; i < 8; i++) { var r = 90 + i * 62; o += '<path d="M' + (500 - r) + ' 1000V' + (980 - r * .2) + 'a' + r + ' ' + r + ' 0 0 1 ' + (2 * r) + ' 0V1000" fill="none" stroke="' + cl + '" stroke-width="4" opacity="' + (0.9 - i * 0.09).toFixed(2) + '"/>'; }
        return a + '<rect width="1000" height="1000" fill="' + se + '"/>' + o +
          '<circle cx="500" cy="300" r="70" fill="' + ac + '"/></svg>';
      case 'ventana':
        return a + '<rect width="1000" height="1000" fill="' + fo + '"/>' +
          '<path d="M310 640V300a190 190 0 0 1 380 0v340z" fill="' + cl + '"/>' +
          '<path d="M310 640L120 1000h840L690 640z" fill="' + cl + '" opacity=".55"/>' +
          '<g stroke="' + tx + '" stroke-width="4" fill="none" opacity=".75"><path d="M310 640V300a190 190 0 0 1 380 0v340z"/><path d="M500 110v530M310 420h380"/></g>' +
          '<rect y="640" width="1000" height="6" fill="' + tx + '" opacity=".35"/>' +
          '<path d="M210 640c-10-90 10-160 60-220M230 520c-40-30-80-30-110-10M250 470c30-40 70-50 110-40" fill="none" stroke="' + se + '" stroke-width="6" stroke-linecap="round"/>' +
          '<rect x="180" y="600" width="90" height="70" rx="8" fill="' + pr + '"/></svg>';
      case 'arcos':
      default:
        return a + '<rect width="1000" height="1000" fill="' + sf + '"/>' +
          '<path d="M180 1000V470a320 320 0 0 1 640 0v530z" fill="' + fo + '"/>' +
          '<path d="M290 1000V520a210 210 0 0 1 420 0v480z" fill="' + cl + '"/>' +
          '<circle cx="500" cy="560" r="120" fill="' + pr + '"/>' +
          '<rect y="800" width="1000" height="200" fill="' + mezcla(sf, tx, .9) + '"/>' +
          '<path d="M180 470a320 320 0 0 1 640 0" fill="none" stroke="' + tx + '" stroke-width="4" opacity=".4"/></svg>';
    }
  }
  function hueco(cre, clase, estilo) {
    var dentro;
    var f = cre.foto && D.fotos[cre.foto];
    if (f) dentro = '<img alt="" src="' + f + '">';
    else dentro = motivo(cre.motivo || 'arcos');
    return '<div class="' + (clase || 'foto') + '"' + (estilo ? ' style="' + estilo + '"' : '') + '>' + dentro +
      (D.grano ? '<div class="grano" style="background-image:url(' + D.grano + ')"></div>' : '') + '</div>';
  }

  /* ---------- las composiciones ---------- */
  var P = {};

  P['tipografica'] = function (d, f, tm) {
    return '<svg class="deco anillo" viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="49.6" stroke="' + tm.ln + '" stroke-width=".25"/><circle cx="50" cy="50" r="34" stroke="' + tm.ln + '" stroke-width=".25"/></svg>' +
      '<div class="pad"><div class="fila">' + logo() + (d.antetitulo ? '<span class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</span>' : '') + '</div>' +
      '<div class="fitbox fin">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 190 : 168, t(d.titular)) + '</div>' +
      '<div class="regla"></div><div class="fila base">' + (d.subtitulo ? '<p class="sub" data-campo="subtitulo">' + t(d.subtitulo) + '</p>' : '<span></span>') + cta(d.cta, true) + '</div></div>';
  };

  P['foto-franja'] = function (d, f, tm, cre) {
    return hueco(cre) + '<div class="sello">' + logo() + '</div>' +
      '<div class="franja"><div class="fitbox fin">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 118 : 96, t(d.titular)) + '</div>' +
      '<div class="fila" style="align-items:flex-end">' + (d.subtitulo ? '<p class="sub" data-campo="subtitulo" style="max-width:560px">' + t(d.subtitulo) + '</p>' : '<span></span>') + cta(d.cta) + '</div></div>';
  };

  P['arco'] = function (d, f, tm, cre) {
    var linea = f === 'cuadrado' ? 'left:64px;top:60px;bottom:-20px;width:470px' : (f === 'vertical' ? 'left:50%;transform:translateX(-50%);top:72px;height:660px;width:680px' : 'left:50%;transform:translateX(-50%);top:228px;height:804px;width:744px');
    return '<div class="arco-linea" style="' + linea + '"></div>' + hueco(cre, 'arco') +
      '<div class="pad">' + (f === 'cuadrado' ? logo() : '') + (d.antetitulo ? '<span class="ante" data-campo="antetitulo" style="margin-top:' + (f === 'cuadrado' ? '56px' : '0') + '">' + esc(d.antetitulo) + '</span>' : '') +
      '<div class="fitbox ' + (f === 'cuadrado' ? 'medio' : 'ini') + '">' + fit('h1', 'serif tit', 'titular', f === 'cuadrado' ? 100 : 104, t(d.titular)) + '</div>' +
      (d.subtitulo ? '<p class="sub" data-campo="subtitulo" style="margin-bottom:40px">' + t(d.subtitulo) + '</p>' : '') + cta(d.cta) +
      (f !== 'cuadrado' ? '<div style="margin-top:56px">' + logo() + '</div>' : '') + '</div>';
  };

  P['testimonio'] = function (d, f) {
    var ini = (d.nombre || '?').trim().charAt(0).toUpperCase();
    return '<div class="comillas">«</div><div class="pad">' + estrellas(d.estrellas) +
      '<div class="fitbox ini">' + fit('p', 'serif cita', 'cita', f === 'historia' ? 96 : 84, t(d.cita)) + '</div>' +
      '<div class="fila"><div class="autor"><div class="inicial">' + esc(ini) + '</div><div><div class="nombre" data-campo="nombre">' + esc(d.nombre) + '</div><div class="detalle" data-campo="detalle">' + esc(d.detalle || '') + '</div></div></div>' + logo() + '</div></div>';
  };

  P['precio'] = function (d, f) {
    var partes = String(d.precio).split(' ');
    return '<div class="disco"></div><div class="pad">' + '<div class="fila">' + logo() + '</div>' +
      '<p class="ante" data-campo="antetitulo" style="margin-top:' + (f === 'cuadrado' ? 36 : 56) + 'px">' + esc(d.antetitulo || '') + '</p>' +
      fit('h2', 'serif producto', 'producto', 76, t(d.producto)).replace('data-fit', 'data-nofit') +
      '<div class="fitbox medio">' + fit('div', 'precio', 'precio', f === 'historia' ? 560 : (f === 'vertical' ? 440 : 400), '<span class="n">' + esc(partes[0]) + '</span><span class="u">' + esc(d.unidad || '€') + '</span>', 180) + '</div>' +
      (d.detalle ? '<p class="detalle" data-campo="detalle">' + t(d.detalle) + '</p>' : '') +
      (d.condiciones ? '<p class="cond" data-campo="condiciones">' + t(d.condiciones) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['beneficios'] = function (d, f) {
    var items = (d.puntos || []).map(function (p) { return '<div class="item">' + I.check + '<span>' + t(p) + '</span></div>'; }).join('');
    return '<div class="pad"><div class="fila">' + logo() + (d.antetitulo ? '<span class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</span>' : '') + '</div>' +
      '<div class="cab">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 120 : 104, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      '<div class="fitbox medio">' + fit('div', 'lista', 'puntos', f === 'historia' ? 52 : 40, items, 26) + '</div>' + cta(d.cta) + '</div>';
  };

  P['antes-despues'] = function (d, f) {
    function lado(x, cl) {
      var l = (x.puntos || []).map(function (p) { return '<div>' + t(p) + '</div>'; }).join('');
      return '<div class="mitad ' + cl + '"><div class="et">' + esc(x.etiqueta) + '</div><div class="h" data-campo="' + cl + '-titulo">' + t(x.titulo) + '</div>' +
        '<div class="fitbox ini">' + fit('div', 'lis', cl + '-puntos', f === 'cuadrado' ? 34 : 42, l, 24) + '</div></div>';
    }
    return lado(d.antes, 'a') + lado(d.despues, 'b') + '<div class="bisagra">' + I.flecha + '</div><div class="marca">' + logo() + '</div>';
  };

  P['pregunta'] = function (d, f) {
    return '<div class="interrogacion">?</div><div class="pad">' + logo() +
      '<div class="fitbox fin">' + fit('h1', 'serif tit', 'pregunta', f === 'historia' ? 124 : 112, t(d.pregunta)) + '</div>' +
      '<p class="resp" data-campo="respuesta">' + t(d.respuesta) + '</p>' + cta(d.cta) + '</div>';
  };

  P['comparativa'] = function (d, f) {
    var c = d.columnas || ['Nosotros', 'Otros'];
    var filas = '<div class="fila-t cabecera"><div></div><div class="yo">' + esc(c[0]) + '</div><div class="otro">' + esc(c[1]) + '</div></div>' +
      (d.filas || []).map(function (r) {
        return '<div class="fila-t"><div class="crit">' + t(r[0]) + '</div><div class="yo">' + I.si + t(r[1]) + '</div><div class="otro">' + I.no + t(r[2]) + '</div></div>';
      }).join('');
    return '<div class="pad"><div class="fila">' + logo() + '</div><div class="cab">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 104 : 88, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      '<div class="fitbox medio">' + fit('div', 'tabla', 'filas', f === 'historia' ? 40 : 35, '<div class="columna"></div>' + filas, 22) + '</div>' +
      (d.nota ? '<p class="sub" style="font-size:26px;margin-bottom:34px" data-campo="nota">' + t(d.nota) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['pasos'] = function (d, f) {
    var ps = (d.pasos || []).map(function (p, i) { return '<div class="paso"><div class="num">0' + (i + 1) + '</div><div><div class="pt">' + t(p.titulo) + '</div><div class="px">' + t(p.texto) + '</div></div></div>'; }).join('');
    return '<div class="pad"><div class="fila">' + logo() + (d.antetitulo ? '<span class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</span>' : '') + '</div>' +
      '<div class="cab">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 112 : 96, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      '<div class="fitbox medio">' + fit('div', 'pasos', 'pasos', f === 'historia' ? 46 : 36, ps, 22) + '</div>' + cta(d.cta) + '</div>';
  };

  P['faq'] = function (d, f) {
    var qs = (d.preguntas || []).map(function (q) { return '<div class="q"><div class="qp">' + I.mas + '<span>' + t(q.p) + '</span></div><div class="qr">' + t(q.r) + '</div></div>'; }).join('');
    return '<div class="pad"><div class="fila">' + logo() + '</div><div class="cab">' + fit('h1', 'serif tit', 'titular', f === 'historia' ? 110 : 92, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      '<div class="fitbox medio">' + fit('div', 'qs', 'preguntas', f === 'historia' ? 44 : 36, qs, 22) + '</div>' + cta(d.cta) + '</div>';
  };

  P['horarios'] = function (d, f) {
    var gs = (d.grupos || []).map(function (g) {
      var p = '', tot = g.total || 6;
      for (var i = 0; i < tot; i++) p += '<i class="' + (i < tot - g.quedan ? 'o' : 'l') + '"></i>';
      return '<div class="slot"><div class="izq"><div class="dia">' + esc(g.dias) + ' · ' + esc(g.tipo) + '</div><div class="hora">' + esc(g.hora) + '</div></div>' +
        '<div class="plazas"><span class="puntos">' + p + '</span><span>' + (g.quedan === 1 ? 'Queda 1' : 'Quedan ' + g.quedan) + '</span></div></div>';
    }).join('');
    return '<div class="pad"><div class="fila">' + logo() + (d.antetitulo ? '<span class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</span>' : '') + '</div>' +
      '<div class="cab">' + fit('h1', 'serif tit', 'titular', f === 'cuadrado' ? 88 : 100, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      '<div class="fitbox medio">' + fit('div', 'grid', 'grupos', f === 'historia' ? 44 : 34, gs, 20) + '</div>' +
      (d.nota ? '<p class="nota" data-campo="nota">' + t(d.nota) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['dato'] = function (d, f, tm) {
    return '<svg class="deco anillos" viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="49.7" stroke="' + tm.ln + '" stroke-width=".3"/><circle cx="50" cy="50" r="36" stroke="' + tm.ln + '" stroke-width=".3"/><circle cx="50" cy="50" r="22" stroke="' + tm.ln + '" stroke-width=".3"/></svg>' +
      '<div class="pad"><div class="fila">' + logo() + (d.antetitulo ? '<span class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</span>' : '') + '</div>' +
      '<div class="fitbox fin"><div class="cifra" data-campo="cifra">' + esc(d.cifra) + (d.de ? '<span class="de">' + esc(d.de) + '</span>' : '') + '</div>' +
      fit('h1', 'serif tit', 'titular', 70, t(d.titular)).replace('data-fit', 'data-nofit') + '</div>' +
      (d.estrellas ? estrellas(d.estrellas) : '') + (d.texto ? '<p class="txt" data-campo="texto">' + t(d.texto) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['carrusel'] = function (d, f, tm, cre, lam) {
    var L = d.laminas || [], x = L[lam] || {}, n = L.length || 5;
    var pano = '<svg class="panorama" style="left:' + (-lam * 1080) + 'px" viewBox="0 0 5400 1080" fill="none">' +
      '<path d="M-20 470C700 470 820 190 1500 190S2400 520 3000 520 3900 170 4500 170 5100 430 5420 430" stroke="' + tm.ac + '" stroke-width="3"/>' +
      '<circle cx="1500" cy="190" r="16" fill="' + tm.ac + '"/><circle cx="3000" cy="520" r="16" fill="' + tm.ac + '"/><circle cx="4500" cy="170" r="16" fill="' + tm.ac + '"/>' +
      '<circle cx="760" cy="200" r="150" stroke="' + tm.ln + '" stroke-width="2"/><circle cx="5040" cy="880" r="230" stroke="' + tm.ln + '" stroke-width="2"/></svg>';
    var pag = '<span class="pag">' + (lam + 1) + ' / ' + n + '</span>';
    var cuerpo;
    if (x.tipo === 'portada') {
      cuerpo = '<div class="fila">' + logo() + pag + '</div><div class="fitbox fin">' + fit('h1', 'serif tit', 'titular', 132, t(x.titular)) + '</div>' +
        '<div class="fila"><p class="sub" data-campo="subtitulo" style="max-width:600px">' + t(x.subtitulo || '') + '</p><span class="desliza">Desliza' + I.flecha + '</span></div>';
    } else if (x.tipo === 'cierre') {
      cuerpo = '<div class="fila">' + logo() + pag + '</div><div class="fitbox medio">' + fit('h1', 'serif tit', 'titular', 120, t(x.titular)) + '</div>' +
        (x.texto ? '<p class="lx" data-campo="texto" style="margin-bottom:44px">' + t(x.texto) + '</p>' : '') + cta(x.cta);
    } else {
      cuerpo = '<div class="fila"><span class="num">' + esc(x.numero || ('0' + lam)) + '</span>' + pag + '</div><div class="fitbox fin">' + fit('h2', 'serif lt', 'titular', 92, t(x.titular)) + '</div>' +
        '<p class="lx" data-campo="texto">' + t(x.texto || '') + '</p>';
    }
    return pano + '<div class="pad">' + cuerpo + '</div>';
  };

  var FONDO_POR_DEFECTO = { 'tipografica': 'primario', 'foto-franja': 'lino', 'arco': 'claro', 'testimonio': 'secundario', 'precio': 'claro', 'beneficios': 'oscuro',
    'antes-despues': 'claro', 'pregunta': 'claro', 'comparativa': 'lino', 'pasos': 'secundario', 'faq': 'oscuro', 'horarios': 'lino', 'dato': 'primario', 'carrusel': 'claro' };

  var NOMBRES = { 'tipografica': 'Tipográfica grande', 'foto-franja': 'Foto + franja', 'arco': 'Foto en arco', 'testimonio': 'Testimonio con estrellas', 'precio': 'Oferta con precio',
    'beneficios': 'Lista de beneficios', 'antes-despues': 'Antes / después', 'pregunta': 'Pregunta', 'comparativa': 'Comparativa', 'pasos': '3 pasos', 'faq': 'Preguntas frecuentes',
    'horarios': 'Horarios con plazas', 'dato': 'Dato grande', 'carrusel': 'Carrusel de 5 láminas' };

  /* ---------- crear y ajustar ---------- */
  function crear(cre, formato, lamina) {
    var F = FORMATOS[formato], tm = tema(cre.fondo || FONDO_POR_DEFECTO[cre.plantilla] || 'claro');
    var el = document.createElement('div');
    el.className = 'pz f-' + (formato === 'carrusel' ? 'lamina' : formato) + ' p-' + cre.plantilla;
    el.style.cssText = 'width:' + F.w + 'px;height:' + F.h + 'px;--bg:' + tm.bg + ';--tx:' + tm.tx + ';--sub:' + tm.sub + ';--ac:' + tm.ac + ';--sac:' + tm.sac + ';--ln:' + tm.ln + ';--sf:' + tm.sf +
      ';--f-tit:' + D.kit.fuentes.titulares + ';--f-txt:' + D.kit.fuentes.texto + ';--fv-tit:' + (D.kit.fuentes.ajustes_titulares || '"opsz" 144');
    var fn = P[cre.plantilla];
    el.innerHTML = fn ? fn(cre.imagen || {}, formato, tm, cre, lamina || 0) : '<div class="pad"><h1 class="serif">Plantilla desconocida: ' + esc(cre.plantilla) + '</h1></div>';
    el.dataset.id = cre.id; el.dataset.formato = formato; el.dataset.lamina = lamina || 0;
    return el;
  }

  // Reduce el tamaño de letra de cada bloque hasta que cabe en su hueco. Devuelve lo que ha tenido que encoger.
  function ajustar(el) {
    var out = [];
    el.querySelectorAll('[data-fit]').forEach(function (n) {
      var max = +n.dataset.fit, min = +(n.dataset.min || Math.round(max * 0.5)), caja = n.parentElement;
      function cabe(s) { n.style.fontSize = s + 'px'; return n.scrollHeight <= caja.clientHeight + 1 && n.scrollWidth <= caja.clientWidth + 1; }
      var mejor = max;
      if (!cabe(max)) {
        var lo = min, hi = max; mejor = min;
        for (var i = 0; i < 14; i++) { var m = (lo + hi) / 2; if (cabe(m)) { mejor = m; lo = m; } else hi = m; }
      }
      mejor = Math.floor(mejor);
      var ok = cabe(mejor);
      out.push({ campo: n.dataset.campo, escala: +(mejor / max).toFixed(2), desborda: !ok });
    });
    // Comparativa: la columna resaltada se coloca sobre la columna de «nosotros».
    el.querySelectorAll('.tabla').forEach(function (tb) {
      var c = tb.querySelector('.columna'), yo = tb.querySelector('.cabecera .yo');
      if (c && yo) { c.style.left = (yo.offsetLeft) + 'px'; c.style.width = yo.offsetWidth + 'px'; }
    });
    return out;
  }

  // Comprueba en las historias que ningún texto cae en las zonas que tapan el nombre y el botón.
  function zonasHistoria(el) {
    if (el.dataset.formato !== 'historia') return [];
    var r0 = el.getBoundingClientRect(), k = r0.width / 1080, malos = [];
    el.querySelectorAll('[data-campo]').forEach(function (n) {
      var r = n.getBoundingClientRect(); if (!r.height) return;
      var top = (r.top - r0.top) / k, bot = (r.bottom - r0.top) / k;
      if (top < 230 || bot > 1920 - 320) malos.push(n.dataset.campo);
    });
    return malos;
  }

  function piezas(lote) {
    var out = [];
    (lote.creativos || []).forEach(function (c) {
      (c.formatos || []).forEach(function (f) {
        var n = f === 'carrusel' ? ((c.imagen && c.imagen.laminas) || []).length : 1;
        for (var l = 0; l < n; l++) out.push({ creativo: c, formato: f, lamina: l, laminas: n, archivo: archivo(c, f, l, n) });
      });
    });
    return out;
  }
  function archivo(c, f, l, n) { return f + '/' + c.id + '_' + c.angulo + (n > 1 ? '_' + (l + 1) : '') + '.png'; }

  window.Fabrica = {
    FORMATOS: FORMATOS, ANGULOS: ANGULOS, NOMBRES: NOMBRES, PLANTILLAS: Object.keys(P),
    preparar: function (datos) { D.kit = datos.kit; D.temas = datos.temas; D.fotos = datos.fotos || {}; D.grano = datos.grano || ''; D.logo = datos.logo || ''; },
    crear: crear, ajustar: ajustar, zonasHistoria: zonasHistoria, piezas: piezas, archivo: archivo, tema: tema, motivo: motivo, esc: esc
  };
})();
