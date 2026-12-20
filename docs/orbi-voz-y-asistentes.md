# Voz y referencias para mejorar ORBI

ORBI ya usa Ollama, Whisper local en español, activación por voz y respuestas
por frases mientras llega el texto. La memoria de archivos y el resumen de
correo y calendario tienen sus propios comandos. El primer cambio de esta
comparación añade una salida neural local al escritorio.

## Voz neural local en Windows

Desde la carpeta del repositorio, prepara los archivos públicos de la voz una
vez por equipo. Si ya están en la caché de Hugging Face, puedes pasar al menú.

```powershell
uv sync --locked --extra desktop --extra voice --extra ultron-desktop --extra browser --extra channel-gmail
.\.venv\Scripts\hf.exe download hexgrad/Kokoro-82M config.json kokoro-v1_0.pth voices/ef_dora.pt
```

Abre ORBI y elige **Voz → Neural local en español (Kokoro)** en el icono de
la bandeja. Usa el perfil `ef_dora` en CPU y carga los pesos y la voz desde la
caché. Si faltan archivos o falla la síntesis, usa la voz local de Windows.
El resumen privado sigue usando la voz de Windows. Esta elección controla
la aplicación de bandeja. El HUD tiene su selector en Ajustes.
[Voces en español de Kokoro](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md#spanish).

En una prueba en este PC con los archivos descargados y Hugging Face sin red,
la primera frase tardó 18,1 s por la inicialización. Las dos siguientes
tardaron 1,3 y 1,7 s en sintetizarse. La prueba mide la síntesis sin micrófono,
Ollama ni tiempo hasta la reproducción.

## Medir un turno de voz

Con ORBI cerrado, ejecútalo desde PowerShell con el diagnóstico habilitado.
Selecciona Kokoro en **Voz**, di una frase y deja que ORBI comience a responder.

```powershell
$env:ORBI_VOICE_TIMING = '1'
& '.\Start ORBI.cmd'
```

Busca la última medición en el archivo local del escritorio.

```powershell
Select-String -Path "$env:USERPROFILE\.openjarvis\desktop.log" -Pattern 'ORBI_VOICE_TIMING fin_a_audio_ms=' |
  Select-Object -Last 1 -ExpandProperty Line
```

`fin_a_audio_ms` estima el intervalo desde el último bloque con voz hasta
el primer audio de la respuesta. Incluye el búfer indicado por el dispositivo
de salida y el silencio inicial de la frase sintetizada. `deteccion_ms` mide
la espera antes de transcribir, `stt_ms` la transcripción, `texto_ms` la espera
del primer fragmento de texto, `frase_ms` la espera hasta enviar la primera
frase a síntesis y `tts_ms` la síntesis de esa frase. La línea emite tiempos,
sin grabar audio ni transcripciones. El estimado se mide en el software de
audio de Windows y tiene una resolución de 80 ms del lado de la captura.

### Resultados en el Ryzen 7 4700U

Tres pasadas por versión con la misma frase en español, Whisper `base` en CPU,
Qwen 3.5 de 2B (`Q4_K_M`) y Kokoro. La prueba alimentó un clip al lector
de voz y usó el dispositivo de salida de Windows para reproducir la respuesta.

| Entrega del texto de Ollama | Fin de frase a primer audio estimado | Mediana |
| --- | --- | --- |
| Respuesta completa | 17,76 s · 5,37 s · 5,76 s | 5,76 s |
| Fragmentos en tiempo real | 3,92 s · 5,02 s · 4,90 s | 4,90 s |

La primera ejecución con el flujo anterior tuvo una espera de Ollama más
alta que las otras dos. Con entrega por fragmentos, el primer texto llegó
aproximadamente 0,13 s después de pedir la respuesta en estos turnos. La
voz aún espera una frase completa para sintetizarla.

## Qué tomar de cada proyecto

| Referencia | Qué llevar a ORBI |
| --- | --- |
| [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) | Medir latencia y calidad juntas. Reutilizar `orbi memory index` para bibliotecas de carpetas que elijas y comparar si las respuestas recuperan el archivo correcto. |
| [Local AI Voice Assistant](https://github.com/AmirMohammadiKarbalaei/local-ai-voice-assistant) | Usar Kokoro para la voz local y reservar el modelo pesado para solicitudes explícitas. Los comandos de agenda y correo ya tienen un camino directo en ORBI. |
| [JARVIS Local](https://github.com/tudormatei/jarvis-local) | Medir desde que terminas de hablar hasta que empiezas a oír la respuesta. El autor publica 1,9–2,0 s en su configuración. Su implementación usa Parakeet v2. Para la comparación en español conviene usar [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), que incluye español, y evaluar [Pocket TTS](https://github.com/kyutai-labs/pocket-tts) como alternativa de CPU con síntesis por fragmentos. |
| [llm-guy/jarvis](https://github.com/llm-guy/jarvis) | Mantener acciones cortas y predecibles para consultas como la hora y la agenda. Probar frases en español que se parezcan entre sí para verificar qué acción activa cada una. |
| [Open Interpreter](https://github.com/openinterpreter/openinterpreter) y [fork clásico](https://github.com/endolith/open-interpreter) | Tomar la vista previa y la aprobación antes de ejecutar cambios locales. Para automatizaciones de escritorio, empezar con tareas concretas sobre carpetas elegidas por el usuario. |
| [Leon](https://github.com/leon-ai/leon) | Distinguir preferencias que la persona quiere guardar, contexto reciente y documentos. Reutilizar el perfil y la memoria de ORBI con acciones visibles para revisar, corregir y borrar datos. |
| [Javis OS](https://github.com/blogminhquy/javis-os) | Hacer portables las rutinas y habilidades revisables al cambiar de modelo o equipo. Si se añade MCP, empezar por herramientas de lectura habilitadas individualmente. |
| [CyberVerse](https://github.com/Lynpoint/CyberVerse) | Separar los estados del avatar de los motores de voz. El orbe de ORBI ya refleja escucha, procesamiento y habla. Usar esos estados para mejorar la respuesta visual antes de evaluar video en tiempo real. |

## Orden de validación

1. En el **Ryzen sin VRAM**, medir Whisper `base` en CPU, Qwen 3.5 de 2B y las
   voces Windows y Kokoro. Medir el primer uso tras abrir ORBI y los turnos
   siguientes por separado.
2. En el **HP de 6 GB**, usar Qwen 3.5 de 4B como referencia y mantener la voz
   en CPU. Comparar Whisper y Parakeet v3 con las mismas frases en español.
   Medir la memoria mientras transcripción y Ollama coinciden. Probar un
   modelo más grande por turno si el incremento de memoria y espera es viable.
3. Para voz, registrar el tiempo entre el final de la frase y el primer audio,
   tiempo de transcripción y errores con nombres, fechas y ruido. Para memoria,
   verificar que ORBI cite el archivo correcto y respete qué carpetas se eligieron.
