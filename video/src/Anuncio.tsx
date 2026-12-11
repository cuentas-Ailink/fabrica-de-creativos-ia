import React, {useEffect, useState} from 'react';
import {
	AbsoluteFill,
	Img,
	OffthreadVideo,
	Sequence,
	cancelRender,
	continueRender,
	delayRender,
	interpolate,
	spring,
	staticFile,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';

// La capa de marca de un vídeo 9:16. La IA (o la foto real) pone la imagen; aquí van, siempre del kit, el logo,
// las letras, el precio y el cierre. herramientas/video.py arma estas props desde lote.json, el kit y cliente.md.

type Rol = 'fondo' | 'texto' | 'primario' | 'secundario' | 'claro';

export type Linea = {texto: string; desde: number; hasta?: number; tamano?: number; cuerpo?: boolean};

export type Escena = {
	tipo: 'clip' | 'foto' | 'color';
	src?: string; // ruta dentro de public/ (la pone video.py)
	dura: number; // segundos
	velocidad?: number; // solo clip: 0.8 = más lento
	desdeClip?: number; // solo clip: segundo del clip en que empieza
	foco?: [number, number]; // solo foto: el punto que no se recorta
	zoom?: 'entra' | 'sale' | 'golpe' | 'quieto';
	fondo?: Rol; // solo color
	oscurecer?: number; // 0 a 1: sombra detrás del texto en clip y foto
	posicion: 'arriba' | 'centro' | 'abajo';
	lineas: Linea[];
};

export type Cierre = {dura: number; antetitulo?: string; titular: string; precio?: string; cta: string; pie?: string; src?: string; foco?: [number, number]};

export type PropsAnuncio = {
	ancho: number;
	alto: number;
	fps: number;
	css: string; // @font-face del kit, con las fuentes incrustadas
	colores: Record<Rol, string>;
	fuentes: {titulares: string; texto: string; mayusculas: boolean; pesoTitulares: number};
	logo: string; // SVG en una tinta (currentColor)
	simbolo: string; // SVG en una tinta, o ''
	marca: string;
	escenas: Escena[];
	cierre: Cierre;
};

export const duracionEnFotogramas = (p: PropsAnuncio) =>
	Math.max(1, Math.round((p.escenas.reduce((s, e) => s + e.dura, 0) + p.cierre.dura) * p.fps));

// Zonas seguras de Reels e historias: arriba el 14 % y abajo el 35 % los tapan el nombre, los botones y el texto del anuncio.
const zona = (alto: number, ancho: number) => ({arriba: Math.round(alto * 0.14) + 24, abajo: Math.round(alto * 0.35) + 24, lado: Math.round(ancho * 0.075)});

const luz = (hex: string) => {
	const n = parseInt(hex.replace('#', ''), 16);
	const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => {
		const s = v / 255;
		return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
	});
	return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
};
const contraste = (a: string, b: string) => {
	const [x, y] = [luz(a), luz(b)].sort((m, n) => n - m);
	return (x + 0.05) / (y + 0.05);
};
const sobre = (fondo: string, p: PropsAnuncio) => (contraste(fondo, p.colores.texto) >= contraste(fondo, p.colores.claro) ? p.colores.texto : p.colores.claro);

// «La simple, *8,50 €*» → la parte entre asteriscos va en caja (el lenguaje B del kit).
const Texto: React.FC<{texto: string; caja: string; letraCaja: string}> = ({texto, caja, letraCaja}) => (
	<>
		{texto.split(/(\*[^*]+\*)/g).map((t, i) =>
			t.startsWith('*') && t.endsWith('*') ? (
				<span key={i} style={{background: caja, color: letraCaja, padding: '0.04em 0.14em 0', display: 'inline-block', lineHeight: 1, margin: '0 0.02em'}}>
					{t.slice(1, -1)}
				</span>
			) : (
				<span key={i}>{t}</span>
			),
		)}
	</>
);

const useFuentes = (css: string) => {
	const [h] = useState(() => delayRender('Cargando las fuentes del kit'));
	useEffect(() => {
		document.fonts.ready.then(() => continueRender(h)).catch((e) => cancelRender(e));
	}, [h]);
	return <style>{css}</style>;
};

const Fondo: React.FC<{e: Escena; p: PropsAnuncio}> = ({e, p}) => {
	const f = useCurrentFrame();
	const {fps} = useVideoConfig();
	const total = e.dura * fps;
	let escala = 1;
	if (e.zoom === 'entra') escala = interpolate(f, [0, total], [1, 1.12], {extrapolateRight: 'clamp'});
	if (e.zoom === 'sale') escala = interpolate(f, [0, total], [1.14, 1], {extrapolateRight: 'clamp'});
	if (e.zoom === 'golpe') escala = 1.04 + 0.2 * (1 - spring({frame: f, fps, config: {damping: 14, stiffness: 160}}));
	const foco = e.foco || [0.5, 0.5];
	const origen = `${foco[0] * 100}% ${foco[1] * 100}%`;
	const estilo: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover', objectPosition: origen, transform: `scale(${escala})`, transformOrigin: origen};
	if (e.tipo === 'clip' && e.src)
		return <OffthreadVideo src={staticFile(e.src)} muted playbackRate={e.velocidad || 1} startFrom={Math.round((e.desdeClip || 0) * fps)} style={estilo} />;
	if (e.tipo === 'foto' && e.src) return <Img src={staticFile(e.src)} style={estilo} />;
	return <AbsoluteFill style={{background: p.colores[e.fondo || 'texto']}} />;
};

const Escenas: React.FC<{e: Escena; p: PropsAnuncio}> = ({e, p}) => {
	const f = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const z = zona(height, width);
	const fondoHex = e.tipo === 'color' ? p.colores[e.fondo || 'texto'] : '#000000';
	const letra = e.tipo === 'color' ? sobre(fondoHex, p) : p.colores.claro;
	// La caja nunca es del mismo color que el fondo.
	const caja = e.tipo === 'color' && fondoHex === p.colores.primario ? p.colores.texto : p.colores.primario;
	const letraCaja = sobre(caja, p);
	const sombra = e.tipo === 'color' ? 0 : e.oscurecer ?? 0.55;
	const gradiente =
		e.posicion === 'arriba'
			? `linear-gradient(180deg, rgba(0,0,0,${sombra}) 0%, rgba(0,0,0,${sombra * 0.6}) 38%, rgba(0,0,0,0) 62%)`
			: e.posicion === 'abajo'
				? `linear-gradient(0deg, rgba(0,0,0,${sombra}) 0%, rgba(0,0,0,${sombra * 0.75}) 45%, rgba(0,0,0,0) 72%)`
				: `radial-gradient(ellipse at 50% 50%, rgba(0,0,0,${sombra * 0.8}) 0%, rgba(0,0,0,0) 70%)`;
	const bloque: React.CSSProperties = {
		position: 'absolute',
		left: z.lado,
		right: z.lado,
		display: 'flex',
		flexDirection: 'column',
		gap: 18,
		alignItems: 'flex-start',
		...(e.posicion === 'arriba' ? {top: z.arriba + 20} : e.posicion === 'abajo' ? {bottom: z.abajo} : {top: 0, bottom: 0, justifyContent: 'center'}),
	};
	return (
		<AbsoluteFill>
			<Fondo e={e} p={p} />
			{sombra > 0 && <AbsoluteFill style={{background: gradiente}} />}
			<div style={bloque}>
				{e.lineas.map((l, i) => {
					const ini = Math.round(l.desde * fps);
					const fin = l.hasta !== undefined ? Math.round(l.hasta * fps) : Infinity;
					if (f < ini || f >= fin) return null;
					const s = spring({frame: f - ini, fps, config: {damping: 13, stiffness: 190, mass: 0.7}});
					const cuerpo = !!l.cuerpo;
					return (
						<div
							key={i}
							style={{
								fontFamily: cuerpo ? p.fuentes.texto : p.fuentes.titulares,
								fontWeight: cuerpo ? 700 : p.fuentes.pesoTitulares,
								textTransform: !cuerpo && p.fuentes.mayusculas ? 'uppercase' : 'none',
								fontSize: l.tamano || (cuerpo ? 52 : 112),
								lineHeight: cuerpo ? 1.15 : 0.98,
								color: letra,
								opacity: s,
								transform: `translateY(${(1 - s) * 46}px) scale(${0.94 + 0.06 * s})`,
								transformOrigin: 'left center',
								textShadow: e.tipo === 'color' ? 'none' : '0 4px 28px rgba(0,0,0,.35)',
								maxWidth: '100%',
							}}
						>
							<Texto texto={l.texto} caja={caja} letraCaja={letraCaja} />
						</div>
					);
				})}
			</div>
			{/* El símbolo, pequeño y arriba a la derecha; cuando el texto va arriba, se aparta para no pisarlo. */}
			{p.simbolo && e.posicion !== 'arriba' && (
				<div style={{position: 'absolute', right: z.lado, top: z.arriba, width: 110, height: 110, color: letra}} dangerouslySetInnerHTML={{__html: p.simbolo}} />
			)}
		</AbsoluteFill>
	);
};

const CierreMarca: React.FC<{c: Cierre; p: PropsAnuncio}> = ({c, p}) => {
	const f = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const z = zona(height, width);
	const fondo = p.colores.primario;
	const letra = sobre(fondo, p);
	const entra = (desde: number, rigidez = 170) => spring({frame: f - Math.round(desde * fps), fps, config: {damping: 14, stiffness: rigidez}});
	const sLogo = entra(0);
	const sPrecio = entra(0.35, 220);
	const sCta = entra(0.6);
	const boton = sobre(p.colores.secundario, p);
	const foco = c.foco || [0.5, 0.5];
	const sFoto = entra(0.15, 120);
	return (
		<AbsoluteFill style={{background: fondo, color: letra}}>
			{/* La franja de abajo la tapan los botones de Reels: va la foto del producto (o el símbolo en grande), nunca texto. */}
			{c.src ? (
				<div style={{position: 'absolute', left: 0, right: 0, bottom: 0, top: height - z.abajo + 110, overflow: 'hidden'}}>
					<Img
						src={staticFile(c.src)}
						style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${foco[0] * 100}% ${foco[1] * 100}%`, transform: `scale(${1.12 - 0.12 * sFoto})`}}
					/>
				</div>
			) : (
				p.simbolo && (
					<div
						style={{position: 'absolute', width: width * 1.15, left: width * 0.1, top: height - z.abajo + 130, color: p.colores.texto, opacity: 0.1 * sFoto}}
						dangerouslySetInnerHTML={{__html: p.simbolo}}
					/>
				)
			)}
			<div style={{position: 'absolute', top: z.arriba, bottom: z.abajo, left: z.lado, right: z.lado, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', alignItems: 'flex-start'}}>
				<div style={{width: Math.round(width * 0.5), transform: `translateY(${(1 - sLogo) * -40}px)`, opacity: sLogo}} dangerouslySetInnerHTML={{__html: p.logo}} />
				<div style={{display: 'flex', flexDirection: 'column', gap: 22, alignItems: 'flex-start'}}>
					{c.antetitulo && (
						<div style={{fontFamily: p.fuentes.texto, fontWeight: 800, fontSize: 40, letterSpacing: '0.04em', textTransform: 'uppercase'}}>{c.antetitulo}</div>
					)}
					<div style={{fontFamily: p.fuentes.titulares, fontWeight: p.fuentes.pesoTitulares, fontSize: 104, lineHeight: 0.98, textTransform: p.fuentes.mayusculas ? 'uppercase' : 'none'}}>
						{c.titular}
					</div>
					{c.precio && (
						<div
							style={{
								fontFamily: p.fuentes.titulares,
								fontWeight: p.fuentes.pesoTitulares,
								fontSize: 168,
								lineHeight: 1,
								background: p.colores.texto,
								color: sobre(p.colores.texto, p) === p.colores.texto ? p.colores.claro : p.colores.primario,
								padding: '0.06em 0.16em 0',
								transform: `scale(${1.35 - 0.35 * sPrecio}) rotate(${(1 - sPrecio) * -4}deg)`,
								transformOrigin: 'left center',
								opacity: Math.min(1, sPrecio * 1.5),
							}}
						>
							{c.precio}
						</div>
					)}
				</div>
				<div style={{display: 'flex', flexDirection: 'column', gap: 18, alignItems: 'flex-start', transform: `translateY(${(1 - sCta) * 60}px)`, opacity: sCta}}>
					<div style={{background: p.colores.secundario, color: boton, fontFamily: p.fuentes.texto, fontWeight: 800, fontSize: 50, letterSpacing: '0.03em', textTransform: 'uppercase', padding: '26px 44px'}}>
						{c.cta}
					</div>
					{c.pie && <div style={{fontFamily: p.fuentes.texto, fontWeight: 700, fontSize: 38}}>{c.pie}</div>}
				</div>
			</div>
		</AbsoluteFill>
	);
};

export const Anuncio: React.FC<PropsAnuncio> = (p) => {
	const {fps} = useVideoConfig();
	const estilo = useFuentes(p.css);
	let desde = 0;
	return (
		<AbsoluteFill style={{background: p.colores.texto}}>
			{estilo}
			{p.escenas.map((e, i) => {
				const n = Math.round(e.dura * fps);
				const s = (
					<Sequence key={i} from={desde} durationInFrames={n} name={`Escena ${i + 1}`}>
						<Escenas e={e} p={p} />
					</Sequence>
				);
				desde += n;
				return s;
			})}
			<Sequence from={desde} name="Cierre">
				<CierreMarca c={p.cierre} p={p} />
			</Sequence>
		</AbsoluteFill>
	);
};
