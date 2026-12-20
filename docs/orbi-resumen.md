# Resumen diario de ORBI

En el HUD, pulsa **Resumen diario** o escribe «resumen diario». En el
escritorio puedes decir «Orbi, resumen diario» para escucharlo con la voz
instalada en Windows. El HUD muestra el informe como texto. ORBI excluye
el resultado del historial del modelo y de la síntesis de voz en internet.

El informe revisa los 20 asuntos sin leer más recientes en la bandeja de
entrada. Prioriza plazos explícitos y marcas de prioridad, y separa
solicitudes de confirmación sin plazo visible. Los asuntos son señales,
por lo que un plazo incluido solo en el cuerpo puede quedar fuera del informe.
La agenda usa la hora local de Windows e incluye las citas recurrentes y los
eventos de todo el día. Cada fuente indica si falta conexión.

## Conectar las cuentas de este equipo

El resumen usa un consentimiento OAuth separado del conector general de
ORBI. Solicita `gmail.metadata`, que permite leer encabezados y etiquetas,
y `calendar.events.readonly`, que permite leer eventos. El lector consulta
el buzón sin modificar etiquetas o marcar como leído, y consulta el calendario
principal sin modificar eventos. [Permisos de Gmail](https://developers.google.com/workspace/gmail/api/auth/scopes).

1. En Google Cloud, activa **Gmail API** y **Google Calendar API** en un
   proyecto dedicado. En Google Auth Platform, configura la audiencia de
   prueba y agrega tu cuenta como usuario de prueba. En **Acceso a los datos**,
   registra `https://www.googleapis.com/auth/gmail.metadata` y
   `https://www.googleapis.com/auth/calendar.events.readonly`. En **Clientes**,
   crea un cliente OAuth de tipo **Aplicación de escritorio** y descarga el JSON
   fuera del repositorio. [Configuración oficial de Google](https://developers.google.com/workspace/gmail/api/quickstart/python).
2. Desde la carpeta de ORBI, instala las dependencias y conecta tu cuenta.

   ```powershell
   uv sync --locked --extra desktop --extra voice --extra ultron-desktop --extra browser --extra channel-gmail
   .\.venv\Scripts\orbi.exe brief connect "C:\Ruta\al\client_secret.json"
   .\.venv\Scripts\orbi.exe brief show
   ```

3. Autoriza solo los dos permisos de lectura en el navegador. El token se
   guarda en `%USERPROFILE%\.openjarvis\orbi-brief-google-token.json`.
   Conserva el token y el JSON de Google fuera del repositorio.

En modo de prueba para usuarios externos, Google vence el token de renovación
después de siete días. Cuando ORBI pida reconectar, vuelve a ejecutar
`orbi brief connect` con el mismo JSON. [Vigencia de los tokens de Google](https://developers.google.com/identity/protocols/oauth2#expiration).

Como alternativa para Calendar, configura `google_calendar_ics` en
`%USERPROFILE%\.openjarvis\daily-brief.toml` con el enlace secreto iCal
del calendario. [Plantilla local](../configs/daily-brief.example.toml).
[Ayuda de Google Calendar](https://support.google.com/calendar/answer/37648).

## Mismo ORBI en dos equipos

El resumen es independiente del modelo. Para conversación, ORBI toma el
modelo configurado en Ollama en cada equipo. En Windows, desde la carpeta
del repositorio:

```powershell
# Ryzen sin VRAM dedicada
ollama pull qwen3.5:2b
uv run orbi config set intelligence.default_model qwen3.5:2b

# HP con 6 GB de VRAM y 32 GB de RAM
ollama pull qwen3.5:4b-q4_K_M
uv run orbi config set intelligence.default_model qwen3.5:4b-q4_K_M
```

Elige el bloque de tu equipo y reinicia ORBI. La configuración debe tener
`engine.default = "ollama"`. Si quieres cambiar el modelo temporalmente
en una sesión de PowerShell, usa `ORBI_LOCAL_MODEL` en el entorno antes
de iniciar ORBI. El contexto local comienza en 4096 tokens. Puedes ajustarlo
con `ORBI_LOCAL_CONTEXT`. Cada equipo conserva su propia configuración.

Para comparar modelos, usa los mismos ejemplos de conversación en español y
comprueba `ollama ps` mientras están cargados. Un GGUF de 5.3 GB puede necesitar
más de 6 GB al sumar el contexto y la memoria de ejecución. Un modelo híbrido
CPU/GPU puede cargar en el HP con más latencia. [Tamaños de Qwen](https://ollama.com/library/qwen3.5).
[Cómo comprobar la memoria en Ollama](https://docs.ollama.com/faq#how-can-i-tell-if-my-model-was-loaded-onto-the-gpu).

Como pruebas de conversación aisladas, compara un
[Qwen3.5 4B obliterado Q4_K_M](https://huggingface.co/mradermacher/Qwen3.5-4B-OBLITERATED-GGUF)
con un [Qwen3.5 9B modificado Q4_K_M](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive).
Son variantes comunitarias. La modificación y la cuantización afectan la
calidad de las respuestas. Elige el modelo según su precisión y tiempo en
tu equipo. El resumen seguirá usando el lector de solo lectura.

En el HP, prueba primero el 4B. Prueba el 9B si aceptas repartir memoria
entre CPU y GPU. Cada comando descarga el GGUF en el equipo que lo ejecuta.

```powershell
ollama run hf.co/mradermacher/Qwen3.5-4B-OBLITERATED-GGUF:Q4_K_M
ollama run hf.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive:Q4_K_M
```

Cuando elijas uno, usa su nombre tal como aparece en `ollama list` como
`intelligence.default_model` y reinicia ORBI.
[Importar GGUF con Ollama](https://huggingface.co/docs/hub/es/ollama).

## Qué cubre una suscripción

Ollama ejecuta el modelo en tu PC sin cuenta de Claude ni clave de IA.
Puedes usar tu plan de ChatGPT para trabajar en el código con Codex. La
API de OpenAI se factura por separado. OpenAI permite usar planes ChatGPT
dentro de aplicaciones participantes mediante su conexión oficial.
ORBI usa Ollama para este flujo y el resumen funciona sin llamar a un modelo.
[Codex y ChatGPT](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan).
[Planes en apps participantes](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites).
[Facturación de la API](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).
