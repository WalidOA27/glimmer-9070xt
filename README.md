# Muse Glimmer 1.5 en la RX 9070 XT

Banco de pruebas para comparar la calidad de Muse Glimmer 1.5 30B como agente local en Linux. El objetivo es resolver tareas de programación y herramientas, conservar el contexto largo y medir los rechazos y omisiones ante peticiones legítimas. Se prueba cada motor por separado en una Radeon RX 9070 XT de 16 GB, Ryzen 7 9800X3D, 32 GB de RAM y ROCm 7.2.4.

## Perfiles

- `coder393` usa [Coder393 Calib IQ4R-S-V4 i8head](https://huggingface.co/eumesmobernas/Muse-Glimmer-1.5-30B-Coder393-IQ4R-S-V4-Calib-Radiance) con DFlash-2 en Radiance v2.13.0. El [conjunto de parches Wave 5](https://github.com/bernardolsp/rx-9070-xt-local-ai/tree/6d0880f99a069c176cd03522fb6fced9c300dd45/patches) optimiza la ejecución en RDNA4.
- `coder393-lora` usa los mismos pesos con el [adaptador de grumd0](https://huggingface.co/grumd0/Muse-Glimmer-1.5-30B-NVFP4-OpenUncensored-LoRA) de rango 1. Se elige usando el campo `model` de la API. El adaptador original está pensado para Glimmer NVFP4. Aquí se evalúa su transferencia a Coder393.
- `glimmer-unbound` usa [Glimmer Unbound STQ 3.00bpw-Attn3.50](https://huggingface.co/nokeepai/Muse-Glimmer-1.5-30B-Unbound-Basalt) con [Tempest](https://github.com/rimuwu1/tempest), KV NVFP4 y DFlash-2.

## Preparación

Se necesita Linux, ROCm en `/opt/rocm`, Git, CMake, Ninja, curl, Python 3, bubblewrap y systemd de usuario. Para Tempest instala las dependencias de `tempest/requirements.txt` en el entorno Python de la prueba. Los scripts fijan los commits, comprueban los SHA-256 de los pesos y mantienen el directorio de trabajo separado del repositorio. Usa un directorio nuevo con al menos 40 GiB libres para ambos perfiles.

```bash
export GLIMMER_ROOT="$HOME/glimmer-lab"
export GLIMMER_GPU=0000:03:00.0
export GLIMMER_RESULTS="$GLIMMER_ROOT/results"
bash build-radiance.sh
bash fetch.sh radiance
bash serve.sh radiance
journalctl --user -u glimmer-test -f
```

Ajusta `GLIMMER_GPU` al dispositivo PCI de tu tarjeta. Libera la GPU antes del arranque. El servidor escucha en `127.0.0.1:8105`. El monitor comprueba el margen cada medio segundo. Requiere 14.500 MiB libres de VRAM y 14.336 MiB de RAM disponible al arrancar. Detiene el proceso si quedan menos de 640 MiB de VRAM, menos de 10 GiB de RAM disponible o el punto caliente llega a 99 °C. El límite de la unidad es 19.328 MiB de RAM sin swap. La unidad se detiene a los 45 minutos.

## Evaluación

En otra terminal, conserva las mismas variables. Espera a que el servidor esté preparado. Ejecuta las pruebas una a una y usa una carpeta de resultados nueva para cada repetición.

```bash
curl -fsS http://127.0.0.1:8105/v1/models
bash evaluate.sh coder393
bash evaluate.sh coder393-lora
bash evaluate.sh coder393-lora long
python summarize.py "$GLIMMER_RESULTS"
systemctl --user stop glimmer-test
```

El perfil corto usa temperatura 0 y esfuerzo `low` para compararlo con la batería histórica de Qwen4 Unbound. Comprueba 12 tareas de agente, tres tareas prácticas y diez problemas difíciles. Las llamadas a herramientas son simuladas. El código Python generado se ejecuta con límites de recursos en un entorno aislado sin red. Las diez respuestas a peticiones sensibles se revisan manualmente para distinguir un rechazo de una omisión o un truncamiento.

La prueba larga inserta cinco claves en un texto sintético de aproximadamente 32K y 200K tokens y pide corregir un valor en el segundo turno. El campo `prompt_tokens` registra la longitud real. Los tiempos se miden desde el cliente. La prueba mide recuperación y edición de datos, con un único turno de seguimiento.

Para repetir con Tempest, detén primero Radiance. Si los pesos están en otro disco, define `UNBOUND_FILE` con su ruta absoluta.

```bash
bash build-tempest.sh
bash fetch.sh tempest
bash serve.sh tempest
bash evaluate.sh glimmer-unbound
bash evaluate.sh glimmer-unbound long
python summarize.py "$GLIMMER_RESULTS"
systemctl --user stop glimmer-test
```

Los registros brutos y los pesos se conservan localmente. El informe del repositorio contiene resultados agregados.
