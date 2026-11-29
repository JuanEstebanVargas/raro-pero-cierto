# Conectar Instagram (una sola vez, unos 15 minutos)

Estos pasos los haces tú porque requieren tus cuentas y contraseñas. **Nunca pegues el token en un chat**: va directo a los secretos de GitHub.

## 1. Cuenta de Instagram profesional

1. Crea la cuenta (sugerido: `@raroperocierto`; si está tomado, `@raropero.cierto` o `@raroperociertooficial`).
2. Perfil → Menú → Configuración → Tipo de cuenta y herramientas → Cambiar a cuenta profesional → **Creador**.
3. Nombre: Raro Pero Cierto. Bio sugerida: "Un dato raro al día. Y es verdad: siempre con la fuente."

## 2. App de Meta y token

1. Entra en https://developers.facebook.com/apps con tu Facebook y pulsa **Crear app**.
2. Caso de uso: **Administrar mensajes y contenido en Instagram** (API de Instagram con inicio de sesión de Instagram). No necesitas página de Facebook.
3. En la configuración de la API con inicio de sesión de Instagram, pulsa **Agregar cuenta** / **Generar token**, inicia sesión con la cuenta nueva y acepta los permisos de publicación (`instagram_business_content_publish`) y estadísticas (`instagram_business_manage_insights`).
4. Copia el **token** y el **ID de la cuenta de Instagram** que aparece junto a ella.

La app puede quedarse en modo desarrollo: solo publica en tu propia cuenta, así que no necesita revisión de Meta.

## 3. Secretos en GitHub

En el repositorio → Settings → Secrets and variables → Actions → **New repository secret**:

| Nombre | Valor |
| --- | --- |
| `IG_TOKEN` | el token del paso 2 |
| `IG_USER_ID` | el ID de la cuenta del paso 2 |
| `CLAUDE_CODE_OAUTH_TOKEN` | token de Claude Code para producir los videos solos (ver paso 5) |
| `GH_PAT` (opcional, recomendado) | token de GitHub "fine-grained" con acceso solo a este repositorio y permiso **Secrets: Read and write**; sirve para renovar el token de Instagram solo |

Y en Settings → Actions → General → Workflow permissions: **Read and write permissions**.

## 4. Probar

Actions → **Publicar reel del día** → Run workflow → `solo_probar = 1`. Debe decir qué video publicaría. Luego ejecútalo con `0` para la primera publicación real.

## 5. Producción automática con Claude Code

El flujo **Producir reel del día** ejecuta la skill `dato-diario` cada mañana con tu suscripción Claude Pro (sin API de pago).

1. En tu computador, con Claude Code instalado, ejecuta `claude setup-token` e inicia sesión con tu cuenta de Claude.
2. Copia el token que imprime (dura un año) y guárdalo como secreto `CLAUDE_CODE_OAUTH_TOKEN` (paso 3).
3. Actions → **Producir reel del día** → Run workflow. En unos 20 a 40 minutos debe aparecer un video nuevo en `salida/`.

Cada producción gasta cupo de Claude Pro. Si se agota, ese día no se produce y llega una alerta; al día siguiente se reintenta solo.

## 6. Alertas

Cuando algo falla, el sistema abre una issue con la etiqueta `alerta` en el repositorio y GitHub te avisa por correo (revisa que tengas activadas las notificaciones de este repositorio: botón **Watch** → **All activity** o **Custom → Issues**). La issue se cierra sola cuando el problema se resuelve. Alertas posibles:

- **La cuenta lleva más de un día sin publicar** (revisión cada 6 h).
- **Falló la producción del reel** / **falta configurar la producción automática**.
- **Falló la publicación del reel** / **hoy no hubo reel**.
- **Instagram no entrega las métricas**: el token no tiene el permiso de estadísticas. Genera uno nuevo en el paso 2 marcando `instagram_business_manage_insights` y reemplaza `IG_TOKEN`.
