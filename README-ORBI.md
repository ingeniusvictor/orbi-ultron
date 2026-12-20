# ORBI

ORBI es un asistente personal de IA local-first para Windows, personalizado a
partir de Open Ultron y OpenJarvis. Esta primera base cambia la identidad
visible, la palabra de activacion, el HUD, el lanzador y el comando principal,
sin romper el ecosistema tecnico heredado.

## Estado actual

- Nombre y personalidad visibles: **ORBI**.
- Palabra de activacion: **"Orbi"** (tambien tolera transcripciones como
  "Orbit" y "Orby").
- HUD principal: `http://localhost:5173/orbi`.
- Comando nuevo: `orbi`.
- Lanzador de Windows: `Start ORBI.cmd`.
- Cerebro predeterminado: Ollama con `qwen3.5:2b`. El chat local funciona sin API key.
- Reconocimiento en español con Whisper multilingüe, voz neural en español
  latinoamericano y un HUD con identidad visual propia.
- Acciones delicadas: conservan las puertas de confirmacion del proyecto base.
- Compatibilidad: el paquete Python y los endpoints `/v1/ultron/*` mantienen su
  nombre interno para no romper integraciones ni pruebas existentes.

## Arranque para desarrollo

Requisitos: Windows 10/11, Python 3.13, `uv`, Node.js 22 o superior, microfono
y Ollama opcional.

```powershell
uv sync --locked --extra desktop --extra voice --extra ultron-desktop --extra browser
cd frontend
npm ci
cd ..
uv run orbi doctor
```

Para abrir la aplicacion completa, haz doble clic en `Start ORBI.cmd`. Para
trabajar solo con el HUD:

```powershell
uv run orbi gui
```

Luego abre `http://localhost:5173/orbi`.

En el HUD, Ajustes permite elegir la voz neural de ORBI o una voz del navegador.
Edge TTS funciona por internet y recibe el texto que va a leer. En la bandeja
de Windows, el menú **Voz** ofrece Edge, la voz neural local Kokoro en español
y la voz local de Windows. [Preparar Kokoro y ver la comparativa](docs/orbi-voz-y-asistentes.md).

## Perfil personal

Copia [la plantilla de perfil](configs/PERFIL.example.md) a
`%USERPROFILE%\.openjarvis\PERFIL.md` y escribe tus preferencias de trato,
trabajo y formatos. ORBI relee el archivo en cada solicitud al modelo del
equipo. El perfil se añade al contexto del Ollama local y puede aparecer en
la respuesta. Usa una voz local si también quieres que la lectura sea privada.
Para desactivar el perfil, renombra ese archivo.

En [la comparación con Jarvis](docs/orbi-jarvis.md) se documenta cómo usar
Claude Code para desarrollar ORBI con una suscripción y qué queda pendiente.

## Resumen diario y modelos por equipo

Pulsa el icono de calendario en el HUD o di «Orbi, resumen diario» en el
escritorio. El resumen usa reglas sobre los asuntos recientes de Gmail y el
calendario del día. [Conexiones de solo lectura y configuración de Ollama](docs/orbi-resumen.md).

## Configuracion privada

Las claves y datos personales viven fuera del repositorio, en
`%USERPROFILE%\.openjarvis\cloud-keys.env`. Usa
`configs/orbi.env.example` como referencia, pero nunca guardes secretos reales
dentro de Git.

ORBI puede ejecutarse solo con Ollama. NVIDIA, OpenRouter, Gmail, Calendar y
Telegram son integraciones opcionales. Antes de habilitar correo, control del
PC o automatizacion web, revisa `SECURITY-ASSESSMENT.md`.

## Arquitectura

```text
voz / texto
    -> ORBI desktop + HUD (/orbi)
    -> API local (127.0.0.1, endpoints compatibles /v1/ultron)
    -> OmniRoute y proveedores opcionales
    -> Ollama como respaldo local
```

La separacion entre marca publica y API interna es deliberada. Permite seguir
trayendo mejoras del proyecto original mientras ORBI desarrolla una identidad,
experiencia y capacidades propias.

## Hoja de ruta recomendada

1. **Base confiable:** instalacion repetible, diagnostico, pruebas y copias de
   seguridad de configuracion.
2. **Espanol completo:** STT, TTS, prompts, comandos instantaneos y evaluaciones
   de acento/ruido.
3. **Memoria personal:** perfiles, preferencias y memoria con controles claros
   para ver, editar y borrar.
4. **Herramientas seguras:** calendario, correo, archivos y navegador con
   permisos por accion, vista previa y registro auditable.
5. **Proactividad controlada:** rutinas, recordatorios y resumen diario que el
   usuario pueda pausar o limitar.
6. **Calidad continua:** evaluaciones de latencia, exactitud, privacidad,
   recuperacion ante fallos y regresiones de voz.

## Licencia y atribucion

ORBI es un trabajo derivado bajo Apache-2.0. Se conservan `LICENSE`, `NOTICE` y
las atribuciones de Open Ultron, OpenJarvis y los recursos de terceros. ORBI es
independiente y no esta afiliado ni respaldado por sus autores.
