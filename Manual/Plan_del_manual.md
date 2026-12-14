# Plan del manual · F8 / F9

Qué se iba a escribir, para quién y cómo se ha comprobado. Fecha: 14/12/2026.

## Objetivo

1. Que alguien que no conoce el proyecto lo instale y vea el mapa con datos reales siguiendo los pasos, sin preguntar.
2. Que alguien sin formación técnica use la web para comparar provincias y sepa explicar el resultado y sus límites.
3. Que quien mantenga el proyecto pueda publicar datos, volver atrás y subir la web sin romperla.

## Para quién es cada documento

![Qué documento necesitas según tu situación](diagramas/que_documento.svg)

| Lector | Qué quiere | Documento | Requisito |
|---|---|---|---|
| Tribunal, visitante | Ver el mapa en cinco minutos | [Guía rápida](3_Guia_rapida.md) | F9 |
| Inversor, técnico municipal, analista | Comparar provincias y justificar una elección | [Manual de uso](2_Manual_de_uso.md) | F9 (M4RA2, M4RA4) |
| Compañero de equipo, corrector | Instalarlo en su equipo y comprobar que funciona | [Manual de instalación](1_Manual_de_instalacion_y_despliegue.md), partes 1 a 5 | F8 (M4RA1) |
| Quien mantiene datos y web | Publicar, volver atrás y desplegar | [Manual de instalación](1_Manual_de_instalacion_y_despliegue.md), partes 6 a 9 | F8 (M4RA3) |

## Qué entra y qué no

**Entra:** la web del mapa, el simulador de Streamlit, la base de datos, la publicación de datos y el despliegue en GitHub Pages.

**No entra:** cómo se entrenan los modelos por dentro ni de dónde sale cada dato. Eso ya está escrito en [`docs/modelos/`](../docs/modelos/), [`docs/analisis/`](../docs/analisis/) y [`docs/datos/`](../docs/datos/README.md), y aquí solo se enlaza.

## Estructura

```
Manual/
  README.md                                    índice
  Plan_del_manual.md                           este documento
  1_Manual_de_instalacion_y_despliegue.md      también en PDF
  2_Manual_de_uso.md                           también en PDF
  3_Guia_rapida.md                             una página
  generar_pdf.py                               vuelve a crear los dos PDF
  diagramas/                                   9 diagramas SVG
  capturas/                                    19 capturas de la web y del simulador
```

## Diagramas

Cada diagrama responde a una pregunta. Si una pregunta se contesta mejor con una frase, no hay diagrama.

| Diagrama | Pregunta que responde | Dónde se usa |
|---|---|---|
| [`que_documento.svg`](diagramas/que_documento.svg) | ¿Qué leo? | Índice y plan |
| [`niveles.svg`](diagramas/niveles.svg) | ¿Hasta dónde necesito instalar? | Instalación, parte 1 |
| [`arquitectura.svg`](diagramas/arquitectura.svg) | ¿De qué piezas está hecho? | Instalación, parte 4 |
| [`publicacion.svg`](diagramas/publicacion.svg) | ¿Qué pasa al publicar datos y cómo vuelvo atrás? | Instalación, parte 6 |
| [`despliegue.svg`](diagramas/despliegue.svg) | ¿Cómo llega un cambio a la web pública? | Instalación, parte 7 |
| [`problemas.svg`](diagramas/problemas.svg) | El mapa no se ve bien, ¿qué hago? | Instalación, parte 9 |
| [`recorrido.svg`](diagramas/recorrido.svg) | ¿En qué orden uso la web? | Uso, parte 1, y guía rápida |
| [`pantallas.svg`](diagramas/pantallas.svg) | ¿Qué pantallas hay y cómo paso de una a otra? | Uso, parte 3 |
| [`clase.svg`](diagramas/clase.svg) | ¿Por qué esta provincia sale de este color? | Uso, parte 6 |

## Normas de redacción

- Primero lo que el lector tiene que hacer; después, el porqué.
- Un paso, una acción. Después de cada paso, qué se tiene que ver si ha ido bien.
- Los botones y los títulos se escriben igual que en pantalla, entre comillas «».
- Cada término técnico se explica la primera vez y está en el glosario.
- Toda cifra sale de la web publicada o de una prueba hecha. Lo que no se ha probado se dice.
- Los datos inventados del simulador se llaman siempre «de demostración».

## Cómo se comprueba

| Comprobación | Cómo | Resultado el 14/12/2026 |
|---|---|---|
| La web se instala desde cero | Clon nuevo de GitHub en una carpeta vacía y los pasos de la parte 3 | Correcto |
| Los tests pasan en un equipo limpio | Integración continua de GitHub (Windows con Python 3.13 y Ubuntu con Node 24) | Correcto |
| Publicar, rechazar y volver atrás | Las órdenes de la parte 6 en el clon nuevo | Correcto |
| Preparar y subir la web | `publicar_web.ps1` contra un repositorio de prueba, sin tocar el público | Correcto |
| Las cifras del manual son las de la web | Texto leído de la propia web con los datos publicados | Correcto |
| Enlaces e imágenes | `tests/test_manual.py` | Correcto |
| Lo entiende alguien de fuera | Una persona que no conozca el proyecto sigue la guía rápida | **Pendiente** |
| El sistema completo desde la copia de datos | Descargar la copia (235 MB) en un clon nuevo, publicar y recalcular | Correcto |

Los detalles de las pruebas están en la [parte 10 del manual de instalación](1_Manual_de_instalacion_y_despliegue.md#10-cómo-se-ha-comprobado).
