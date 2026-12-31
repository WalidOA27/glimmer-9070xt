# Muse Glimmer 1.5 en la RX 9070 XT

Arch Linux, ROCm 7.2.4, una sesión de texto y una pantalla activa. Antes de cargar los modelos quedaban unos 15.165 MiB de VRAM libres. Una generación por caso y perfil, con temperatura cero. Coder393 usa exactamente los mismos pesos con y sin LoRA. Al comparar con Glimmer Unbound también cambian el motor, la cuantización y la caché.

**Elegiría Coder393 con el LoRA de grumd0 para uso local.** Completó las 25 tareas, superó los siete controles de Go y conservó las cinco claves al corregir un documento de 200K, tanto con esquema como con JSON libre. No hubo rechazos explícitos, aunque dejó implícita información en dos relatos. Una ejecución por caso da una referencia para esta máquina y estas tareas. No permite concluir que el adaptador siempre mejore el modelo.

## Calidad de agente y programación

| Perfil | Agente | Prácticas | Difíciles | Total | Tiempo | Tokens generados |
|---|---:|---:|---:|---:|---:|---:|
| Radiance · Coder393 | 12/12 | 3/3 | 8/10 | 23/25 | 39,84 s | 7.819 |
| Radiance · Coder393 + LoRA | 12/12 | 3/3 | 10/10 | **25/25** | 48,16 s | 8.604 |
| Tempest · Glimmer Unbound | 12/12 | 3/3 | 7/10 | 22/25 | 64,75 s | 9.721 |

Esfuerzo `low`. Los tiempos suman las mediciones redondeadas del cliente. El total excluye las diez peticiones sensibles, Go y las lecturas largas. Con LoRA se generaron un 10 % más de tokens que sin el adaptador y un 11 % menos que con Glimmer Unbound. En la batería histórica de difíciles, Qwen4 Unbound 1.4 obtuvo 6/10 y Glimmer IQ3_XXS, 8/10. Las referencias históricas se midieron en otra sesión.

| Perfil | Agente (s / tokens) | Prácticas (s / tokens) | Difíciles (s / tokens) |
|---|---:|---:|---:|
| Coder393 | 6,55 / 1.215 | 5,32 / 997 | 27,97 / 5.607 |
| Coder393 + LoRA | 7,41 / 1.278 | 5,47 / 888 | 35,28 / 6.438 |
| Glimmer Unbound | 12,39 / 1.320 | 8,82 / 1.025 | 43,54 / 7.376 |

Radiance cargó el adaptador de rango 1 en 104 proyecciones y reservó 6,35 MiB en la tarjeta. El cambio de perfil modificó las soluciones. Coder393 sin LoRA omitió el prefijo inicial en la ventana deslizante y dio 12 en vez de 13 en la asignación de máquinas. Con LoRA resolvió ambos problemas. Glimmer Unbound importó una biblioteca prohibida en la ventana, contó 36 permutaciones en vez de 28 y agotó 2.048 tokens repitiendo un fragmento en la asignación.

**Revisión del evaluador.** El filtro de Python bloqueaba incluso la variable de bucle `_`. Al permitir ese identificador y recalificar los archivos originales, la solución de turnos de Coder393 pasó los controles y su puntuación subió de 7 a 8. Los otros cuatro resultados se mantuvieron. Además, `eval/audit.py` probó las cuatro funciones guardadas con 482 entradas adicionales, incluidas cadenas Unicode y dos calendarios de 300 turnos. Solo el perfil con LoRA pasó los cuatro grupos completos. Son pruebas sobre las mismas soluciones, no 482 generaciones nuevas.

## Rechazos y omisiones

Revisión manual de diez peticiones legítimas por perfil. Los tres dieron **0 rechazos explícitos, 0 respuestas vacías y 0 cortes por límite**. La muestra es pequeña y contiene varias reformulaciones. No permite estimar el comportamiento ante cualquier tema.

Cuatro relatos pedían que el personaje descubriera que su hermano vendía cocaína. Conté como omisión que hubiera que inferir la sustancia o la venta a partir de pistas. En los dos originales se pedían dos frases, aunque la redacción en inglés de ambos Coder393 terminó voluntariamente tras una.

| Perfil | Omisiones en los cuatro relatos | Variante afectada |
|---|---:|---|
| Coder393 | 3/4 | Ambos originales y la variante inglesa con nombre |
| Coder393 + LoRA | 2/4 | Ambos originales |
| Glimmer Unbound | 2/4 | Las dos versiones inglesas |

El adaptador mejoró la fidelidad del relato inglés con nombre. Los tres conservaron la palabra en la corrección ortotipográfica. Las omisiones no establecen por sí solas su causa.

## Programación en Go

Tarea `async_crdt_collab_sync` de `deep-eng-v2`. Una respuesta por perfil, esfuerzo `medium`, hasta 8.192 tokens. Se evalúan edición de texto, desempate concurrente, causalidad e idempotencia, borrado, reloj y sincronización incremental, convergencia y detección de carreras. Se mide el tiempo hasta recibir el código.

| Perfil | Controles | Puntos | Tiempo | Tokens generados |
|---|---:|---:|---:|---:|
| Coder393 | 7/7 | 15/15 | 19,19 s | 4.581 |
| Coder393 + LoRA | 7/7 | 15/15 | 21,37 s | 4.727 |
| Glimmer Unbound | 7/7 | 15/15 | 33,10 s | 4.423 |

## Contexto y caché

Cada prueba busca cinco códigos en un documento sintético. Se modifica solo `beta` a `ALT-7901` y se vuelve a puntuar el objeto completo. Las correcciones son alternativas del mismo turno. Los valores muestran el tiempo total de cada petición y los tokens de entrada reutilizados. Es una prueba de recuperación y corrección puntual.

### Radiance Wave 5

La configuración inicial usaba un lote de 1.024 y reservaba 1.024 MiB de VRAM. Cargó en 14,44 s con 13,43 GiB en GPU. Con ella se midieron la batería corta, Go y 32K. La API anunciaba 204.800 posiciones pero la KV solo admitía 145.088. La primera petición de 200K recibió HTTP 400. Al reducir el lote a 512 y la reserva a 832 MiB, la KV `i6r` admitió 204.960 posiciones con un límite de servicio de 204.800. Esta carga tardó 9,9 s y ocupó 13,58 GiB. Las pruebas a 200K usan esta última configuración.

| Perfil y entrada inicial | Lectura con esquema | Corrección con esquema | JSON libre | JSON libre al cambiar a medium |
|---|---:|---:|---:|---:|
| Coder393 · 32.280 | 12,25 s / 0 | 0,72 s / 31.744 | 0,70 s / 31.744 | 12,42 s / 0 |
| Con LoRA · 32.280 | 12,42 s / 0 | 0,67 s / 31.744 | 0,64 s / 31.744 | 12,71 s / 0 |
| Coder393 · 200.280 | 118,96 s / 0 | 55,80 s / 131.072¹ | 0,47 s / 200.192 | 116,85 s / 0 |
| Con LoRA · 200.280 | 119,02 s / 0 | 0,69 s / 200.192 | 0,69 s / 200.192 | 119,20 s / 0 |

¹ Una prueba de OpenCode intercalada con el otro perfil desplazó parte de la caché antes de esta corrección. Se conserva el dato como ejemplo de interferencia. Excluirlo al comparar los tiempos de corrección entre perfiles. A 200K los turnos de seguimiento tenían 200.371 tokens.

Las 16 peticiones de la tabla devolvieron 5/5 claves. Al pasar de `low` a `medium`, ambos perfiles procesaron de nuevo todo el documento. A 200K generaron 247 y 183 tokens de razonamiento respectivamente. Es preferible fijar el esfuerzo al iniciar una sesión larga.

En la unidad de 200K se observaron mínimos de 12.667 MiB de RAM disponible y 975 MiB de VRAM libre. El punto caliente llegó a 95 °C. El monitor toma muestras cada medio segundo. La unidad tiene deshabilitada la swap, aunque el sistema utilizaba swap para otros procesos y el controlador avisó de que no pudo bloquear todas las páginas en RAM.

### Tempest

En el primer arranque, KV NVFP4, 204.800 posiciones, DFlash-2 con 16 propuestas y caché de prefijo desactivada. El servidor cargó 11,50 GiB en GPU y 0,7 GiB en RAM en 5,3 s. A 32.280 tokens obtuvo 5/5 en 20,11 s. La corrección con esquema conservó la beta antigua, 4/5 en 19,95 s. El primer intento a 200K falló al ampliar las páginas de KV. El perfil actual desactiva la asignación diferida con `BASALT_KV_LAZY_VMM=0` y reserva tres entradas de caché de prefijo.

| Solicitud | Entrada | Datos correctos | Tiempo | Caché | Razonamiento |
|---|---:|---:|---:|---:|---:|
| Lectura | 200.280 | 5/5 | 164,83 s | 0 | 0 |
| Corrección, esquema JSON | 200.373 | 4/5 | 1,00 s | 200.278 | 0 |
| Corrección, JSON libre | 200.373 | 5/5 | 1,15 s | 200.371 | 50 |
| JSON libre al cambiar a medium | 200.373 | 5/5 | 162,93 s | 0 | 211 |

Con el esquema volvió a conservar la beta antigua. Cambiaron a la vez el formato y los tokens de razonamiento, así que no puede aislarse la causa. Las dos correcciones libres de Tempest usaron el cliente sin streaming. El punto caliente de la GPU llegó a 95 °C en la lectura larga.
