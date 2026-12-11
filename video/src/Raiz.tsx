import React from 'react';
import {Composition} from 'remotion';
import {Anuncio, duracionEnFotogramas, PropsAnuncio} from './Anuncio';

// Lo que se ve en «npm run estudio» sin datos: herramientas/video.py siempre pasa los suyos.
const deMuestra: PropsAnuncio = {
	ancho: 1080,
	alto: 1920,
	fps: 30,
	css: '',
	colores: {fondo: '#F7EFE2', texto: '#17130F', primario: '#FFB21A', secundario: '#E8402A', claro: '#FFFFFF'},
	fuentes: {titulares: 'sans-serif', texto: 'sans-serif', mayusculas: true, pesoTitulares: 400},
	logo: '',
	simbolo: '',
	marca: 'Marca',
	escenas: [
		{tipo: 'color', fondo: 'texto', dura: 2, posicion: 'centro', lineas: [{texto: 'Abre una carpeta *de cliente*', desde: 0.2}]},
	],
	cierre: {dura: 2.5, titular: 'Tu producto', precio: '9,90 €', cta: 'Pide ya'},
};

export const Raiz: React.FC = () => (
	<Composition
		id="Anuncio"
		component={Anuncio}
		width={1080}
		height={1920}
		fps={30}
		durationInFrames={duracionEnFotogramas(deMuestra)}
		defaultProps={deMuestra}
		calculateMetadata={({props}) => ({
			durationInFrames: duracionEnFotogramas(props),
			fps: props.fps,
			width: props.ancho,
			height: props.alto,
		})}
	/>
);
