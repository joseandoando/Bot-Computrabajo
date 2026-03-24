# 🤖 Bot Computrabajo - Automatizador de Postulaciones

¡Hola! Este repositorio contiene la herramienta **Bot Computrabajo**, creada por [Jose Calfullan](https://www.linkedin.com/in/jose-calfullan-00b9362a5). Este bot permite automatizar las postulaciones en Computrabajo.cl de forma inteligente usando Selenium y la API de OpenAI (ChatGPT) para responder automáticamente a las preguntas de selección.

## 🚀 Características
- **100% Portable**: No requiere instalar Python ni webdrivers. Solo haz doble clic en el `.exe`.
- **Inicio de Sesión Inteligente**: Permite iniciar sesión con tu cuenta real y guarda tu sesión para futuros usos.
- **IA Integrada**: Usa GPT-3.5 para leer las preguntas abiertas de los reclutadores y responderlas según tu perfil profesional.
- **Rutas Dinámicas**: Crea su propia subcarpeta `chrome_bot_profile` para mantener la sesión separada de tu navegación diaria.

## 🛠️ Cómo Utilizar la Versión Portable (.exe)

1. Descarga el archivo **`Bot Computrabajo.exe`** desde este repositorio (o desde la sección de Releases).
2. Ponlo en una carpeta vacía de tu preferencia (por ejemplo, en tu Escritorio).
3. Haz doble clic para abrirlo.
4. **Configura el Bot**:
   - Ingresa tu propia **API Key de OpenAI** (es obligatoria para responder las preguntas).
   - Escribe el puesto que buscas (ej. "Ciberseguridad").
   - Pega tu Resumen Profesional / CV (para que la IA sepa cómo responder).
   - Ajusta tu pretensión salarial y cuántas postulaciones quieres hacer.
5. Haz clic en **"Iniciar Postulautron"**.

### ⚠️ Importante en el Primer Uso
La primera vez que uses el programa, se abrirá una ventana de Chrome y el bot se quedará pausado mostrando un mensaje en pantalla. **Debes ir a la ventana de Chrome e iniciar sesión manualmente en Computrabajo con tu correo y contraseña**. Una vez iniciada tu sesión, vuelve al mensaje del bot y presiona **"Aceptar"**. ¡A partir de ahí el bot hará su magia, y en futuros usos, recordará tu entrada automáticamente!

## 📜 Código Fuente (Para Programadores)
Si prefieres revisar el código o ejecutarlo desde Python:
1. Clona el repositorio e instala los requerimientos:
   `pip install selenium webdriver-manager openai python-dotenv psutil`
2. Ejecuta el script base:
   `python bot_computrabajo.py`

---
*Desarrollado para la comunidad automatizadora por Jose Calfullan.*
