# Clips de vídeo de Mala Pinta (ejemplo)

Estos clips y fotogramas están **hechos con IA**. Se usan como fondo de los vídeos 9:16 y, los fotogramas, como foto de algunos estáticos del lote (marcados con `"ia": true`). El texto, el logo, el precio y el cierre los pone encima la fábrica con el kit (la IA nunca escribe letras ni dibuja el logo).

Es un vídeo de **proceso**, plano a plano, de la plancha al emplatado (referencia: Machaka, A5 en `competencia/2026-12-11`). Cada plano tiene su propia imagen de partida, para que nada se vea repetido.

| Plano | Qué se ve | Archivos |
| --- | --- | --- |
| 1 | Dos bolas de carne en la plancha humeando, con cebolla | `proceso-1-plancha.jpg`, `proceso-1-plancha.mp4` |
| 2 | La prensa de acero aplasta la carne y se levanta: smash fina y crujiente | `proceso-2-smash.jpg`, `proceso-2-smash.mp4` |
| 3 | Cheddar fundiéndose sobre dos carnes en la plancha | `proceso-3-cheddar.jpg`, `proceso-3-cheddar.mp4` |
| 4 | Pepinillo y cebolla cayendo sobre el pan de patata tostado | `proceso-4-pepinillo.jpg`, `proceso-4-pepinillo.mp4` |
| 5 | La espátula monta la doble sobre el pan, el queso se estira | `proceso-5-montaje.jpg`, `proceso-5-montaje.mp4` |
| 6 | La doble emplatada en bandeja con papel, en la barra | `proceso-6-emplatado.jpg`, `proceso-6-emplatado.mp4` |

Cómo se hicieron (Higgsfield, 11-12-2026):
- Imagen: GPT Image 2.6, alta, 2K, 9:16, con las fotos reales `fotos/doble-pepinillos.jpg` y `fotos/doble-salsa.jpg` (Unsplash) como referencia del producto.
- Vídeo: Kling 3.0 pro, de imagen a vídeo, 4 s por plano. Aquí se guardan sin sonido.

Reglas de estos clips:
- Sin caras generadas y, a poder ser, sin manos: la acción la hace una herramienta (prensa, espátula).
- Cada vídeo parte de un anuncio ganador de la competencia y lo lleva al terreno de la marca (referencia en `videos.json` → `competencia`).
- Se marcan con `"ia": true` en `videos.json` y en `lote.json`. Meta puede etiquetarlos como «Hecho con IA».
- Son de pago: solo se generan con el OK de una persona. Con un cliente real, mejor sus propios vídeos y fotos.
