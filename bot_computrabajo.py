import tkinter as tk
from tkinter import messagebox, scrolledtext, simpledialog
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from openai import OpenAI
import time
import random
import os
from threading import Thread
from dotenv import load_dotenv
import psutil

load_dotenv()

user_api_key = ""
client = None
user_job_title = ""
user_summary = ""
user_salary_expectation = ""
num_postulations_to_make = 50
min_delay_oferta = 3.0
max_delay_oferta = 6.0
typing_speed_min = 0.02
typing_speed_max = 0.05

def get_mi_perfil_dinamico():
    if user_summary:
        return f"{user_summary}\nPretension salarial: {user_salary_expectation}"
    return f"Perfil no definido. Pretension salarial: {user_salary_expectation}"

def generar_respuesta_ia(pregunta):
    global client
    if not client:
        return "Error al generar respuesta (cliente IA no inicializado)."
    mi_perfil_actual = get_mi_perfil_dinamico()
    try:
        respuesta = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"Responde como candidato con este perfil: {mi_perfil_actual}. Sé conciso (máx 500 caracteres). Responde directamente."},
                {"role": "user", "content": pregunta},
            ],
            temperature=0.7,
            max_tokens=200,
        )
        return respuesta.choices[0].message.content.strip()
    except Exception as e:
        log_message(f"⚠️ Error en IA: {e}")
        if "pretension" in pregunta.lower():
            return user_salary_expectation
        elif "disponibilidad" in pregunta.lower():
            return "Tengo disponibilidad inmediata."
        return user_summary[:200]


def setup_driver():
    """
    Usa el perfil REAL de Chrome (con cookies) para entrar directo a Computrabajo.
    """
    log_message("Iniciando Chrome con tu perfil REAL...")

    # Ruta portátil para el perfil EXCLUSIVO del bot
    import sys
    import os
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    user_profile_path = os.path.join(base_path, "chrome_bot_profile")

    options = Options()
    options.add_argument(f"--user-data-dir={user_profile_path}")
    options.add_argument("--profile-directory=Default")

    # Opciones de estabilidad
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--ignore-certificate-errors")
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--start-maximized")

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        log_message("✅ Chrome abierto con tu sesión REAL (perfil Default).")
        return driver
    except Exception as e:
        log_message(f"❌ Error al iniciar Chrome con tu perfil real: {str(e)}")
        return None


def detectar_preguntas(driver):
    """
    Detecta los contenedores de preguntas en el formulario de Computrabajo.

    Se basa en los <textarea class="w100 rounded"> que aparecen en
    la pantalla de 'Preguntas de selección'.
    """
    try:
        textareas = driver.find_elements(By.CSS_SELECTOR, "textarea.w100.rounded")
        contenedores = []

        for t in textareas:
            # Usamos el padre directo como contenedor de la pregunta
            try:
                contenedor = t.find_element(By.XPATH, "./..")
                contenedores.append(contenedor)
            except Exception as e:
                log_message(f"⚠️ No se pudo obtener contenedor de una pregunta: {e}")
                continue

        return contenedores

    except Exception as e:
        log_message(f"Error detectando preguntas: {e}")
        return []


def responder_preguntas(driver):
    """
    Rellena las preguntas abiertas si existen.
    Si no hay preguntas, devuelve True igual (no bloquea la postulación).
    """
    log_message("🤖 Buscando preguntas de selección...")

    try:
        # Esperar a que al menos haya algún textarea (si lo hay)
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.TAG_NAME, "textarea"))
        )
    except Exception:
        log_message("No se detectaron textareas visibles. Probablemente no hay preguntas.")
        return True

    contenedores = detectar_preguntas(driver)
    log_message(f"📌 Se detectaron {len(contenedores)} posibles preguntas.")

    # Si no hay preguntas, se considera exito (postulación directa o ya estabas postulado)
    if len(contenedores) == 0:
        return True

    for idx, contenedor in enumerate(contenedores):
        try:
            # Obtener texto de la pregunta
            pregunta = ""
            try:
                # label dentro del contenedor
                label_el = contenedor.find_element(By.TAG_NAME, "label")
                pregunta = label_el.text.strip()
            except Exception:
                # O label hermano anterior
                try:
                    label_el = contenedor.find_element(By.XPATH, ".//preceding-sibling::label[1]")
                    pregunta = label_el.text.strip()
                except Exception:
                    pregunta = f"Pregunta {idx+1}"

            log_message(f"❓ Pregunta {idx+1}: {pregunta}")

            # textarea donde responder
            textarea = contenedor.find_element(By.TAG_NAME, "textarea")

            # Generar respuesta IA
            respuesta = generar_respuesta_ia(pregunta)
            log_message(f"💡 Respuesta generada: {respuesta[:80]}...")

            # Escribir respuesta con efecto de tipeo
            textarea.clear()
            for ch in respuesta:
                textarea.send_keys(ch)
                time.sleep(random.uniform(typing_speed_min, typing_speed_max))

            time.sleep(0.5)

        except Exception as e:
            log_message(f"⚠️ Error procesando pregunta {idx+1}: {e}")
            continue

    # Intentar enviar formulario
    try:
        # Botón de enviar (btnKiller o submit genérico)
        submit_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//input[@id='btnKiller' or (@type='submit' and (contains(@value,'Enviar') or contains(@value,'Continuar')))]"
            ))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
        submit_btn.click()
        log_message("✅ Formulario de preguntas enviado correctamente.")
        time.sleep(2)
        return True
    except Exception as e:
        log_message(f"❌ No se pudo enviar el formulario de preguntas: {e}")
        # Aun asi devolvemos True para no cortar el flujo
        return True


def postular(driver):
    """Busca y hace clic en el botón de postulación y responde preguntas si las hay."""
    try:
        log_message("\n🔄 Intentando hacer clic en el botón de Postulación...")

        selectores = [
            "a.b_primary.big",
            "button.b_primary.big",
            "input[value='Postularme']",
            "a[onclick*='postular']",
        ]

        boton_encontrado = None
        for selector in selectores:
            try:
                boton = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                boton_encontrado = boton
                break
            except Exception:
                continue

        if not boton_encontrado:
            log_message("❌ No se pudo encontrar el botón Postularme después de varios intentos.")
            return False

        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton_encontrado)
        boton_encontrado.click()
        log_message("✅ Clic en Postularme exitoso.")
        time.sleep(3)

        # Siempre intentamos responder preguntas; si no hay, la función devuelve True igual
        responder_preguntas(driver)
        return True

    except Exception as e:
        log_message(f"❌ Error general al postular: {str(e)}")
        return False


def procesar_ofertas_bot():
    """Lógica principal del bot: busca, itera y postula."""
    global client

    # 1. Inicializar cliente de OpenAI
    try:
        client = OpenAI(api_key=user_api_key)
    except Exception as e:
        log_message(f"Error de API Key: No se pudo inicializar el cliente de OpenAI. Error: {e}")
        btn_start_bot.config(state=tk.NORMAL)
        return

    driver = None
    try:
        # 2. Configurar Driver (perfil real)
        driver = setup_driver()
        if driver is None:
            log_message("❌ No se pudo iniciar Chrome. Revisa la configuración del perfil y vuelve a intentarlo.")
            btn_start_bot.config(state=tk.NORMAL)
            return

        # 3. Navegar a la búsqueda
        search_url = f"https://www.computrabajo.cl/trabajo-de-{user_job_title.replace(' ', '-')}"
        log_message(f"🌐 Cargando página de ofertas para '{user_job_title}' en {search_url}...")

        try:
            driver.get(search_url)
            log_message(f"Intentando navegar a: {search_url}")
            time.sleep(5)

            # --- PAUSA PARA LOGIN MANUAL ---
            log_message("⏳ PAUSA: Esperando confirmación de inicio de sesión...")
            messagebox.showinfo(
                "Inicio de Sesión Requerido",
                "Chrome se ha abierto.\n\n"
                "1. Por favor, ve a la ventana de Chrome y verifica que tu sesión en Computrabajo esté iniciada.\n"
                "2. Si no estás logueado, INICIA SESIÓN AHORA MANUALMENTE.\n\n"
                "3. Cuando ya hayas iniciado sesión (o si ya lo estabas), presiona 'Aceptar' en este mensaje para que el bot comience a postular."
            )
            log_message("▶️ Sesión confirmada. Continuando con las postulaciones...")
            # -------------------------------
            
        except Exception as nav_err:
            log_message(f"❌ Error al navegar a {search_url}: {nav_err}")
            driver.quit()
            btn_start_bot.config(state=tk.NORMAL)
            return

        # 4. Encontrar ofertas
        ofertas = WebDriverWait(driver, 25).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "article.box_offer a.js-o-link"))
        )
        log_message(f"🔍 {len(ofertas)} ofertas encontradas para '{user_job_title}'")

        # 5. Iterar y postular
        postulaciones_realizadas = 0
        for idx, oferta in enumerate(ofertas):
            if postulaciones_realizadas >= num_postulations_to_make:
                log_message(f"✅ Se alcanzó el límite de {num_postulations_to_make} postulaciones.")
                break

            try:
                url = oferta.get_attribute("href")
                log_message(
                    f"\n=== OFERTA {idx+1} "
                    f"(Postulaciones: {postulaciones_realizadas}/{num_postulations_to_make}) ==="
                )
                log_message(f"🔗 {url}")

                # Abrir oferta en nueva pestaña
                driver.execute_script(f"window.open('{url}');")
                driver.switch_to.window(driver.window_handles[-1])
                time.sleep(random.uniform(min_delay_oferta, max_delay_oferta))

                if postular(driver):
                    log_message("✅ Postulación procesada.")
                    postulaciones_realizadas += 1
                else:
                    log_message("⚠️ Falló la postulación para esta oferta - Continuando.")

                # Cerrar pestaña de la oferta y volver a la lista
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
                time.sleep(random.uniform(min_delay_oferta, max_delay_oferta))

            except Exception as e:
                log_message(f"🔥 Error procesando oferta {idx+1}: {str(e)}")
                try:
                    if len(driver.window_handles) > 1:
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])
                except Exception:
                    pass
                continue

    except Exception as e:
        log_message(f"🔥 Error crítico general en el proceso: {str(e)}")
    finally:
        # 6. Finalizar
        if driver:
            driver.quit()
            log_message("🛑 Navegador cerrado")
        log_message("\n" + "=" * 50)
        log_message("✨ Proceso de postulación finalizado ✨")
        log_message("=" * 50 + "\n")
        btn_start_bot.config(state=tk.NORMAL)


# --- Interfaz Gráfica con Tkinter ---


def log_message(message):
    """Inserta mensajes en el área de texto del log y hace scroll."""
    if root.winfo_exists():
        log_area.insert(tk.END, message + "\n")
        log_area.see(tk.END)


def start_bot_thread():
    """Valida los campos y lanza el bot en un hilo separado."""
    global user_api_key, user_job_title, user_summary, user_salary_expectation, \
        num_postulations_to_make, min_delay_oferta, max_delay_oferta, \
        typing_speed_min, typing_speed_max

    # 1. Obtener y validar valores de la GUI
    user_api_key = entry_api_key.get().strip()
    user_job_title = entry_job_title.get().strip()
    user_summary = text_summary.get("1.0", tk.END).strip()
    user_salary_expectation = entry_salary.get().strip()

    try:
        num_postulations_to_make = int(entry_num_postulations.get())
        min_delay_oferta = float(entry_min_delay.get())
        max_delay_oferta = float(entry_max_delay.get())
        typing_speed_min = float(entry_typing_min.get())
        typing_speed_max = float(entry_typing_max.get())
    except ValueError:
        messagebox.showerror("Error de Entrada", "Por favor, ingresa números válidos para los campos numéricos.")
        return

    if (
        not user_api_key
        or not user_job_title
        or not user_summary
        or not user_salary_expectation
        or num_postulations_to_make <= 0
        or min_delay_oferta <= 0
        or max_delay_oferta <= 0
        or typing_speed_min <= 0
        or typing_speed_max <= 0
        or min_delay_oferta > max_delay_oferta
        or typing_speed_min > typing_speed_max
    ):
        messagebox.showerror("Error de Configuración", "Por favor, completa todos los campos correctamente.")
        return

    # 2. Preparar e Iniciar
    btn_start_bot.config(state=tk.DISABLED)
    log_area.delete("1.0", tk.END)
    log_message("Iniciando bot de postulaciones...")
    log_message(f"Buscando: {user_job_title}")

    bot_thread = Thread(target=procesar_ofertas_bot)
    bot_thread.start()


# Configuración de la ventana principal
root = tk.Tk()
root.title("🤖 Bot Computrabajo - Creado por Jose Calfullan")
root.geometry("800x700")

# Frame principal
main_frame = tk.Frame(root, padx=10, pady=10)
main_frame.pack(fill=tk.BOTH, expand=True)

# Sección de Configuración
config_frame = tk.LabelFrame(main_frame, text="⚙️ Configuración del Bot", padx=10, pady=10)
config_frame.pack(fill=tk.X, pady=10)

tk.Label(config_frame, text="API Key de OpenAI:").grid(row=0, column=0, sticky=tk.W, pady=2)
entry_api_key = tk.Entry(config_frame, width=50, show='*')
entry_api_key.grid(row=0, column=1, pady=2, sticky=tk.EW)
entry_api_key.insert(0, user_api_key)

tk.Label(config_frame, text="Puesto a buscar:").grid(row=1, column=0, sticky=tk.W, pady=2)
entry_job_title = tk.Entry(config_frame, width=50)
entry_job_title.grid(row=1, column=1, pady=2, sticky=tk.EW)
entry_job_title.insert(0, user_job_title)

tk.Label(config_frame, text="Tu Resumen Profesional/CV (para la IA):").grid(row=2, column=0, sticky=tk.W, pady=2)
text_summary = scrolledtext.ScrolledText(config_frame, wrap=tk.WORD, width=40, height=5)
text_summary.grid(row=2, column=1, pady=2, sticky=tk.EW)
text_summary.insert(tk.END, user_summary)

tk.Label(config_frame, text="Pretensión Salarial:").grid(row=3, column=0, sticky=tk.W, pady=2)
entry_salary = tk.Entry(config_frame, width=50)
entry_salary.grid(row=3, column=1, pady=2, sticky=tk.EW)
entry_salary.insert(0, user_salary_expectation)

tk.Label(config_frame, text="Número de Postulaciones a Realizar:").grid(row=4, column=0, sticky=tk.W, pady=2)
entry_num_postulations = tk.Entry(config_frame, width=10)
entry_num_postulations.grid(row=4, column=1, sticky=tk.W, pady=2)
entry_num_postulations.insert(0, str(num_postulations_to_make))

# Sección de Velocidad
speed_frame = tk.LabelFrame(config_frame, text="⏱️ Velocidad del Bot (segundos)", padx=10, pady=5)
speed_frame.grid(row=5, column=0, columnspan=2, sticky=tk.EW, pady=5)

tk.Label(speed_frame, text="Retraso entre ofertas (Min):").grid(row=0, column=0, sticky=tk.W, pady=2)
entry_min_delay = tk.Entry(speed_frame, width=8)
entry_min_delay.grid(row=0, column=1, pady=2, sticky=tk.W)
entry_min_delay.insert(0, str(min_delay_oferta))

tk.Label(speed_frame, text="Retraso entre ofertas (Max):").grid(row=0, column=2, sticky=tk.W, pady=2)
entry_max_delay = tk.Entry(speed_frame, width=8)
entry_max_delay.grid(row=0, column=3, pady=2, sticky=tk.W)
entry_max_delay.insert(0, str(max_delay_oferta))

tk.Label(speed_frame, text="Velocidad de escritura (Min char):").grid(row=1, column=0, sticky=tk.W, pady=2)
entry_typing_min = tk.Entry(speed_frame, width=8)
entry_typing_min.grid(row=1, column=1, pady=2, sticky=tk.W)
entry_typing_min.insert(0, str(typing_speed_min))

tk.Label(speed_frame, text="Velocidad de escritura (Max char):").grid(row=1, column=2, sticky=tk.W, pady=2)
entry_typing_max = tk.Entry(speed_frame, width=8)
entry_typing_max.grid(row=1, column=3, pady=2, sticky=tk.W)
entry_typing_max.insert(0, str(typing_speed_max))

config_frame.grid_columnconfigure(1, weight=1)

# Botón de Inicio
btn_start_bot = tk.Button(
    main_frame,
    text="🚀 Iniciar Postulautron 🚀",
    command=start_bot_thread,
    height=2,
    bg="#4CAF50",
    fg="white",
    font=("Arial", 12, "bold"),
)
btn_start_bot.pack(pady=15, fill=tk.X)

# Área de Log
log_frame = tk.LabelFrame(main_frame, text="📝 Registro de Actividad", padx=10, pady=10)
log_frame.pack(fill=tk.BOTH, expand=True, pady=10)

log_area = scrolledtext.ScrolledText(
    log_frame,
    wrap=tk.WORD,
    width=80,
    height=15,
    bg="black",
    fg="lime green",
    font=("Consolas", 10),
)
log_area.pack(fill=tk.BOTH, expand=True)

# Mensaje inicial
log_message("Bienvenido a Bot Computrabajo")
log_message("👨‍💻 Creado por: Jose Calfullan | LinkedIn: www.linkedin.com/in/jose-calfullan-00b9362a5")
log_message("==========================================================================")
log_message("El bot abrira Computrabajo con tu cuenta y empezara a postular automaticamente.")
log_message("Revisa las respuestas que genera la IA en las preguntas de selección por si quieres afinarlas.")

root.mainloop()
