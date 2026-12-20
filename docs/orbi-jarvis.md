# Qué incorpora ORBI de las guías Jarvis

## Comparación

| Base | Qué aporta | Decisión para ORBI |
| --- | --- | --- |
| Open Ultron | App para Windows, palabra de activación, voz, pantalla y control de acciones locales | Conservar el orbe, la transcripción y el diseño modular. Adaptar la identidad y el flujo principal al español. |
| Jarvis de AI Colega | Perfil de negocio, modelo intercambiable, memoria y recetas de trabajo. Correo y calendario con permisos de lectura al inicio. | Incorporar un perfil editable fuera del repo. Probar un primer flujo de lectura antes de integrar más cuentas o canales. |
| Jarvis de Adrián Álvarez | Contexto, conexiones, habilidades y autonomía. Su primer proceso repetible es un resumen diario que después programa. | Diseñar un resumen a demanda, con datos simulados al principio. Verificar que funciona antes de automatizarlo y mostrar el resultado en el HUD. |

Fuentes: [Open Ultron](https://github.com/codeWithNitish01/OpenUltron),
[AI Colega](https://aicolega.com/es/guias/asistente-ia-tipo-jarvis-para-negocio/) y
[El mapa de mi Jarvis](https://app.notion.com/p/El-mapa-de-mi-Jarvis-las-4-capas-y-los-8-pasos-3e65639562328150aeb3dc0694f2a24a).

## Dónde entra la suscripción de Claude

La guía de Notion ejecuta su asistente dentro de Claude o Claude Code, con la
cuenta del usuario y las capacidades de esas apps. AI Colega usa Claude Code
para construir la interfaz y deja que un agente se encargue de las consultas.
Son dos usos distintos.

OpenClaw también documenta una integración que llama al ejecutable oficial
de Claude Code ya autenticado en el mismo equipo. OpenClaw declara que esa
vía está autorizada para su integración y que las consultas cuentan para el
límite de la suscripción. Anthropic distingue entre ejecutar el binario
oficial bajo sus condiciones y ofrecer autenticación con Claude o intermediar
credenciales de usuarios en una app propia.
[Proveedor Anthropic de OpenClaw](https://docs.openclaw.ai/providers/anthropic).
[Condiciones de Claude Code](https://code.claude.com/docs/en/legal-and-compliance).

En ORBI, Ollama procesa la conversación habitual sin clave. Para desarrollar
ORBI con una suscripción elegible, abre la carpeta del repo en el cliente
oficial Claude Code y autentícate con tu cuenta. Si algún día ORBI incorpora
Claude como opción para sus usuarios, la integración y su facturación se
deberán verificar con Anthropic antes de ofrecerla.
[Configuración oficial de Claude Code](https://code.claude.com/docs/en/setup).

## Orden de trabajo

1. **Contexto.** El perfil local ofrece tono y preferencias de trabajo. La
   prueba de aceptación es que ORBI cambie su respuesta al editar el perfil.
2. **Conexiones.** Probar agenda y correo en lectura con cuentas de prueba.
   Mostrar fechas y remitentes de origen en el resumen.
3. **Primera habilidad.** Preparar un resumen del día a demanda con agenda,
   pendientes y borradores. Verificar la diferencia entre datos de origen y
   sugerencias del modelo.
4. **Autonomía.** Programar el mismo resumen tras verificarlo manualmente.
   El proceso local requiere que ORBI esté en ejecución. Trabajar con la PC
   apagada requeriría un servicio en un equipo remoto o en la nube.
