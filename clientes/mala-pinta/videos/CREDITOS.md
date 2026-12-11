# Clips de vídeo de Mala Pinta (ejemplo)

Estos clips están **hechos con IA**. Se usan como fondo de los vídeos 9:16; el texto, el logo, el precio y el cierre los pone encima `herramientas/video.py` con el kit (la IA nunca escribe letras ni dibuja el logo).

| Archivo | Qué se ve | Cómo se hizo |
| --- | --- | --- |
| `apreton-inicio.jpg` | Una mano aprieta una doble smash con pepinillos sobre papel, barra oscura | GPT Image 2.6 (Higgsfield), a partir de la foto real `fotos/doble-pepinillos.jpg` (Unsplash) |
| `apreton.mp4` | 5 s: la mano aprieta el pan y el cheddar y la salsa chorrean | Kling 3.0 pro (Higgsfield), imagen a vídeo desde `apreton-inicio.jpg`, sin sonido |

Reglas de estos clips:
- Sin caras generadas: como mucho una mano, un brazo o un torso.
- Cada clip parte de un anuncio ganador de la competencia y lo lleva al terreno de la marca (referencia en `videos.json` → `competencia`).
- Se marcan con `"ia": true` en `videos.json`. Meta puede etiquetarlos como «Hecho con IA».
- Son de pago: solo se generan con el OK de una persona. Con un cliente real, mejor sus propios vídeos.
