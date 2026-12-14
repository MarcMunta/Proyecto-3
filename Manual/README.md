# Manual del Proyecto 3

Cómo instalar, desplegar y usar el **Sistema de Predicción de Viabilidad para la Instalación de un CPD**.

Web: <https://marcmunta.github.io/Proyecto-3/>

![Qué documento necesitas según tu situación](diagramas/que_documento.svg)

| Documento | Para quién | Leer | Imprimir |
|---|---|---|---|
| **Guía rápida** | Quien quiere usarlo ya | [Abrir](3_Guia_rapida.md) | – |
| **Manual de uso** | Quien compara provincias y tiene que explicar el resultado | [Abrir](2_Manual_de_uso.md) | [PDF](2_Manual_de_uso.pdf) |
| **Manual de instalación y despliegue** | Quien lo instala, publica datos o sube la web | [Abrir](1_Manual_de_instalacion_y_despliegue.md) | [PDF](1_Manual_de_instalacion_y_despliegue.pdf) |
| **Plan del manual** | Quien quiere saber cómo se ha hecho y comprobado | [Abrir](Plan_del_manual.md) | – |

## Atajos

- [Ver la web con datos reales en tu equipo](1_Manual_de_instalacion_y_despliegue.md#3-la-web-en-tu-equipo): cinco pasos.
- [Ejemplo completo: ¿Madrid o Zaragoza?](2_Manual_de_uso.md#7-ejemplo-completo-madrid-o-zaragoza)
- [La web se ve mal](1_Manual_de_instalacion_y_despliegue.md#9-problemas-frecuentes)
- [Preguntas frecuentes](2_Manual_de_uso.md#13-preguntas-frecuentes) y [glosario](2_Manual_de_uso.md#14-glosario)

## Cambiar el manual

El texto se edita en los ficheros `.md`. Los diagramas (`diagramas/*.svg`) son texto y se pueden cambiar con cualquier editor. Después, desde la raíz del proyecto, vuelve a crear los PDF y comprueba los enlaces:

```powershell
.\.venv\Scripts\python.exe Manual\generar_pdf.py
.\.venv\Scripts\python.exe -m pytest -q tests\test_manual.py
```

`generar_pdf.py` usa Chrome o Edge, que ya están en el equipo, y no necesita internet.
