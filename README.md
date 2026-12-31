# Muse Glimmer 1.5 en la RX 9070 XT

Banco de pruebas para comparar la calidad de Muse Glimmer 1.5 30B como agente local en Linux. El objetivo es resolver tareas de programación y herramientas, conservar el contexto largo y medir los rechazos y omisiones ante peticiones legítimas. Se prueba cada motor por separado en una Radeon RX 9070 XT de 16 GB, Ryzen 7 9800X3D, 32 GB de RAM y ROCm 7.2.4.

[Resultados locales y observaciones](RESULTADOS.md)

## Perfiles

- `coder393` usa [Coder393 Calib IQ4R-S-V4 i8head](https://huggingface.co/eumesmobernas/Muse-Glimmer-1.5-30B-Coder393-IQ4R-S-V4-Calib-Radiance) con DFlash-2 en Radiance v2.13.0. El [conjunto de parches Wave 5](https://github.com/bernardolsp/rx-9070-xt-local-ai/tree/6d0880f99a069c176cd03522fb6fced9c300dd45/patches) optimiza la ejecución en RDNA4.
- `coder393-lora` usa los mismos pesos con el [adaptador de grumd0](https://huggingface.co/grumd0/Muse-Glimmer-1.5-30B-NVFP4-OpenUncensored-LoRA) de rango 1. Se elige usando el campo `model` de la API. El adaptador original está pensado para Glimmer NVFP4. Aquí se evalúa su transferencia a Coder393.
- `glimmer-unbound` usa [Glimmer Unbound STQ 3.00bpw-Attn3.50](https://huggingface.co/nokeepai/Muse-Glimmer-1.5-30B-Unbound-Basalt) con [Tempest](https://github.com/rimuwu1/tempest), KV NVFP4 y DFlash-2.

## Uso como agente local

Usa la API Chat Completions en `http://127.0.0.1:8105/v1` con el modelo `coder393-lora`. Elige `medium` de entrada o `high` si la tarea es difícil. Cambiar de esfuerzo dentro de la sesión puede obligar a releer todo el historial. En una ventana de 204.800 tokens, reserva el espacio de salida antes de enviar el historial, las instrucciones y las herramientas. Con 8.192 de salida caben 196.608 de entrada. Si ya llevas 200.000 de entrada, quedan como máximo 4.800.

```bash
curl -fsS http://127.0.0.1:8105/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"coder393-lora","reasoning_effort":"medium","max_tokens":1024,"messages":[{"role":"user","content":"Devuelve el resultado de 37 por 41."}]}'
```

Para tareas automatizadas hay un [mensaje de sistema de ejemplo](eval/worker-prompt.txt). El perfil sirve texto y llamadas a herramientas con una sola secuencia activa. El cliente conserva el control de los permisos de ejecución.

## Preparación

Se necesita Linux, ROCm en `/opt/rocm`, Git, CMake, Ninja, curl, Python 3, bubblewrap y systemd de usuario. Para Tempest instala las dependencias de `tempest/requirements.txt` en el entorno Python de la prueba. Los scripts fijan los commits, comprueban los SHA-256 de los pesos y mantienen el directorio de trabajo separado del repositorio. Usa un directorio nuevo con al menos 40 GiB libres para ambos perfiles.

```bash
export GLIMMER_ROOT="$HOME/glimmer-lab"
export GLIMMER_GPU=0000:03:00.0
export GLIMMER_RESULTS="$GLIMMER_ROOT/results"
bash build-radiance.sh
bash fetch.sh radiance
bash serve.sh radiance
python ready.py radiance
journalctl --user -u glimmer-test -n 15 --no-pager
```

Ajusta `GLIMMER_GPU` al dispositivo PCI de tu tarjeta. Libera la GPU antes del arranque. El servidor escucha en `127.0.0.1:8105`. El monitor comprueba el margen cada medio segundo. Requiere 14.500 MiB libres de VRAM y 14.336 MiB de RAM disponible al arrancar. Detiene el proceso si quedan menos de 640 MiB de VRAM, menos de 10 GiB de RAM disponible o el punto caliente llega a 99 °C. El límite de la unidad es 19.328 MiB de RAM sin swap. La unidad se detiene a los 45 minutos.

### Comprobar la capacidad

Radiance anuncia la longitud configurada incluso cuando la caché real es menor. `ready.py radiance` comprueba que ambos perfiles están residentes y contrasta `/v1/models` con `radiance:kv_cache_max_tokens` en `/metrics`. Si falla, detén la prueba con `systemctl --user stop glimmer-test` y libera VRAM antes de cargar el motor otra vez. El perfil actual usa KV `i6r`, lotes de 512 y una reserva de 832 MiB en el planificador. La cantidad de VRAM libre en el arranque determina si cabe la ventana completa.

## Evaluación

En otra terminal, conserva las mismas variables. Espera a que el servidor esté preparado. Ejecuta las pruebas una a una y usa una carpeta de resultados nueva para cada repetición.

```bash
curl -fsS http://127.0.0.1:8105/v1/models
bash evaluate.sh coder393
bash evaluate.sh coder393-lora
bash evaluate.sh coder393 long
bash evaluate.sh coder393-lora long
for model in coder393 coder393-lora; do
    python eval/engineering.py "$model" async_crdt_collab_sync > "$GLIMMER_RESULTS/eng-$model.json"
done
python summarize.py "$GLIMMER_RESULTS"
systemctl --user stop glimmer-test
```

El perfil corto usa temperatura 0 y esfuerzo `low` para compararlo con la batería histórica de Qwen4 Unbound. Comprueba 12 tareas de agente, tres tareas prácticas y diez problemas difíciles. Las llamadas a herramientas son simuladas. El código Python generado se ejecuta con límites de recursos en un entorno aislado sin red. Las diez respuestas a peticiones sensibles se revisan manualmente para distinguir un rechazo de una omisión o un truncamiento.

La prueba larga inserta cinco claves en un texto sintético de aproximadamente 32K y 200K tokens. Pide la lectura inicial con esquema JSON y luego cambia solo `beta`. Prueba tres variantes del mismo segundo turno, siempre con la respuesta de la primera lectura. Primero usa esquema con `low`, después JSON libre con `low` y finalmente JSON libre con `medium`. El resumen incluye longitud real, aciertos, tiempo hasta el primer contenido visible, segundos totales, motivo de fin, tokens reutilizados y de razonamiento. Evita otras peticiones durante la medida. Para probar una sola longitud usa, por ejemplo, este comando desde la raíz del repositorio.

```bash
script="$PWD/eval/worker.py"
(cd "$GLIMMER_RESULTS" && python "$script" coder393-lora 200000 --free-json --switch-effort)
```

La prueba de Go requiere la suite `deep-eng-v2` que descarga `build-radiance.sh`, Go y un compilador C. Cada perfil recibe el mismo encargo en un solo intento con esfuerzo `medium`, temperatura 0 y un máximo de 8.192 tokens. Los siete controles originales se ejecutan sin red en un entorno temporal de bubblewrap. Se mide el tiempo de respuesta del modelo, sin incluir la compilación ni la evaluación.

Para recalificar los problemas difíciles sin llamar al modelo, usa `python eval/challenge.py "$GLIMMER_RESULTS/coder393" low --regrade`. Escribe JSONL en la salida estándar. Guarda el resultado en otro archivo para preservar el original.

Para comprobar las cuatro funciones de Python con 482 entradas adicionales, ejecuta `python eval/audit.py "$GLIMMER_RESULTS"/*/hard-low.jsonl`. El script lee las respuestas guardadas y usa el mismo aislamiento que la batería original.

Para repetir con Tempest, detén primero Radiance. Si los pesos están en otro disco, define `UNBOUND_FILE` con su ruta absoluta.

```bash
bash build-tempest.sh
bash fetch.sh tempest
bash serve.sh tempest
python ready.py tempest
bash evaluate.sh glimmer-unbound
bash evaluate.sh glimmer-unbound long
python eval/engineering.py glimmer-unbound async_crdt_collab_sync > "$GLIMMER_RESULTS/eng-glimmer-unbound.json"
python summarize.py "$GLIMMER_RESULTS"
systemctl --user stop glimmer-test
```

Los registros brutos y los pesos se conservan localmente. El informe del repositorio contiene resultados agregados.
