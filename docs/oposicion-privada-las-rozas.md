# Oposición privada: Auxiliar Administrativo del Ayuntamiento de Las Rozas (LI-01/2024)

Oposición **oculta** (como Metro) para preparación personal del dueño y su mujer. Id: `AUXILIAR_ROZAS`. No hay blog, guía, sitemap ni selector público: solo la ve quien la tenga concedida desde el
panel admin (usuario → plan → Las Rozas) o un administrador.

- **Fuente oficial**: bases específicas LI-01/2024 y Anexo I (lasrozas.es), BOE-A-2026-26603 (convocatoria, 19-12-2026; solicitudes hasta el 20-01-2027), BOCM 249 de 19-10-2026 (17 plazas, 4 de discapacidad).
- **Temario**: 25 temas en 7 bloques, `especificaciones_temario/rozas_aux.py` (colección «Temario Auxiliar Las Rozas»). Todo texto consolidado del BOE por artículos; nada de terceros. Se carga con el workflow
  `reemplazar-temario.yml` (`especificacion=rozas_aux`; primero `preview`, luego `subir`). Correspondencia con la numeración del Anexo I en `NUMERACION_ANEXO`.
- **1.er ejercicio**: 80 preguntas (tres opciones en el examen real), 80 min, +0,25 por acierto y −0,10 por error (penalización 0,4 en `oposiciones.py`), mínimo 10 puntos sobre 20.
  La web genera preguntas de 4 opciones: sirve para practicar, no replica el formato de 3.
- **2.º ejercicio** (Word 30 min + Excel 30 min con 10 preguntas) **no se genera**. Nota final: 60 % primer ejercicio y 40 % segundo (base novena).
- **No incluido**: el ROGAR de Las Rozas (BOCM 195, 13-08-2020; hay modificaciones en trámite): el Anexo I no lo cita, el tema 5 se estudia desde el Título X de la Ley 7/1985.
- Para ocultarla del todo o borrarla: quitar la entrada de `oposiciones.py`, `frontend/assets/oposicion.js` y `frontend/admin/script.js`, y borrar la colección desde un workflow (copia en `backup_reemplazo_temario`).
