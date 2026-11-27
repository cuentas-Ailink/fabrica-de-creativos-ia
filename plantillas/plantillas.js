/* Fábrica de creativos · las plantillas.
   Cada plantilla es una composición distinta que se adapta a cada formato y al «estilo» del kit de marca
   (pesos, alineación, esquinas, botón, grafismo y tratamiento de foto): así las piezas de una barbería no se
   parecen a las de un estudio de pilates aunque usen la misma plantilla.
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

  // Medidas de arquitectura-de-conversion (las mismas que mira revisar_lote.py).
  var REGLAS = { texto_min_px: 30, palabras: 20, area: 0.20, zona_arriba: 250, zona_abajo: 340 };

  var D = { kit: null, temas: null, fotos: {}, focos: {}, alts: {}, logo: '', simbolo: '' };
  var UID = 0;

  /* ---------- utilidades ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  // *palabra* → color de marca (nunca cursiva). Salto de línea con \n.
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
  function lumRGB(x) { return x.map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }).reduce(function (s, v, i) { return s + v * [0.2126, 0.7152, 0.0722][i]; }, 0); }
  function lum(h) { return lumRGB(hex(h)); }
  function contraste(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function mejor(fondo, roles) { var c = D.kit.colores; return roles.map(function (r) { return c[r]; }).filter(Boolean).sort(function (a, b) { return contraste(b, fondo) - contraste(a, fondo); })[0]; }
  function elige(fondo, cand, minimo, distinto) {
    var c = D.kit.colores, ok = cand.filter(function (k) { return c[k] && c[k] !== distinto && contraste(c[k], fondo) >= minimo; });
    return ok.length ? c[ok[0]] : mejor(fondo, cand);
  }
  // Mismas reglas que revisar_lote.py: el texto siempre elige el color que más contraste da.
  function tema(nombre) {
    var r = D.temas[nombre] || D.temas.claro, o = {};
    o.bg = color(r.bg);
    o.tx = r.tx === 'auto' ? mejor(o.bg, ['claro', 'texto']) : color(r.tx);
    o.sub = Array.isArray(r.sub) && r.sub[0] === 'auto' ? mezcla(o.tx, o.bg, r.sub[1]) : color(r.sub);
    o.ac = Array.isArray(r.ac) && r.ac[0] === 'elige' ? elige(o.bg, r.ac.slice(1), 3) : color(r.ac);
    o.sac = r.sac === 'auto' ? mejor(o.ac, ['claro', 'texto']) : color(r.sac);
    o.mk = Array.isArray(r.mk) && r.mk[0] === 'elige' ? elige(o.bg, r.mk.slice(1), 3, o.ac) : o.tx;
    o.ln = Array.isArray(r.ln) && r.ln[0] === 'auto' ? mezcla(o.tx, o.bg, r.ln[1]) : color(r.ln);
    o.sf = color(r.sf);
    return o;
  }
  function E() { return D.kit.estilo; }

  var I = {
    flecha: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="square"><path d="M4 12h15M13 6l6 6-6 6"/></svg>',
    si: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="square"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    no: '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="square"><path d="M6 12h12"/></svg>',
    estrella: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.6l2.9 6.1 6.6.8-4.9 4.6 1.3 6.6L12 17.4l-5.9 3.3 1.3-6.6-4.9-4.6 6.6-.8z"/></svg>'
  };
  function estrellas(n) { if (!n) return ''; var s = ''; for (var i = 0; i < n; i++) s += I.estrella; return '<div class="estrellas">' + s + '</div>'; }
  function logo() { return '<div class="logo">' + D.logo + '</div>'; }
  // La única llamada a la acción de la pieza (data-cta: la cuenta la revisión).
  function cta(texto) {
    if (!texto) return '';
    return '<span class="cta" data-cta="1" data-campo="cta"><span>' + esc(texto) + '</span>' + (E().boton === 'subrayado' ? '' : I.flecha) + '</span>';
  }
  function fit(etiqueta, clase, campo, max, html, min) {
    /* ¿ y ¡ bajan de la línea: con interlineados muy cerrados chocan con la línea de abajo */
    if (/[¿¡]/.test(html)) clase += ' signos';
    return '<' + etiqueta + ' class="' + clase + '" data-campo="' + campo + '" data-fit="' + max + '"' + (min ? ' data-min="' + min + '"' : '') + '>' + html + '</' + etiqueta + '>';
  }
  function fijo(etiqueta, clase, campo, html) { return '<' + etiqueta + ' class="' + clase + '" data-campo="' + campo + '">' + html + '</' + etiqueta + '>'; }
  function ante(d) { return d.antetitulo ? '<p class="ante" data-campo="antetitulo">' + esc(d.antetitulo) + '</p>' : ''; }
  function sub(d, campo) { campo = campo || 'subtitulo'; return d[campo] ? '<p class="sub" data-campo="' + campo + '">' + t(d[campo]) + '</p>' : ''; }

  /* ---------- grafismo de la marca (sale del kit: plazas, patron, reticula, bandas, simbolo o ninguno) ---------- */
  function barras(n, llenas, w, h, gap) {
    var bw = (w - gap * (n - 1)) / n, s = '';
    for (var i = 0; i < n; i++) {
      var x = (i * (bw + gap)).toFixed(1);
      s += i < llenas ? '<rect x="' + x + '" y="0" width="' + bw.toFixed(1) + '" height="' + h + '" fill="currentColor"/>'
        : '<rect x="' + (+x + 2) + '" y="2" width="' + (bw - 4).toFixed(1) + '" height="' + (h - 4) + '" fill="none" stroke="currentColor" stroke-width="4"/>';
    }
    return '<svg viewBox="0 0 ' + w + ' ' + h + '" width="' + w + '" height="' + h + '">' + s + '</svg>';
  }
  function patron(tipo, tam) {
    var id = 'gp' + (++UID), p;
    if (tipo === 'patron') p = '<path d="M0 0h' + tam / 2 + 'v' + tam / 2 + 'H0z" fill="currentColor"/><path d="M' + tam + ' ' + tam / 2 + 'a' + tam / 2 + ' ' + tam / 2 + ' 0 0 0-' + tam / 2 + ' ' + tam / 2 + 'h' + tam / 2 + 'z" fill="currentColor"/>';
    else if (tipo === 'reticula') p = '<path d="M0 .75H' + tam + 'M.75 0V' + tam + '" stroke="currentColor" stroke-width="1.5" fill="none"/>';
    else p = '<rect width="' + tam + '" height="' + tam / 2 + '" fill="currentColor"/>';
    return '<defs><pattern id="' + id + '" width="' + tam + '" height="' + tam + '" patternUnits="userSpaceOnUse">' + p + '</pattern></defs><rect width="100%" height="100%" fill="url(#' + id + ')"/>';
  }
  // Pequeña firma junto al logo (plazas o símbolo).
  function firma() {
    var g = E().grafismo;
    if (g === 'plazas') return '<span class="firma">' + barras(5, 5, 118, 46, 8) + '</span>';
    return '';
  }
  // Capa de grafismo para las piezas de texto sobre color.
  function capa() {
    var g = E().grafismo;
    if (g === 'patron') return '<svg class="gr gr-banda" preserveAspectRatio="none">' + patron('patron', 72) + '</svg>';
    if (g === 'bandas') return '<svg class="gr gr-banda" preserveAspectRatio="none">' + patron('bandas', 24) + '</svg>';
    if (g === 'reticula') return '<svg class="gr gr-reticula">' + patron('reticula', 90) + '</svg>';
    if (g === 'simbolo' && D.simbolo) return '<div class="gr gr-simbolo">' + D.simbolo + '</div>';
    return '';
  }
  function cabecera(d) { return '<div class="fila cab">' + logo() + firma() + '</div>' + ante(d); }

  /* ---------- fotos: las del cliente; si no hay, un campo de color con el grafismo (nunca dibujos de línea) ---------- */
  function campo() {
    var g = E().grafismo, s = '';
    if (g === 'plazas') {
      for (var i = 0; i < 5; i++) s += i < 4 ? '<rect x="' + (70 + i * 176) + '" y="380" width="150" height="700" fill="currentColor"/>'
        : '<rect x="' + (74 + i * 176) + '" y="384" width="142" height="700" fill="none" stroke="currentColor" stroke-width="8"/>';
      s = '<svg viewBox="0 0 1000 1000" preserveAspectRatio="xMidYMax slice">' + s + '</svg>';
    } else if (g === 'patron' || g === 'bandas' || g === 'reticula') {
      s = '<svg class="campo-p" preserveAspectRatio="none">' + patron(g, g === 'patron' ? 160 : (g === 'bandas' ? 64 : 120)) + '</svg>';
    } else if (g === 'simbolo' && D.simbolo) {
      s = '<div class="campo-s">' + D.simbolo + '</div>';
    }
    return '<div class="campo">' + s + '</div>';
  }
  function hayFoto(cre, d) { var id = (d && d.foto) || cre.foto; return !!(id && D.fotos[id]); }
  function foto(cre, d, clase) {
    var id = (d && d.foto) || cre.foto, src = id && D.fotos[id], dentro;
    if (src) {
      var fo = (d && d.foco) || cre.foco || D.focos[id] || [0.5, 0.5];   // el lote puede mover el encuadre de una foto
      dentro = '<img alt="' + esc(D.alts[id] || '') + '" src="' + src + '" style="object-position:' + Math.round(fo[0] * 100) + '% ' + Math.round(fo[1] * 100) + '%">';
    } else dentro = campo();
    return '<div class="foto ' + (clase || '') + '">' + dentro + '</div>';
  }

  /* ---------- las composiciones ---------- */
  var P = {};

  // Titular grande sobre el color de la marca. Para ganchos que se sostienen solos.
  P['tipografica'] = function (d, f) {
    return capa() + '<div class="pad">' + cabecera(d) +
      '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', { cuadrado: 150, vertical: 160, historia: 172 }[f], t(d.titular), 84) + '</div>' +
      sub(d) + cta(d.cta) + '</div>';
  };

  // Foto arriba, texto y acción debajo.
  P['foto-franja'] = function (d, f, tm, cre) {
    return foto(cre, d, 'arriba') + '<div class="franja"><div class="fila cab">' + ante(d) + logo() + '</div>' +
      '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', { cuadrado: 92, vertical: 104, historia: 112 }[f], t(d.titular), 60) + '</div>' +
      sub(d) + cta(d.cta) + '</div>';
  };

  // Foto a sangre con un bloque de color que lleva el titular y la acción.
  P['foto-panel'] = function (d, f, tm, cre) {
    return foto(cre, d, 'sangre') + '<div class="bloque">' + '<div class="fila cab">' + logo() + firma() + '</div>' +
      '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', { cuadrado: 88, vertical: 100, historia: 108 }[f], t(d.titular), 58) + '</div>' +
      sub(d) + cta(d.cta) + '</div>';
  };
  P['arco'] = P['foto-panel'];   // nombre antiguo

  // Opinión real (con permiso): la foto pone la cara del sitio, la cita va en grande.
  P['testimonio'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d) || f !== 'cuadrado';
    return (conFoto ? foto(cre, d, 'arriba') : capa()) + '<div class="' + (conFoto ? 'franja' : 'pad') + '">' +
      (conFoto ? '' : cabecera({})) + estrellas(d.estrellas) +
      '<div class="fitbox ' + (conFoto ? 'fin' : 'medio') + '">' + fit('p', 'tit cita', 'cita', { cuadrado: conFoto ? 60 : 84, vertical: 70, historia: 80 }[f], '«' + t(d.cita) + '»', 40) + '</div>' +
      '<div class="autor"><span class="nombre" data-campo="nombre">' + esc(d.nombre) + '</span>' + (d.detalle ? '<span class="detalle" data-campo="detalle">' + esc(d.detalle) + '</span>' : '') + '</div>' +
      cta(d.cta) + '</div>';
  };

  // El precio, grande y sin letra pequeña escondida.
  P['precio'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d), partes = String(d.precio).split(' ');
    return (conFoto ? foto(cre, d, f === 'cuadrado' ? 'izquierda' : 'arriba') : capa()) +
      '<div class="' + (conFoto ? 'franja' : 'pad') + '">' + (conFoto ? '<div class="fila cab">' + ante(d) + '</div>' : cabecera(d)) +
      fijo('h2', 'tit producto', 'producto', t(d.producto)) +
      '<div class="fitbox medio">' + fit('div', 'precio', 'precio', { cuadrado: conFoto ? 260 : 340, vertical: conFoto ? 300 : 400, historia: 420 }[f], '<span class="n">' + esc(partes[0]) + '</span><span class="u">' + esc(d.unidad || '€') + '</span>', 150) + '</div>' +
      (d.detalle ? '<p class="detalle" data-campo="detalle">' + t(d.detalle) + '</p>' : '') +
      (d.condiciones ? '<p class="cond" data-campo="condiciones">' + t(d.condiciones) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['beneficios'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d) && f !== 'cuadrado';
    var items = (d.puntos || []).map(function (p) { return '<div class="item"><i class="mk"></i><span>' + t(p) + '</span></div>'; }).join('');
    return (conFoto ? foto(cre, d, 'arriba corta') : capa()) + '<div class="' + (conFoto ? 'franja larga' : 'pad') + '">' + (conFoto ? ante(d) : cabecera(d)) +
      fijo('h1', 'tit', 'titular', t(d.titular)) +
      '<div class="fitbox medio">' + fit('div', 'lista', 'puntos', f === 'historia' ? 46 : 40, items, 30) + '</div>' + cta(d.cta) + '</div>';
  };

  // Antes y después de la rutina (nunca del cuerpo).
  P['antes-despues'] = function (d, f) {
    function lado(x, cl) {
      var l = (x.puntos || []).map(function (p) { return '<div>' + t(p) + '</div>'; }).join('');
      return '<div class="mitad ' + cl + '"><div class="et">' + esc(x.etiqueta) + '</div>' + fijo('div', 'tit h', cl + '-titulo', t(x.titulo)) +
        fijo('div', 'lis', cl + '-puntos', l) + '</div>';
    }
    return capa() + '<div class="pad">' + cabecera({}) + '<div class="dos">' + lado(d.antes, 'a') + lado(d.despues, 'b') + '</div>' + cta(d.cta) + '</div>';
  };

  // La pregunta que se hace quien duda, y la respuesta corta.
  P['pregunta'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d);
    return (conFoto ? foto(cre, d, f === 'cuadrado' ? 'derecha' : 'arriba') : capa()) +
      '<div class="' + (conFoto ? 'franja' : 'pad') + '">' + (conFoto ? '' : cabecera({})) +
      '<div class="fitbox fin">' + fit('h1', 'tit', 'pregunta', { cuadrado: conFoto ? 84 : 116, vertical: 104, historia: 116 }[f], t(d.pregunta), 56) + '</div>' +
      '<p class="resp" data-campo="respuesta">' + t(d.respuesta) + '</p>' + cta(d.cta) + '</div>';
  };

  P['comparativa'] = function (d, f) {
    var c = d.columnas || ['Nosotros', 'Otros'];
    var filas = '<div class="fila-t cabecera"><div></div><div class="yo">' + esc(c[0]) + '</div><div class="otro">' + esc(c[1]) + '</div></div>' +
      (d.filas || []).map(function (r) {
        return '<div class="fila-t"><div class="crit">' + t(r[0]) + '</div><div class="yo">' + I.si + '<span>' + t(r[1]) + '</span></div><div class="otro">' + I.no + '<span>' + t(r[2]) + '</span></div></div>';
      }).join('');
    return capa() + '<div class="pad">' + cabecera({}) + fijo('h1', 'tit', 'titular', t(d.titular)) +
      '<div class="fitbox medio">' + fit('div', 'tabla', 'filas', { cuadrado: 38, vertical: 44, historia: 44 }[f], '<div class="columna"></div>' + filas, 30) + '</div>' +
      (d.nota ? '<p class="nota" data-campo="nota">' + t(d.nota) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  P['pasos'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d) && f !== 'cuadrado';
    var ps = (d.pasos || []).map(function (p, i) { return '<div class="paso"><div class="num">' + (i + 1) + '</div><div><div class="pt">' + t(p.titulo) + '</div><div class="px">' + t(p.texto) + '</div></div></div>'; }).join('');
    return (conFoto ? foto(cre, d, 'arriba corta') : capa()) + '<div class="' + (conFoto ? 'franja larga' : 'pad') + '">' + (conFoto ? ante(d) : cabecera(d)) +
      fijo('h1', 'tit', 'titular', t(d.titular)) +
      '<div class="fitbox medio">' + fit('div', 'pasos', 'pasos', f === 'historia' ? 44 : 38, ps, 30) + '</div>' + cta(d.cta) + '</div>';
  };

  P['faq'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d) && f !== 'cuadrado';
    var qs = (d.preguntas || []).map(function (q) { return '<div class="q"><div class="qp">' + t(q.p) + '</div><div class="qr">' + t(q.r) + '</div></div>'; }).join('');
    return (conFoto ? foto(cre, d, 'arriba corta') : capa()) + '<div class="' + (conFoto ? 'franja larga' : 'pad') + '">' + (conFoto ? '' : cabecera({})) +
      fijo('h1', 'tit', 'titular', t(d.titular)) +
      '<div class="fitbox medio">' + fit('div', 'qs', 'preguntas', f === 'historia' ? 44 : 40, qs, 30) + '</div>' + cta(d.cta) + '</div>';
  };

  // Plazas que quedan, con fecha (urgencia honesta). Las plazas se dibujan con barras: las libres, llenas.
  P['horarios'] = function (d, f) {
    var gs = (d.grupos || []).map(function (g) {
      var tot = g.total || 5, libres = Math.min(g.quedan, tot), b = '';
      for (var i = 0; i < tot; i++) b += '<i class="' + (i >= tot - libres ? 'l' : 'o') + '"></i>';
      return '<div class="slot"><div class="izq"><div class="dia">' + esc(g.dias) + (g.tipo ? ' · ' + esc(g.tipo) : '') + '</div><div class="hora">' + esc(g.hora) + '</div></div>' +
        '<div class="plazas"><span class="barras">' + b + '</span><span>' + (g.quedan === 1 ? 'Queda 1' : 'Quedan ' + g.quedan) + '</span></div></div>';
    }).join('');
    return capa() + '<div class="pad">' + cabecera(d) + fijo('h1', 'tit', 'titular', t(d.titular)) +
      '<div class="fitbox medio">' + fit('div', 'grid', 'grupos', f === 'historia' ? 40 : 34, gs, 32) + '</div>' +
      (d.nota ? '<p class="nota" data-campo="nota">' + t(d.nota) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  // Un número verdadero, muy grande.
  P['dato'] = function (d, f, tm, cre) {
    var conFoto = hayFoto(cre, d);
    return (conFoto ? foto(cre, d, f === 'cuadrado' ? 'derecha' : 'abajo') : capa()) +
      '<div class="' + (conFoto ? 'pad con-foto' : 'pad') + '">' + cabecera(d) +
      '<div class="fitbox fin">' + fit('div', 'cifra', 'cifra', { cuadrado: conFoto ? 300 : 400, vertical: conFoto ? 340 : 440, historia: conFoto ? 400 : 520 }[f], esc(d.cifra) + (d.de ? '<span class="de">' + esc(d.de) + '</span>' : ''), 160) + '</div>' +
      fijo('h2', 'tit', 'titular', t(d.titular)) + estrellas(d.estrellas) + (d.texto ? '<p class="txt" data-campo="texto">' + t(d.texto) + '</p>' : '') + cta(d.cta) + '</div>';
  };

  // Carrusel: portada con foto, láminas con un paso cada una y cierre con la acción. Las barras de abajo dicen por dónde vas.
  P['carrusel'] = function (d, f, tm, cre, lam) {
    var L = d.laminas || [], x = L[lam] || {}, n = L.length || 5, prog = '';
    for (var i = 0; i < n; i++) prog += '<i class="' + (i <= lam ? 'on' : '') + '"></i>';
    prog = '<div class="prog">' + prog + '</div>';
    if (x.tipo === 'portada') {
      if (hayFoto(cre, x)) {
        return foto(cre, x, 'sangre') + '<div class="bloque">' + '<div class="fila cab">' + logo() + firma() + '</div>' +
          '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', 96, t(x.titular), 60) + '</div>' + sub(x) +
          '<span class="desliza">Desliza' + I.flecha + '</span>' + prog + '</div>';
      }
      return capa() + '<div class="pad">' + cabecera({}) + '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', 130, t(x.titular), 70) + '</div>' + sub(x) +
        '<span class="desliza">Desliza' + I.flecha + '</span></div>' + prog;
    }
    if (x.tipo === 'cierre') {
      return capa() + '<div class="pad">' + cabecera({}) + '<div class="fitbox fin">' + fit('h1', 'tit', 'titular', 116, t(x.titular), 64) + '</div>' +
        (x.texto ? '<p class="sub" data-campo="texto">' + t(x.texto) + '</p>' : '') + cta(x.cta) + '</div>' + prog;
    }
    var conFoto = hayFoto(cre, x) && x.foto;
    return (conFoto ? foto(cre, x, 'arriba media') : '') + '<div class="' + (conFoto ? 'franja media' : 'pad') + '">' +
      '<div class="num' + (conFoto ? '' : ' grande') + '">' + esc(x.numero || String(lam)) + '</div><div class="fitbox fin">' + fit('h2', 'tit', 'titular', conFoto ? 72 : 92, t(x.titular), 50) + '</div>' +
      '<p class="sub" data-campo="texto">' + t(x.texto || '') + '</p></div>' + prog;
  };

  var FONDO_POR_DEFECTO = { 'tipografica': 'claro', 'foto-franja': 'claro', 'foto-panel': 'destacado', 'arco': 'destacado', 'testimonio': 'lino', 'precio': 'claro',
    'beneficios': 'lino', 'antes-despues': 'claro', 'pregunta': 'claro', 'comparativa': 'lino', 'pasos': 'claro', 'faq': 'destacado', 'horarios': 'claro', 'dato': 'destacado', 'carrusel': 'claro' };

  var NOMBRES = { 'tipografica': 'Titular grande', 'foto-franja': 'Foto + franja', 'foto-panel': 'Foto a sangre + bloque', 'arco': 'Foto a sangre + bloque',
    'testimonio': 'Opinión con foto', 'precio': 'Oferta con precio', 'beneficios': 'Lista de beneficios', 'antes-despues': 'Antes / después de la rutina',
    'pregunta': 'Pregunta y respuesta', 'comparativa': 'Comparativa', 'pasos': '3 pasos', 'faq': 'Preguntas frecuentes',
    'horarios': 'Horarios con plazas', 'dato': 'Dato grande', 'carrusel': 'Carrusel de 5 láminas' };

  /* ---------- crear y ajustar ---------- */
  function crear(cre, formato, lamina) {
    var F = FORMATOS[formato], tm = tema(cre.fondo || FONDO_POR_DEFECTO[cre.plantilla] || 'claro'), e = E();
    var el = document.createElement('div');
    el.className = 'pz f-' + (formato === 'carrusel' ? 'lamina' : formato) + ' p-' + (cre.plantilla === 'arco' ? 'foto-panel' : cre.plantilla) +
      ' al-' + (e.alineacion === 'centro' ? 'centro' : 'izq') + ' b-' + (e.boton || 'bloque') + ' fo-' + (e.fotos || 'a-sangre') + ' g-' + (e.grafismo || 'ninguno');
    var rad = Math.min(48, Math.round((+e.esquinas || 0) * 2));
    el.style.cssText = 'width:' + F.w + 'px;height:' + F.h + 'px;--bg:' + tm.bg + ';--tx:' + tm.tx + ';--sub:' + tm.sub + ';--ac:' + tm.ac + ';--sac:' + tm.sac +
      ';--mk:' + tm.mk + ';--ln:' + tm.ln + ';--sf:' + tm.sf + ';--f-tit:' + D.kit.fuentes.titulares + ';--f-txt:' + D.kit.fuentes.texto +
      ';--fv-tit:' + (D.kit.fuentes.ajustes_titulares || 'normal') + ';--tw:' + e.titulares.peso + ';--tlh:' + e.titulares.interlineado +
      ';--tls:' + e.titulares.espaciado_em + 'em;--ttt:' + (e.titulares.mayusculas ? 'uppercase' : 'none') + ';--ew:' + e.etiquetas.peso +
      ';--els:' + e.etiquetas.espaciado_em + 'em;--ett:' + (e.etiquetas.mayusculas ? 'uppercase' : 'none') + ';--rad:' + rad + 'px;--fil:' + Math.max(2, Math.round((+e.filete || 2) * 1.5)) + 'px';
    var fn = P[cre.plantilla];
    el.innerHTML = fn ? fn(cre.imagen || {}, formato, tm, cre, lamina || 0) : '<div class="pad"><h1 class="tit">Plantilla desconocida: ' + esc(cre.plantilla) + '</h1></div>';
    // En las historias, la franja de abajo (la tapan el botón y la barra de respuesta) no se deja vacía: lleva la foto o el grafismo.
    if (formato === 'historia' && !el.querySelector('.foto')) el.insertAdjacentHTML('beforeend', '<div class="pie-h">' + campo() + '</div>');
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
      if (top < REGLAS.zona_arriba - 20 || bot > 1920 - REGLAS.zona_abajo + 20) malos.push(n.dataset.campo);
    });
    return malos;
  }

  function rgb(s) { var m = String(s).match(/[\d.]+/g) || [0, 0, 0, 0]; return { c: [+m[0], +m[1], +m[2]], a: m.length > 3 ? +m[3] : 1 }; }
  function fondoDe(n, pieza) {
    for (; n && n !== pieza.parentElement; n = n.parentElement) {
      var b = rgb(getComputedStyle(n).backgroundColor);
      if (b.a > 0.5) return b.c;
    }
    return rgb(getComputedStyle(pieza).backgroundColor).c;
  }
  function ratio(a, b) { var x = lumRGB(a), y = lumRGB(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }

  // Lo que mide la revisión (arquitectura-de-conversion): cuántas acciones hay, cuánto texto, la letra más pequeña
  // a tamaño real y el contraste del botón.
  function medir(el) {
    var r0 = el.getBoundingClientRect(), k = r0.width / el.offsetWidth, W = el.offsetWidth, H = el.offsetHeight;
    var area = 0, palabras = 0, minpx = 999, minTexto = '', rango = document.createRange();
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), nodo;
    while ((nodo = w.nextNode())) {
      var txt = nodo.textContent.trim(); if (!txt) continue;
      var padre = nodo.parentElement; if (padre.closest('svg')) continue;
      var cs = getComputedStyle(padre); if (cs.visibility === 'hidden' || cs.display === 'none') continue;
      rango.selectNodeContents(nodo);
      var rects = rango.getClientRects(), vis = 0;
      for (var i = 0; i < rects.length; i++) {
        var r = rects[i], x1 = Math.max(r.left, r0.left), x2 = Math.min(r.right, r0.right), y1 = Math.max(r.top, r0.top), y2 = Math.min(r.bottom, r0.bottom);
        if (x2 > x1 && y2 > y1) { vis += (x2 - x1) * (y2 - y1) / (k * k); }
      }
      if (!vis) continue;
      area += vis;
      palabras += txt.split(/\s+/).filter(function (p) { return /[\wáéíóúñü€%]/i.test(p); }).length;
      var px = parseFloat(cs.fontSize);
      if (px < minpx) { minpx = px; minTexto = txt.slice(0, 40); }
    }
    var ctas = el.querySelectorAll('[data-cta]'), boton = null;
    if (ctas.length) {
      var c = ctas[0], cs2 = getComputedStyle(c), bgc = rgb(cs2.backgroundColor), detras = fondoDe(c.parentElement, el);
      var fondoBoton = bgc.a > 0.5 ? bgc.c : detras;
      boton = { texto: +ratio(rgb(cs2.color).c, fondoBoton).toFixed(2), contra_fondo: bgc.a > 0.5 ? +ratio(bgc.c, detras).toFixed(2) : null,
        alto: Math.round(c.getBoundingClientRect().height / k) };
    }
    return { ctas: ctas.length, palabras: palabras, area: +(area / (W * H)).toFixed(3), min_px: minpx === 999 ? null : Math.round(minpx * 10) / 10, min_texto: minTexto, boton: boton };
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
    FORMATOS: FORMATOS, ANGULOS: ANGULOS, NOMBRES: NOMBRES, REGLAS: REGLAS, PLANTILLAS: Object.keys(P).filter(function (p) { return p !== 'arco'; }),
    preparar: function (datos) {
      D.kit = datos.kit; D.temas = datos.temas; D.fotos = datos.fotos || {}; D.focos = datos.focos || {}; D.alts = datos.alts || {};
      D.logo = datos.logo || ''; D.simbolo = (datos.kit && datos.kit.simbolo) || '';
    },
    crear: crear, ajustar: ajustar, zonasHistoria: zonasHistoria, medir: medir, piezas: piezas, archivo: archivo, tema: tema, esc: esc
  };
})();
