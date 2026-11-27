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

  var D = { kit: null, temas: null, fotos: {}, focos: {}, alts: {}, recortes: {}, logo: '', simbolo: '', lote: null };
  var UID = 0;

  /* ---------- utilidades ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  // *palabra* → color de marca (nunca cursiva); en el lenguaje B, la palabra en caja. ~palabra~ → tachada.
  // Salto de línea con \n. ¿ y ¡ van en su propia caja: en mayúsculas se suben a la línea (ver subirSignos).
  function t(s) {
    return esc(s).replace(/(\d) (€|%|h\b|min\b|años\b|meses\b)/g, '$1&nbsp;$2').replace(/\*([^*]+)\*/g, '<span class="m">$1</span>').replace(/~([^~]+)~/g, '<span class="tacha">$1</span>')
      .replace(/([¿¡])/g, '<span class="ap">$1</span>').replace(/\n/g, '<br>')
      .replace(/([0-9A-Za-zÁÉÍÓÚÑÜáéíóúñü.]+(?:[-–][0-9A-Za-zÁÉÍÓÚÑÜáéíóúñü]+)+)/g, '<span class="nw">$1</span>');   // «pre-ITV», «8:00–14:00»: sin partir
  }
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
  // llena: la letra crece hasta llenar su hueco (lenguajes sin foto); encoger ahí no es un aviso.
  function fit(etiqueta, clase, campo, max, html, min, llena) {
    /* ¿ y ¡ bajan de la línea: con interlineados muy cerrados chocan con la línea de abajo */
    if (/[¿¡]/.test(html)) clase += ' signos';
    return '<' + etiqueta + ' class="' + clase + '" data-campo="' + campo + '" data-fit="' + max + '"' + (min ? ' data-min="' + min + '"' : '') +
      (llena ? ' data-llena="1"' : '') + '>' + html + '</' + etiqueta + '>';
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
    if (MODO.L === 'C') return decoC(true);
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

  /* ---------- lenguajes sin foto (skill creativos-que-funcionan) ----------
     A · letra enorme a sangre sobre un color fuerte de la marca (el titular es la imagen).
     B · palabra clave en caja de color (o ~tachada~): el ojo va a una sola palabra.
     C · retícula suiza: columnas finas, una forma geométrica plana y una cifra, un precio o un horario gigantes.
     D · metáfora visual (plantilla «metafora»): un objeto o un indicador cuenta la idea. La elige una persona.
     E · producto recortado sobre color plano, con una palabra gigante detrás (plantilla «producto»).
     Sin foto, cada plantilla toma A, B o C; el lote puede forzarlo con "lenguaje". El fondo rota entre los colores
     de la marca que dan contraste, para que dos piezas seguidas no salgan iguales. */
  var LENGUAJE = { tipografica: 'A', 'foto-franja': 'A', 'foto-panel': 'A', pregunta: 'B', testimonio: 'B', dato: 'C', precio: 'C', horarios: 'C',
    beneficios: 'C', pasos: 'C', faq: 'C', comparativa: 'C', 'antes-despues': 'C', carrusel: 'A', producto: 'E', metafora: 'D' };
  var ADMITE = { A: ['tipografica', 'foto-franja', 'foto-panel', 'pregunta', 'testimonio', 'carrusel'], B: ['tipografica', 'foto-franja', 'foto-panel', 'pregunta', 'testimonio'],
    C: ['tipografica', 'foto-franja', 'foto-panel', 'dato', 'precio', 'horarios', 'beneficios', 'pasos', 'faq', 'comparativa', 'antes-despues'] };
  var TEMAS_L = { A: ['primario', 'destacado', 'secundario', 'oscuro'], B: ['claro', 'secundario', 'destacado', 'lino', 'primario'],
    C: ['claro', 'destacado', 'lino', 'primario'], D: ['primario', 'claro', 'destacado', 'secundario'], E: ['primario', 'secundario', 'destacado', 'oscuro'] };
  var MODO = { L: '' };

  function tieneFoto(cre) {
    var d = cre.imagen || {};
    if (hayFoto(cre, d)) return true;
    return (d.laminas || []).some(function (x) { return hayFoto(cre, x); });
  }
  function lenguaje(cre, lam) {
    var p = cre.plantilla === 'arco' ? 'foto-panel' : cre.plantilla;
    if (p === 'producto') return 'E';
    if (p === 'metafora') return 'D';
    // Foto vista a través del símbolo de la marca: la pieza se monta como A, con la ventana arriba y el texto debajo.
    if (cre.juego === 'ventana' && D.simbolo && hayFoto(cre, cre.imagen) && (p === 'tipografica' || p === 'foto-franja' || p === 'foto-panel')) return 'A';
    if (tieneFoto(cre)) return '';
    if (p === 'carrusel') {
      var x = ((cre.imagen || {}).laminas || [])[lam] || {};
      return x.tipo === 'punto' ? 'C' : 'A';
    }
    var L = cre.lenguaje;
    if (L && ADMITE[L] && ADMITE[L].indexOf(p) >= 0) return L;
    return LENGUAJE[p] || '';
  }
  // Posición del concepto entre los que comparten lenguaje: así el fondo rota por el lote.
  function orden(cre, L) {
    var lista = ((D.lote && D.lote.creativos) || []).filter(function (c) { return lenguaje(c, c.plantilla === 'carrusel' ? 0 : 0) === L || c.id === cre.id; });
    var i = lista.map(function (c) { return c.id; }).indexOf(cre.id);
    if (i < 0) { i = 0; for (var k = 0; k < String(cre.id).length; k++) i += String(cre.id).charCodeAt(k); }
    return i;
  }
  function distancia(a, b) { var x = hex(a), y = hex(b); return Math.sqrt(x.reduce(function (s, v, i) { return s + (v - y[i]) * (v - y[i]); }, 0)); }
  function temasDe(L) {
    var c = D.kit.colores, vistos = {}, ok = [];
    (TEMAS_L[L] || ['claro']).forEach(function (n) {
      if (!D.temas[n]) return;
      var o = tema(n);
      if (vistos[o.bg] || contraste(o.tx, o.bg) < 4.5 || contraste(o.sub, o.bg) < 4.5 || contraste(o.sac, o.ac) < 4.5 || contraste(o.ac, o.bg) < 3) return;
      if (L === 'C' && contraste(o.tx, o.sf) < 4.5) return;   // las listas en C usan la superficie como fondo de caja
      if ((L === 'A' || L === 'E') && (o.bg === c.fondo || o.bg === c.claro || o.bg === c.superficie)) return;   // A y E: color fuerte, no el fondo neutro
      vistos[o.bg] = 1; ok.push(n);
    });
    return ok.length ? ok : ['claro'];
  }
  function temaL(cre, L) {
    if (cre.fondo) return cre.fondo;
    var ok = temasDe(L);
    return ok[orden(cre, L) % ok.length];
  }
  // Colores propios de B (caja) y C (forma), elegidos entre los de la marca.
  function extras(tm, L) {
    var c = D.kit.colores, o = {};
    var visibles = function (roles, evita) {
      return roles.map(function (r) { return c[r]; }).filter(function (h) { return h && distancia(h, tm.bg) >= 90 && evita.indexOf(h) < 0; });
    };
    var bx = visibles(['acento', 'primario', 'secundario', 'claro', 'texto'], [tm.ac])[0] || visibles(['acento', 'primario', 'secundario', 'claro', 'texto'], [])[0] || tm.tx;
    o.bx = bx; o.bxt = mejor(bx, ['claro', 'texto']);
    var fm = visibles(['acento', 'primario', 'secundario'], [tm.ac]).concat(visibles(['acento', 'primario', 'secundario'], []))[0] || mezcla(tm.tx, tm.bg, 0.14);
    o.fm = fm; o.fmt = mejor(fm, ['claro', 'texto']);
    return o;
  }

  function pie(x) { return '<div class="pie-l">' + (x.cta ? cta(x.cta) : (x.izq || '<span></span>')) + logo() + '</div>'; }
  function anteL(x) { return x.ante ? '<p class="ante" data-campo="' + (x.campoAnte || 'antetitulo') + '">' + esc(x.ante) + '</p>' : ''; }
  function subL(x) { return x.sub ? '<p class="sub" data-campo="' + (x.campoSub || 'subtitulo') + '">' + t(x.sub) + '</p>' : ''; }
  var GRANDE = {
    A: { cuadrado: 320, vertical: 360, historia: 380, carrusel: 320 },
    B: { cuadrado: 200, vertical: 220, historia: 230, carrusel: 200 },
    C: { cuadrado: 620, vertical: 680, historia: 720, carrusel: 560 }
  };

  // A · el titular, a sangre y tan grande como quepa; abajo, la acción y el logo.
  function rA(x, f) {
    return '<div class="pad">' + anteL(x) +
      '<div class="fitbox ini">' + fit('h1', 'tit disp', x.campo || 'titular', GRANDE.A[f], x.html || t(x.titular), 84, true) + '</div>' +
      subL(x) + pie(x) + '</div>';
  }
  // B · una palabra en caja. Si el texto no marca ninguna con *asteriscos*, va en caja la última.
  function enCaja(s) {
    s = String(s).replace(/\*([^*]+)\*([?!.,:;»]+)/g, '*$1$2*');   // el signo que va pegado entra en la caja
    if (/\*[^*]+\*|~[^~]+~/.test(s)) return t(s);
    var m = String(s).match(/^([\s\S]*?)([\wÁÉÍÓÚÑÜáéíóúñü%€]+[.,:;!?»]*)$/);
    return m ? t(m[1] + '*' + m[2] + '*') : t(s);
  }
  function rB(x, f) {
    return '<div class="pad">' + anteL(x) + (x.encima || '') +
      '<div class="fitbox medio">' + fit(x.etiqueta || 'h1', 'tit' + (x.clase ? ' ' + x.clase : ''), x.campo || 'titular', GRANDE.B[f], x.html || enCaja(x.titular), 64, true) + '</div>' +
      (x.debajo || '') + subL(x) + pie(x) + '</div>';
  }
  // C · retícula de columnas finas y una forma plana en la esquina (círculo, medio círculo o cuarto).
  function decoC(pequena) {
    var formas = ['circulo', 'cuarto', 'medio'], k = formas[MODO.i % formas.length];
    return '<div class="c-ret"></div><div class="c-forma c-' + k + (pequena ? ' pequena' : '') + '"></div>';
  }
  function rC(x, f) {
    return decoC(false) + '<div class="pad"><div class="c-cab">' + anteL(x) + (x.cab || '') + '</div>' +
      '<div class="fitbox fin">' + x.grande + '</div>' + (x.debajo || '') + pie(x) + '</div>';
  }
  function cifraC(html, f, campo, max) { return fit('div', 'cifra-c', campo, max || GRANDE.C[f], html, 160, true); }

  var Q = {};   // las plantillas en los lenguajes sin foto: Q[plantilla][lenguaje](d, f, cre, lam)
  function textoA(d) { return { ante: d.antetitulo, titular: d.titular, sub: d.subtitulo, cta: d.cta }; }
  Q['tipografica'] = {
    A: function (d, f) { return rA(textoA(d), f); },
    B: function (d, f) { return rB(textoA(d), f); },
    C: function (d, f) { return rC({ ante: d.antetitulo, cta: d.cta, grande: fit('h1', 'tit', 'titular', GRANDE.B[f], t(d.titular), 72, true), debajo: subL({ sub: d.subtitulo }) }, f); }
  };
  Q['foto-franja'] = Q['foto-panel'] = Q['tipografica'];
  Q['pregunta'] = {
    A: function (d, f) { return rA({ titular: d.pregunta, campo: 'pregunta', sub: d.respuesta, campoSub: 'respuesta', cta: d.cta }, f); },
    B: function (d, f) { return rB({ titular: d.pregunta, campo: 'pregunta', sub: d.respuesta, campoSub: 'respuesta', cta: d.cta }, f); }
  };
  Q['testimonio'] = {
    B: function (d, f) {
      var autor = '<div class="autor"><span class="nombre" data-campo="nombre">' + esc(d.nombre) + '</span>' + (d.detalle ? '<span class="detalle" data-campo="detalle">' + esc(d.detalle) + '</span>' : '') + '</div>';
      return rB({ etiqueta: 'p', clase: 'cita', campo: 'cita', html: '«' + enCaja(d.cita) + '»', encima: estrellas(d.estrellas), debajo: autor, cta: d.cta }, f);
    },
    A: function (d, f) { return rA({ titular: '«' + d.cita + '»', campo: 'cita', sub: d.nombre + (d.detalle ? ' · ' + d.detalle : ''), campoSub: 'nombre', cta: d.cta }, f); }
  };
  Q['dato'] = { C: function (d, f) {
    return rC({ ante: d.antetitulo, cta: d.cta, cab: fijo('h2', 'tit', 'titular', t(d.titular)) + estrellas(d.estrellas),
      grande: cifraC(esc(d.cifra) + (d.de ? '<span class="de">' + esc(d.de) + '</span>' : ''), f, 'cifra'),
      debajo: d.texto ? '<p class="txt" data-campo="texto">' + t(d.texto) + '</p>' : '' }, f);
  } };
  Q['precio'] = { C: function (d, f) {
    var partes = String(d.precio).split(' ');
    return rC({ ante: d.antetitulo, cta: d.cta, cab: fijo('h2', 'tit', 'producto', t(d.producto)),
      grande: cifraC('<span class="n">' + esc(partes[0]) + '</span><span class="u">' + esc(d.unidad || '€') + '</span>', f, 'precio'),
      debajo: (d.detalle ? '<p class="txt" data-campo="detalle">' + t(d.detalle) + '</p>' : '') + (d.condiciones ? '<p class="cond" data-campo="condiciones">' + t(d.condiciones) + '</p>' : '') }, f);
  } };
  // El horario como cartel: cada franja, una fila con el día pequeño y la hora gigante. Plazas solo si el lote las da.
  Q['horarios'] = { C: function (d, f) {
    var filas = (d.grupos || []).map(function (g) {
      var plazas = '';
      if (g.quedan != null) {
        var tot = g.total || 5, libres = Math.min(g.quedan, tot), b = '';
        for (var i = 0; i < tot; i++) b += '<i class="' + (i >= tot - libres ? 'l' : 'o') + '"></i>';
        plazas = '<span class="plazas"><span class="barras">' + b + '</span>' + (g.quedan === 1 ? 'Queda 1' : 'Quedan ' + g.quedan) + '</span>';
      }
      return '<div class="fila-h"><span class="dia">' + esc(g.dias) + (g.tipo ? ' · ' + esc(g.tipo) : '') + plazas + '</span><span class="hora">' + esc(g.hora) + '</span></div>';
    }).join('');
    return '<div class="c-ret"></div><div class="pad"><div class="c-cab sin-forma">' + anteL({ ante: d.antetitulo }) + fijo('h1', 'tit', 'titular', t(d.titular)) + '</div>' +
      '<div class="fitbox fin">' + fit('div', 'cartel' + ((d.grupos || []).length > 2 ? ' muchos' : ''), 'grupos', ((d.grupos || []).length > 2 ? { cuadrado: 112, vertical: 124, historia: 136 } : { cuadrado: 180, vertical: 200, historia: 210 })[f], filas, 40, true) + '</div>' +
      (d.nota ? '<p class="nota" data-campo="nota">' + t(d.nota) + '</p>' : '') + pie({ cta: d.cta }) + '</div>';
  } };

  // Carrusel sin fotos: portada y cierre en A (color fuerte), láminas de punto en C (claro, con la cifra gigante).
  function carruselL(d, f, cre, lam, L) {
    var Ls = d.laminas || [], x = Ls[lam] || {}, n = Ls.length || 5, prog = '';
    for (var i = 0; i < n; i++) prog += '<i class="' + (i <= lam ? 'on' : '') + '"></i>';
    prog = '<div class="prog">' + prog + '</div>';
    if (x.tipo === 'portada') return rA({ titular: x.titular, sub: x.subtitulo, izq: '<span class="desliza">Desliza' + I.flecha + '</span>' }, 'carrusel') + prog;
    if (x.tipo === 'cierre') return rA({ titular: x.titular, sub: x.texto, campoSub: 'texto', cta: x.cta }, 'carrusel') + prog;
    return decoC(false) + '<div class="pad"><div class="c-cab">' + fijo('h2', 'tit', 'titular', t(x.titular)) +
      '<p class="sub" data-campo="texto">' + t(x.texto || '') + '</p></div>' +
      '<div class="fitbox fin">' + cifraC(esc(x.numero || String(lam)), f, 'numero', 560) + '</div></div>' + prog;
  }

  /* ---------- E · producto recortado sobre color, con una palabra gigante detrás ---------- */
  function recorte(d, cre, clase) {
    var id = d.recorte || cre.recorte, src = id && D.recortes[id];
    if (!src) return '<div class="recorte falta ' + (clase || '') + '"></div>';
    return '<img class="recorte ' + (clase || '') + '" alt="' + esc(d.alt || '') + '" src="' + src + '">';
  }
  P['producto'] = function (d, f, tm, cre) {
    var palabra = esc(d.palabra || ''), trama = '';
    if (d.repetir) {
      for (var i = 0; i < ({ cuadrado: 5, vertical: 6, historia: 8 }[f] || 5); i++) trama += '<div class="tr">' + palabra + '</div>';
      trama = '<div class="e-trama" data-deco="1">' + trama + '</div>';
    } else if (palabra) {
      trama = '<div class="e-palabra"><div class="fitbox medio">' + fit('div', 'pal', 'palabra', { cuadrado: 420, vertical: 460, historia: 480 }[f], palabra, 160, true) + '</div></div>';
    }
    var precio = d.precio ? '<div class="e-precio" data-campo="precio"><span class="n">' + esc(String(d.precio).split(' ')[0]) + '</span><span class="u">' + esc(d.unidad || '€') + '</span></div>' : '';
    return trama + '<div class="e-obj">' + recorte(d, cre) + '</div>' +
      '<div class="pad"><div class="e-cab">' + anteL({ ante: d.antetitulo }) + '</div><div class="e-hueco"></div>' +
      '<div class="e-pie">' + (d.titular ? '<div class="e-tit">' + fit('h2', 'tit', 'titular', { cuadrado: 76, vertical: 84, historia: 92 }[f], t(d.titular), 48) + '</div>' : '') + precio + '</div>' +
      pie({ cta: d.cta }) + '</div>';
  };

  /* ---------- D · metáfora visual: un indicador, una ecuación o una cinta cuentan la idea ---------- */
  var ESCENAS = {
    // Un indicador de aguja (de «Vacío» a «Lleno», o lo que diga el lote) con la aguja donde cuenta la idea.
    indicador: function (d) {
      var v = Math.max(0, Math.min(1, d.valor == null ? 0.92 : +d.valor)), a = Math.PI * (1 - v), cx = 300, cy = 300, r = 250, marcas = '';
      for (var i = 0; i <= 10; i++) {
        var b = Math.PI * (1 - i / 10), l = i % 5 ? 22 : 44;
        marcas += '<line x1="' + (cx + Math.cos(b) * r).toFixed(1) + '" y1="' + (cy - Math.sin(b) * r).toFixed(1) + '" x2="' + (cx + Math.cos(b) * (r - l)).toFixed(1) + '" y2="' + (cy - Math.sin(b) * (r - l)).toFixed(1) + '"/>';
      }
      var arco = 'M' + (cx - r) + ' ' + cy + 'A' + r + ' ' + r + ' 0 0 1 ' + (cx + r) + ' ' + cy;
      var lleno = 'M' + (cx - r) + ' ' + cy + 'A' + r + ' ' + r + ' 0 0 1 ' + (cx + Math.cos(a) * r).toFixed(1) + ' ' + (cy - Math.sin(a) * r).toFixed(1);
      return '<div class="d-escena d-indicador"><svg viewBox="0 0 600 330"><path d="' + arco + '" class="pista"/><path d="' + lleno + '" class="lleno"/>' +
        '<g class="marcas">' + marcas + '</g><line class="aguja" x1="' + cx + '" y1="' + cy + '" x2="' + (cx + Math.cos(a) * (r - 64)).toFixed(1) + '" y2="' + (cy - Math.sin(a) * (r - 64)).toFixed(1) + '"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="22" class="eje"/></svg>' +
        '<div class="extremos"><span data-campo="izquierda">' + esc(d.izquierda || 'Vacío') + '</span><span data-campo="derecha">' + esc(d.derecha || 'Lleno') + '</span></div></div>';
    },
    // Palabra + objeto = palabra (el objeto es un recorte; sin recorte, una palabra).
    ecuacion: function (d, cre) {
      var medio = (d.recorte || cre.recorte) ? recorte(d, cre, 'en-linea') : '<span class="pal" data-campo="medio">' + esc(d.medio || '') + '</span>';
      return '<div class="d-escena d-ecuacion"><span class="pal" data-campo="izquierda">' + esc(d.izquierda || '') + '</span><span class="op">+</span>' + medio +
        '<span class="op">=</span><span class="pal res" data-campo="derecha">' + esc(d.derecha || '') + '</span></div>';
    },
    // «Sin» y «con»: una línea plana y un latido, con el objeto (o una palabra) en medio.
    latido: function (d, cre) {
      var medio = (d.recorte || cre.recorte) ? recorte(d, cre, 'en-linea') : '<span class="pal" data-campo="medio">' + esc(d.medio || '') + '</span>';
      return '<div class="d-escena d-latido"><div class="lados"><span data-campo="izquierda">' + esc(d.izquierda || '') + '</span><span data-campo="derecha">' + esc(d.derecha || '') + '</span></div>' +
        '<div class="linea"><svg viewBox="0 0 360 200" preserveAspectRatio="none" class="plana"><path d="M0 100H360"/></svg>' + medio +
        '<svg viewBox="0 0 360 200" class="viva"><path d="M0 100H110L140 20L175 185L205 55L225 100H360"/></svg></div></div>';
    },
    // Una cinta de aviso cruzada con la palabra repetida (para «no se te pasa», «plazo», «ojo»).
    cinta: function (d) {
      var w = esc(d.palabra || ''), s = '';
      for (var i = 0; i < 8; i++) s += '<span>' + w + '</span>';
      return '<div class="d-escena d-cinta" data-campo="palabra"><div class="cinta c1" data-deco="1">' + s + '</div><div class="cinta c2" data-deco="1">' + s + '</div></div>';
    }
  };
  P['metafora'] = function (d, f, tm, cre) {
    var esc_ = ESCENAS[d.escena] || ESCENAS.indicador;
    return '<div class="pad">' + anteL({ ante: d.antetitulo }) +
      '<div class="fitbox ini d-frase">' + fit('h1', 'tit', 'frase', { cuadrado: 120, vertical: 132, historia: 140 }[f], t(d.frase), 64, true) + '</div>' +
      esc_(d, cre) + subL({ sub: d.subtitulo }) + pie({ cta: d.cta }) + '</div>';
  };

  /* ---------- juego con el logo: el símbolo de la marca como recurso gráfico (como hacen las marcas grandes) ----------
     "juego" en el concepto: gigante (el símbolo enorme, cortado por el borde), ventana (la foto o el objeto dentro del
     símbolo), trama (el símbolo repetido, con poco contraste) o firma (el logotipo entero como ancla del titular).
     Solo si el kit trae símbolo (firma vale con el logotipo). Se usa en una parte del lote, no en todas las piezas. */
  var JUEGOS = { gigante: 1, ventana: 1, trama: 1, firma: 1 };
  function mascara() {
    if (!D.simbolo) return '';
    if (!D.mascara) D.mascara = "url('data:image/svg+xml;utf8," + encodeURIComponent(D.simbolo.replace(/currentColor/g, '#000')).replace(/'/g, '%27') + "')";
    return D.mascara;
  }
  // El color del símbolo. Gigante y peana no llevan texto encima (el texto baja a su sitio): el primer color de la
  // marca que se distinga bien del fondo. Trama sí va bajo el texto: casi del color del fondo, sin quitarle contraste.
  function colorJuego(tm, suave) {
    var c = D.kit.colores;
    if (!suave) {
      var marca = ['acento', 'primario', 'secundario', 'claro', 'texto'].map(function (r) { return c[r]; })
        .filter(function (h) { return h && h !== tm.bg && distancia(h, tm.bg) >= 90 && contraste(h, tm.bg) >= 1.4; })[0];
      return marca || mezcla(tm.tx, tm.bg, 0.16);
    }
    var casi = function (h) { return [tm.tx, tm.sub, tm.mk].every(function (x) { return contraste(x, h) >= 0.88 * contraste(x, tm.bg); }); };
    var ks = [0.07, 0.05, 0.035];
    for (var i = 0; i < ks.length; i++) { var m = mezcla(tm.tx, tm.bg, ks[i]); if (casi(m)) return m; }
    return '';
  }
  function tramaSimbolo(tam) {
    var id = 'js' + (++UID), dentro = D.simbolo.replace(/<svg\b/, '<svg x="0" y="0" width="' + tam * 0.56 + '" height="' + tam * 0.56 + '"');
    var otro = D.simbolo.replace(/<svg\b/, '<svg x="' + tam / 2 + '" y="' + tam / 2 + '" width="' + tam * 0.56 + '" height="' + tam * 0.56 + '"');
    return '<svg class="j-trama" data-deco="1" aria-hidden="true"><defs><pattern id="' + id + '" width="' + tam + '" height="' + tam + '" patternUnits="userSpaceOnUse" patternTransform="translate(' + tam * 0.22 + ' ' + tam * 0.22 + ')">' +
      dentro + otro + '</pattern></defs><rect width="100%" height="100%" fill="url(#' + id + ')"/></svg>';
  }
  function jugar(cre, el, tm, L, formato) {
    var j = cre.juego;
    if (!j || !JUEGOS[j]) return '';
    var forma = el.querySelector('.c-forma:not(.pequena)');
    if (j === 'firma') {
      var lg = el.querySelector('.logo'), pad = el.querySelector('.pad');
      if (!lg || !D.logo) return '';
      if (forma) { forma.remove(); var cc = el.querySelector('.c-cab'); if (cc) cc.classList.add('sin-forma'); }
      if (pad && lg.closest('.pie-l')) {
        var vacio = document.createElement('span'); lg.parentNode.replaceChild(vacio, lg);
        pad.insertBefore(lg, pad.firstChild);
      }
      lg.classList.add('j-firma');
      return j;
    }
    if (!D.simbolo) return '';
    var idf = (cre.imagen && cre.imagen.foto) || cre.foto, src = idf && D.fotos[idf];
    if (j === 'ventana' && L === 'A' && src) {   // la foto, vista a través del símbolo (arriba, como el gigante)
      var fo = cre.foco || D.focos[idf] || [0.5, 0.5];
      el.insertAdjacentHTML('afterbegin', '<div class="j-gigante j-ventana" role="img" aria-label="' + esc(D.alts[idf] || '') + '" style="background:url(\'' + src + '\') ' +
        Math.round(fo[0] * 100) + '% ' + Math.round(fo[1] * 100) + '%/cover;-webkit-mask-image:' + mascara() + ';mask-image:' + mascara() + '"></div>');
      el.classList.add('jg-gigante');
      return j;
    }
    if (j === 'ventana' && L === 'E') {   // el objeto, sobre el símbolo lleno (hace de peana) en lugar de la palabra gigante
      var col = colorJuego(tm), obj = el.querySelector('.e-obj');
      if (!col || !obj) return '';
      el.querySelectorAll('.e-palabra, .e-trama').forEach(function (n) { n.remove(); });
      obj.insertAdjacentHTML('beforebegin', '<div class="j-peana" data-deco="1" style="background:' + col + ';-webkit-mask-image:' + mascara() + ';mask-image:' + mascara() + '"></div>');
      return j;
    }
    if (forma && (j === 'gigante' || j === 'ventana')) {   // C: la forma de la esquina pasa a ser el símbolo de la marca
      forma.classList.add('j-forma');
      forma.style.webkitMaskImage = forma.style.maskImage = mascara();
      return 'gigante';
    }
    if (j === 'trama') {
      var ct = colorJuego(tm, true);
      if (!ct) return '';
      el.insertAdjacentHTML('afterbegin', '<div class="j-capa" style="color:' + ct + '">' + tramaSimbolo({ cuadrado: 240, vertical: 250, historia: 270 }[formato] || 240) + '</div>');
      return j;
    }
    // gigante (y ventana sin foto ni objeto) en A y B: el símbolo enorme arriba a la derecha, cortado por los bordes,
    // y el texto debajo, en su sitio (como la forma de C). En D, E y con foto no hay sitio: se queda sin juego.
    if (L !== 'A' && L !== 'B') return '';
    var cg = colorJuego(tm);
    if (!cg) return '';
    el.insertAdjacentHTML('afterbegin', '<div class="j-gigante" data-deco="1" style="background:' + cg + ';-webkit-mask-image:' + mascara() + ';mask-image:' + mascara() + '"></div>');
    return 'gigante';
  }

  // Lo que dice cada lenguaje en la galería y la revisión.
  var LENGUAJES = { A: 'A · letra enorme', B: 'B · palabra en caja', C: 'C · retícula y cifra', D: 'D · metáfora visual', E: 'E · producto recortado' };

  var FONDO_POR_DEFECTO = { 'tipografica': 'claro', 'foto-franja': 'claro', 'foto-panel': 'destacado', 'arco': 'destacado', 'testimonio': 'lino', 'precio': 'claro',
    'beneficios': 'lino', 'antes-despues': 'claro', 'pregunta': 'claro', 'comparativa': 'lino', 'pasos': 'claro', 'faq': 'destacado', 'horarios': 'claro', 'dato': 'destacado', 'carrusel': 'claro', 'producto': 'primario', 'metafora': 'primario' };

  var NOMBRES = { 'tipografica': 'Titular grande', 'foto-franja': 'Foto + franja', 'foto-panel': 'Foto a sangre + bloque', 'arco': 'Foto a sangre + bloque',
    'testimonio': 'Opinión con foto', 'precio': 'Oferta con precio', 'beneficios': 'Lista de beneficios', 'antes-despues': 'Antes / después de la rutina',
    'pregunta': 'Pregunta y respuesta', 'comparativa': 'Comparativa', 'pasos': '3 pasos', 'faq': 'Preguntas frecuentes',
    'horarios': 'Horarios con plazas', 'dato': 'Dato grande', 'carrusel': 'Carrusel de 5 láminas',
    'producto': 'Producto recortado sobre color', 'metafora': 'Metáfora visual' };

  /* ---------- crear y ajustar ---------- */
  function crear(cre, formato, lamina) {
    var F = FORMATOS[formato], e = E(), L = lenguaje(cre, lamina || 0);
    var nombreTema = L ? temaL(cre, L === 'C' && cre.plantilla === 'carrusel' ? 'C' : L) : (cre.fondo || FONDO_POR_DEFECTO[cre.plantilla] || 'claro');
    // El carrusel sin fotos: portada y cierre comparten fondo fuerte; las láminas de punto, el claro de la retícula.
    if (L && cre.plantilla === 'carrusel' && !cre.fondo) nombreTema = L === 'C' ? temasDe('C')[0] : temaL(cre, 'A');
    var tm = tema(nombreTema);
    var el = document.createElement('div');
    el.className = 'pz f-' + (formato === 'carrusel' ? 'lamina' : formato) + ' p-' + (cre.plantilla === 'arco' ? 'foto-panel' : cre.plantilla) +
      ' al-' + (e.alineacion === 'centro' ? 'centro' : 'izq') + ' b-' + (e.boton || 'bloque') + ' fo-' + (e.fotos || 'a-sangre') + ' g-' + (e.grafismo || 'ninguno') +
      (L ? ' l-' + L : '') + (e.titulares.mayusculas ? ' may' : '');
    var rad = Math.min(48, Math.round((+e.esquinas || 0) * 2)), x = L ? extras(tm, L) : {}, fu = D.kit.fuentes;
    el.style.cssText = 'width:' + F.w + 'px;height:' + F.h + 'px;--bg:' + tm.bg + ';--tx:' + tm.tx + ';--sub:' + tm.sub + ';--ac:' + tm.ac + ';--sac:' + tm.sac +
      ';--mk:' + tm.mk + ';--ln:' + tm.ln + ';--sf:' + tm.sf + ';--f-tit:' + fu.titulares + ';--f-txt:' + fu.texto +
      ';--f-disp:' + (fu.display || fu.titulares) + ';--fv-disp:' + (fu.ajustes_display || 'normal') + ';--dw:' + (fu.peso_display || 800) +
      (L ? ';--bx:' + x.bx + ';--bxt:' + x.bxt + ';--fm:' + x.fm + ';--fmt:' + x.fmt : '') +
      ';--fv-tit:' + (fu.ajustes_titulares || 'normal') + ';--tw:' + e.titulares.peso + ';--tlh:' + e.titulares.interlineado +
      ';--tls:' + e.titulares.espaciado_em + 'em;--ttt:' + (e.titulares.mayusculas ? 'uppercase' : 'none') + ';--ew:' + e.etiquetas.peso +
      ';--els:' + e.etiquetas.espaciado_em + 'em;--ett:' + (e.etiquetas.mayusculas ? 'uppercase' : 'none') + ';--rad:' + rad + 'px;--fil:' + Math.max(2, Math.round((+e.filete || 2) * 1.5)) + 'px';
    var d = cre.imagen || {}, html;
    MODO.L = L; MODO.i = L ? orden(cre, L) : 0;
    try {
      if (L && cre.plantilla === 'carrusel') html = carruselL(d, formato, cre, lamina || 0, L);
      else if (L && Q[cre.plantilla] && Q[cre.plantilla][L]) html = Q[cre.plantilla][L](d, formato, cre, lamina || 0);
      else if (P[cre.plantilla]) html = P[cre.plantilla](d, formato, tm, cre, lamina || 0);
      else html = '<div class="pad"><h1 class="tit">Plantilla desconocida: ' + esc(cre.plantilla) + '</h1></div>';
    } finally { MODO.L = ''; }
    el.innerHTML = html;
    MODO.i = L ? orden(cre, L) : 0;
    var juego = jugar(cre, el, tm, L, formato);
    if (juego) { el.classList.add('jg-' + juego); el.dataset.juego = juego; }
    // En las historias con foto, la franja de abajo (la tapan el botón y la barra de respuesta) no se deja vacía.
    // En los lenguajes sin foto se queda del color del fondo: es parte del cartel.
    if (formato === 'historia' && !L && !el.querySelector('.foto')) el.insertAdjacentHTML('beforeend', '<div class="pie-h">' + campo() + '</div>');
    el.dataset.id = cre.id; el.dataset.formato = formato; el.dataset.lamina = lamina || 0;
    el.dataset.tema = nombreTema; if (L) el.dataset.lenguaje = L;
    return el;
  }

  // ¿ y ¡ en mayúsculas: se suben para que se apoyen en la línea como las capitulares (si no, bajan y chocan con la de abajo).
  var LIENZO = null;
  function subirSignos(el) {
    el.querySelectorAll('.ap').forEach(function (n) {
      var cs = getComputedStyle(n), txt = (n.parentElement.closest('[data-campo]') || n.parentElement).textContent;
      if (cs.textTransform !== 'uppercase' && /[a-záéíóúñü]/.test(txt)) { n.style.top = ''; return; }
      LIENZO = LIENZO || document.createElement('canvas');
      var cx = LIENZO.getContext('2d');
      cx.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
      var s = cx.measureText(n.textContent), h = cx.measureText('H');
      var baja = s.actualBoundingBoxDescent, alto = s.actualBoundingBoxAscent + baja, cap = h.actualBoundingBoxAscent;
      n.style.top = (-Math.max(0, Math.min(baja, cap - alto + baja))).toFixed(1) + 'px';
    });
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
      out.push({ campo: n.dataset.campo, escala: +(mejor / max).toFixed(2), desborda: !ok, llena: n.dataset.llena ? 1 : undefined });
    });
    subirSignos(el);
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
    var area = 0, palabras = 0, minpx = 999, minTexto = '', rango = document.createRange(), tallas = {}, grande = null;
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), nodo;
    while ((nodo = w.nextNode())) {
      var txt = nodo.textContent.trim(); if (!txt) continue;
      var padre = nodo.parentElement; if (padre.closest('svg')) continue;
      if (padre.closest('[data-deco]')) continue;   // la palabra repetida como trama o cinta es dibujo, no texto que leer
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
      if (!padre.closest('[data-cta]') && !padre.closest('.logo')) {
        var kx = Math.round(px); tallas[kx] = (tallas[kx] || 0) + vis;
        if (!grande || px > grande.px) grande = { px: px, nodo: padre };
      }
      if (px < minpx) { minpx = px; minTexto = txt.slice(0, 40); }
    }
    var ctas = el.querySelectorAll('[data-cta]'), boton = null;
    if (ctas.length) {
      var c = ctas[0], cs2 = getComputedStyle(c), bgc = rgb(cs2.backgroundColor), detras = fondoDe(c.parentElement, el);
      var fondoBoton = bgc.a > 0.5 ? bgc.c : detras;
      boton = { texto: +ratio(rgb(cs2.color).c, fondoBoton).toFixed(2), contra_fondo: bgc.a > 0.5 ? +ratio(bgc.c, detras).toFixed(2) : null,
        alto: Math.round(c.getBoundingClientRect().height / k) };
    }
    // Jerarquía: la letra más grande contra la siguiente (con algo de texto); protagonista: lo que ocupa la más grande.
    var ts = Object.keys(tallas).map(Number).sort(function (a, b) { return b - a; });
    var seg = ts.filter(function (x) { return x < ts[0] * 0.92 && tallas[x] > W * H * 0.002; })[0];
    var lg = el.querySelector('.logo:not(.j-firma) svg') || el.querySelector('.logo svg'), logoM = null;
    if (lg) { var rl = lg.getBoundingClientRect(); logoM = { alto: Math.round(rl.height / k), ancho: Math.round(rl.width / k), ancho_pct: +(rl.width / k / W).toFixed(2) }; }
    var titC = null;
    if (grande) titC = +ratio(rgb(getComputedStyle(grande.nodo).color).c, fondoDe(grande.nodo, el)).toFixed(2);
    return { ctas: ctas.length, palabras: palabras, area: +(area / (W * H)).toFixed(3), min_px: minpx === 999 ? null : Math.round(minpx * 10) / 10, min_texto: minTexto, boton: boton,
      lenguaje: el.dataset.lenguaje || '', tema: el.dataset.tema || '', llena: !!el.querySelector('[data-llena]'), logo: logoM, max_px: ts.length ? ts[0] : null,
      jerarquia: ts.length && seg ? +(ts[0] / seg).toFixed(2) : null, protagonista: ts.length ? +(tallas[ts[0]] / (W * H)).toFixed(3) : 0, titular_contraste: titC, juego: el.dataset.juego || '' };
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
      D.logo = datos.logo || ''; D.simbolo = (datos.kit && datos.kit.simbolo) || ''; D.recortes = datos.recortes || {}; D.lote = datos.lote || null; D.mascara = '';
    },
    lenguaje: lenguaje, LENGUAJES: LENGUAJES, JUEGOS: Object.keys(JUEGOS),
    crear: crear, ajustar: ajustar, zonasHistoria: zonasHistoria, medir: medir, piezas: piezas, archivo: archivo, tema: tema, esc: esc
  };
})();
