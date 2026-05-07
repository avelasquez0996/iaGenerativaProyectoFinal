# Importamos csv para leer y escribir archivos separados por comas.
import csv
# Importamos re para encontrar números de pedido y códigos de producto dentro del texto del usuario.
import re
# Importamos datetime para guardar la fecha y hora de cada acción del agente.
from datetime import datetime
# Importamos Path para construir rutas que funcionen en Windows, Linux o Mac.
from pathlib import Path
# Importamos uuid4 para crear códigos únicos de etiquetas de devolución.
from uuid import uuid4

# Intentamos usar la ruta del archivo cuando el código se ejecuta desde app.py.
try:
    # Guardamos la carpeta donde está este archivo Python.
    RUTA_BASE = Path(__file__).resolve().parent
# Si el código se ejecuta desde un notebook, __file__ no existe.
except NameError:
    # En notebook usamos la carpeta actual de trabajo.
    RUTA_BASE = Path.cwd()

# Definimos la carpeta donde estarán los archivos de datos simulados.
RUTA_DATOS = RUTA_BASE / "datos"
# Definimos la carpeta donde quedarán los registros de observabilidad.
RUTA_REGISTROS = RUTA_BASE / "registros"
# Definimos la carpeta donde se guardarán las etiquetas generadas.
RUTA_ETIQUETAS = RUTA_BASE / "etiquetas"
# Definimos la ruta del archivo CSV con los pedidos simulados.
RUTA_PEDIDOS = RUTA_DATOS / "pedidos_clientes.csv"
# Definimos la ruta del archivo de texto con políticas de EcoMarket.
RUTA_POLITICAS = RUTA_DATOS / "politicas_ecomarket.txt"
# Definimos la ruta del archivo CSV donde se auditan las acciones del agente.
RUTA_LOG = RUTA_REGISTROS / "acciones_agente.csv"

# Creamos un diccionario para convertir palabras comunes del usuario en códigos de producto.
MAPA_PRODUCTOS = {
    # Asociamos la palabra botella con el id real del producto en el catálogo simulado.
    "botella": "ECOBOTELLA-001",
    # Asociamos la palabra cuaderno con el id real del producto en el catálogo simulado.
    "cuaderno": "ECOCUADERNO-002",
    # Asociamos la palabra cargador con el id real del producto en el catálogo simulado.
    "cargador": "ECOCARGADOR-003",
    # Asociamos la palabra crema con el id real del producto en el catálogo simulado.
    "crema": "ECOCREMA-004",
    # Asociamos la palabra bolsa con el id real del producto en el catálogo simulado.
    "bolsa": "ECOBOLSA-005",
}

# Definimos palabras vacías para que el RAG no se confunda con conectores frecuentes.
PALABRAS_VACIAS = {
    # Artículos y conectores frecuentes en español.
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "para", "por", "en", "y", "o",
    # Verbos auxiliares y palabras de pregunta comunes.
    "es", "son", "cual", "cuanto", "cuando", "como", "que", "se", "su", "sus", "mi", "tu",
    # Palabras de baja utilidad en preguntas de soporte.
    "hay", "sobre", "con", "sin", "al", "lo", "me", "puedo", "pueden", "ecoomarket"
}

# Definimos una función para asegurar que existan las carpetas necesarias.
def asegurar_carpetas():
    # Creamos la carpeta de datos si no existe.
    RUTA_DATOS.mkdir(exist_ok=True)
    # Creamos la carpeta de registros si no existe.
    RUTA_REGISTROS.mkdir(exist_ok=True)
    # Creamos la carpeta de etiquetas si no existe.
    RUTA_ETIQUETAS.mkdir(exist_ok=True)

# Definimos una función reutilizable para leer archivos CSV como lista de diccionarios.
def leer_csv_diccionarios(ruta_archivo):
    # Si el archivo no existe, devolvemos una lista vacía para evitar errores fuertes.
    if not ruta_archivo.exists():
        # Retornamos una lista vacía porque no hay datos disponibles.
        return []
    # Abrimos el archivo con codificación UTF-8 para soportar tildes y eñes.
    with ruta_archivo.open("r", encoding="utf-8", newline="") as archivo:
        # Creamos un lector que convierte cada fila en un diccionario.
        lector = csv.DictReader(archivo)
        # Convertimos el lector a lista para poder recorrerlo varias veces.
        return list(lector)

# Definimos una función simple para normalizar texto antes de compararlo.
def normalizar_texto(texto):
    # Convertimos el texto a minúsculas para que la búsqueda no dependa de mayúsculas.
    texto = texto.lower()
    # Reemplazamos vocales con tilde para simplificar coincidencias.
    texto = texto.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
    # Reemplazamos la ñ por n para simplificar búsquedas básicas.
    texto = texto.replace("ñ", "n")
    # Eliminamos símbolos que no aportan a la comparación de palabras.
    texto = re.sub(r"[^a-z0-9\s\-]", " ", texto)
    # Compactamos espacios repetidos en un solo espacio.
    texto = re.sub(r"\s+", " ", texto).strip()
    # Devolvemos el texto ya normalizado.
    return texto

# Definimos una función para tokenizar texto en palabras únicas.
def tokenizar(texto):
    # Normalizamos el texto antes de partirlo en palabras.
    texto_normalizado = normalizar_texto(texto)
    # Convertimos el texto en un conjunto de palabras únicas.
    palabras = set(texto_normalizado.split())
    # Quitamos palabras vacías y palabras demasiado cortas para mejorar la recuperación.
    palabras_utiles = {palabra for palabra in palabras if palabra not in PALABRAS_VACIAS and len(palabra) > 2}
    # Devolvemos solo palabras con mayor valor semántico.
    return palabras_utiles

# Definimos una función para dividir el documento de políticas en fragmentos pequeños.
def dividir_documento_en_fragmentos(texto, maximo_palabras=70):
    # Separamos el documento por líneas para conservar cada política como una unidad natural.
    lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
    # Creamos una lista vacía donde guardaremos los fragmentos.
    fragmentos = []
    # Recorremos cada línea limpia del documento.
    for linea in lineas:
        # Partimos la línea en palabras para revisar su tamaño.
        palabras = linea.split()
        # Si la línea es corta, la agregamos completa como fragmento.
        if len(palabras) <= maximo_palabras:
            # Guardamos la línea completa como fragmento candidato.
            fragmentos.append(linea)
        # Si la línea es larga, la dividimos en bloques de tamaño máximo.
        else:
            # Recorremos la línea en saltos del tamaño máximo definido.
            for inicio in range(0, len(palabras), maximo_palabras):
                # Creamos un fragmento tomando un bloque de palabras.
                fragmento = " ".join(palabras[inicio:inicio + maximo_palabras])
                # Guardamos el fragmento resultante.
                fragmentos.append(fragmento)
    # Devolvemos todos los fragmentos candidatos.
    return fragmentos

# Definimos una función de similitud sencilla para el RAG sin usar librerías externas.
def puntuar_fragmento(pregunta, fragmento):
    # Convertimos la pregunta en un conjunto de palabras.
    palabras_pregunta = tokenizar(pregunta)
    # Convertimos el fragmento en un conjunto de palabras.
    palabras_fragmento = tokenizar(fragmento)
    # Si la pregunta quedó vacía, no podemos calcular similitud.
    if not palabras_pregunta:
        # Devolvemos puntaje cero para evitar divisiones por cero.
        return 0
    # Calculamos cuántas palabras de la pregunta aparecen en el fragmento.
    coincidencias = palabras_pregunta.intersection(palabras_fragmento)
    # Calculamos un puntaje proporcional a las coincidencias encontradas.
    puntaje = len(coincidencias) / len(palabras_pregunta)
    # Devolvemos el puntaje calculado.
    return puntaje

# Definimos la herramienta RAG para responder preguntas sobre políticas.
def consultar_politica_rag(pregunta, cantidad_fragmentos=2):
    # Aseguramos que las carpetas existan antes de operar.
    asegurar_carpetas()
    # Si el archivo de políticas no existe, devolvemos un error controlado.
    if not RUTA_POLITICAS.exists():
        # Retornamos una respuesta estructurada de fallo.
        return {"exito": False, "respuesta": "No encontré el documento de políticas.", "fragmentos": []}
    # Leemos el texto completo de políticas de EcoMarket.
    texto_politicas = RUTA_POLITICAS.read_text(encoding="utf-8")
    # Dividimos el texto en fragmentos recuperables.
    fragmentos = dividir_documento_en_fragmentos(texto_politicas)
    # Creamos una lista para guardar cada fragmento con su puntaje.
    fragmentos_puntuados = []
    # Recorremos cada fragmento de políticas.
    for fragmento in fragmentos:
        # Calculamos la similitud entre la pregunta y el fragmento.
        puntaje = puntuar_fragmento(pregunta, fragmento)
        # Guardamos el puntaje junto al texto del fragmento.
        fragmentos_puntuados.append((puntaje, fragmento))
    # Ordenamos los fragmentos desde el más parecido hasta el menos parecido.
    fragmentos_puntuados.sort(key=lambda elemento: elemento[0], reverse=True)
    # Tomamos solo los mejores fragmentos según la cantidad solicitada.
    mejores_fragmentos = [fragmento for puntaje, fragmento in fragmentos_puntuados[:cantidad_fragmentos] if puntaje > 0]
    # Si no hubo fragmentos relevantes, devolvemos una respuesta de baja confianza.
    if not mejores_fragmentos:
        # Retornamos una respuesta clara para el usuario.
        return {"exito": True, "respuesta": "No encontré una política específica relacionada con tu pregunta.", "fragmentos": []}
    # Construimos una respuesta combinando los fragmentos recuperados.
    respuesta = "Según la política de EcoMarket: " + " ".join(mejores_fragmentos)
    # Devolvemos la respuesta y los fragmentos para transparencia.
    return {"exito": True, "respuesta": respuesta, "fragmentos": mejores_fragmentos}

# Definimos una función para buscar un producto dentro de un pedido.
def buscar_producto_en_pedido(numero_pedido, id_producto):
    # Leemos todos los pedidos simulados desde el CSV.
    pedidos = leer_csv_diccionarios(RUTA_PEDIDOS)
    # Recorremos cada fila del archivo de pedidos.
    for pedido in pedidos:
        # Comparamos el pedido y el producto en mayúsculas para evitar errores de formato.
        mismo_pedido = pedido.get("numero_pedido", "").upper() == numero_pedido.upper()
        # Comparamos el id del producto también en mayúsculas.
        mismo_producto = pedido.get("id_producto", "").upper() == id_producto.upper()
        # Si ambas condiciones se cumplen, encontramos el registro correcto.
        if mismo_pedido and mismo_producto:
            # Devolvemos el registro completo del pedido.
            return pedido
    # Si no encontramos coincidencia, devolvemos None.
    return None

# Definimos la herramienta 1 del agente: verificar elegibilidad del producto.
def verificar_elegibilidad_producto(numero_pedido, id_producto):
    # Aseguramos las carpetas necesarias antes de trabajar.
    asegurar_carpetas()
    # Buscamos el producto dentro del pedido indicado por el usuario.
    pedido = buscar_producto_en_pedido(numero_pedido, id_producto)
    # Si no existe el pedido o el producto, devolvemos un fallo controlado.
    if pedido is None:
        # Retornamos una respuesta estructurada indicando el problema.
        return {
            "exito": False,
            "elegible": False,
            "motivo": "No encontré ese producto dentro del pedido indicado.",
            "pedido": None,
        }
    # Convertimos los días desde compra a entero para aplicar la política de 30 días.
    dias_desde_compra = int(pedido.get("dias_desde_compra", 9999))
    # Leemos el estado del producto desde el pedido.
    estado_producto = pedido.get("estado_producto", "desconocido")
    # Leemos la categoría del producto desde el pedido.
    categoria = pedido.get("categoria", "desconocida")
    # Creamos una lista vacía donde acumularemos razones de no elegibilidad.
    razones = []
    # Validamos si el producto supera el plazo máximo de devolución.
    if dias_desde_compra > 30:
        # Agregamos la razón de rechazo por plazo vencido.
        razones.append("supera el plazo máximo de 30 días")
    # Validamos si el producto llegó dañado y requiere revisión humana.
    if estado_producto == "danado_transporte":
        # Agregamos la razón de escalamiento por evidencia requerida.
        razones.append("requiere revisión humana por posible daño en transporte")
    # Validamos si el producto fue abierto o usado.
    if estado_producto not in ["sin_usar", "sellado"]:
        # Agregamos la razón de rechazo por estado del producto.
        razones.append("el producto no está en estado sin usar o sellado")
    # Validamos una regla especial para cosmética, higiene y alimentos.
    if categoria in ["cosmetica", "higiene", "alimentos"] and estado_producto != "sellado":
        # Agregamos la razón de rechazo para productos sensibles abiertos.
        razones.append("los productos de cosmética, higiene o alimentos deben estar sellados")
    # La devolución es elegible si no hay ninguna razón de rechazo.
    elegible = len(razones) == 0
    # Construimos el motivo final según el resultado.
    motivo = "El producto cumple las reglas de devolución." if elegible else "; ".join(razones)
    # Devolvemos una respuesta estructurada que el agente puede interpretar.
    return {
        "exito": True,
        "elegible": elegible,
        "motivo": motivo,
        "pedido": pedido,
    }

# Definimos la herramienta 2 del agente: generar etiqueta de devolución.
def generar_etiqueta_devolucion(numero_pedido, id_producto):
    # Aseguramos que la carpeta de etiquetas exista.
    asegurar_carpetas()
    # Reutilizamos la herramienta de elegibilidad para evitar generar etiquetas inválidas.
    verificacion = verificar_elegibilidad_producto(numero_pedido, id_producto)
    # Si la verificación falla, devolvemos el error sin crear etiqueta.
    if not verificacion["exito"]:
        # Retornamos el motivo de fallo al agente.
        return {"exito": False, "motivo": verificacion["motivo"], "ruta_etiqueta": None}
    # Si el producto no es elegible, tampoco generamos etiqueta.
    if not verificacion["elegible"]:
        # Retornamos el motivo de no elegibilidad al agente.
        return {"exito": False, "motivo": verificacion["motivo"], "ruta_etiqueta": None}
    # Recuperamos los datos del pedido validado.
    pedido = verificacion["pedido"]
    # Creamos un código corto y único para la autorización de devolución.
    codigo_autorizacion = "DEV-" + uuid4().hex[:8].upper()
    # Definimos el nombre del archivo de etiqueta usando pedido, producto y código.
    nombre_archivo = f"etiqueta_{numero_pedido}_{id_producto}_{codigo_autorizacion}.txt"
    # Construimos la ruta completa donde se guardará la etiqueta.
    ruta_etiqueta = RUTA_ETIQUETAS / nombre_archivo
    # Construimos el contenido de la etiqueta simulada.
    contenido_etiqueta = f"""
    ETIQUETA DE DEVOLUCIÓN - EcoMarket
    Código de autorización: {codigo_autorizacion}
    Pedido: {numero_pedido}
    Producto: {id_producto}
    Nombre del producto: {pedido.get('nombre_producto')}
    Cliente: {pedido.get('id_cliente')}
    Dirección de retorno: Centro Logístico EcoMarket, Bodega Verde 12, Cali, Colombia
    Instrucción: reutiliza el empaque original cuando sea posible.
    """.strip()
    # Guardamos la etiqueta como archivo de texto para simular la generación del documento logístico.
    ruta_etiqueta.write_text(contenido_etiqueta, encoding="utf-8")
    # Devolvemos la información de éxito para que el agente responda al usuario.
    return {
        "exito": True,
        "motivo": "Etiqueta generada correctamente.",
        "codigo_autorizacion": codigo_autorizacion,
        "ruta_etiqueta": str(ruta_etiqueta),
    }

# Definimos la herramienta 3 de apoyo: registrar acciones para observabilidad.
def registrar_accion(prompt_usuario, intencion, herramienta, resultado):
    # Aseguramos que la carpeta de registros exista.
    asegurar_carpetas()
    # Definimos las columnas del archivo de auditoría.
    columnas = ["fecha_hora", "prompt_usuario", "intencion", "herramienta", "resultado"]
    # Revisamos si el archivo ya existe para saber si debemos escribir encabezado.
    archivo_existe = RUTA_LOG.exists()
    # Abrimos el archivo en modo append para no borrar registros anteriores.
    with RUTA_LOG.open("a", encoding="utf-8", newline="") as archivo:
        # Creamos un escritor de diccionarios para escribir filas con nombres de columnas.
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        # Si el archivo no existía, escribimos el encabezado una sola vez.
        if not archivo_existe:
            # Escribimos los nombres de columnas en la primera fila.
            escritor.writeheader()
        # Escribimos una fila con la acción ejecutada por el agente.
        escritor.writerow({
            # Guardamos la fecha y hora exacta del evento.
            "fecha_hora": datetime.now().isoformat(timespec="seconds"),
            # Guardamos el mensaje original para depuración.
            "prompt_usuario": prompt_usuario,
            # Guardamos la intención detectada por el router.
            "intencion": intencion,
            # Guardamos el nombre de la herramienta usada.
            "herramienta": herramienta,
            # Guardamos un resumen textual del resultado.
            "resultado": resultado,
        })

# Definimos una función para extraer el número de pedido del mensaje del usuario.
def extraer_numero_pedido(texto_usuario):
    # Buscamos formatos como PED-1001 sin importar mayúsculas.
    coincidencia = re.search(r"PED-\d+", texto_usuario.upper())
    # Si encontramos el formato completo, lo retornamos.
    if coincidencia:
        # Devolvemos el número de pedido estandarizado.
        return coincidencia.group(0)
    # Buscamos formatos como pedido 1001 para convertirlos a PED-1001.
    coincidencia_simple = re.search(r"pedido\s*(\d+)", normalizar_texto(texto_usuario))
    # Si encontramos solo el número, lo convertimos al formato oficial.
    if coincidencia_simple:
        # Devolvemos el número con prefijo PED-.
        return "PED-" + coincidencia_simple.group(1)
    # Si no encontramos pedido, devolvemos None.
    return None

# Definimos una función para extraer el id de producto del mensaje del usuario.
def extraer_id_producto(texto_usuario):
    # Buscamos códigos como ECOBOTELLA-001 o ECOCARGADOR-003.
    coincidencia = re.search(r"ECO[A-Z]+-\d+", texto_usuario.upper())
    # Si encontramos un código de producto, lo retornamos.
    if coincidencia:
        # Devolvemos el id de producto estandarizado.
        return coincidencia.group(0)
    # Normalizamos el texto para buscar palabras clave de productos.
    texto_normalizado = normalizar_texto(texto_usuario)
    # Recorremos cada palabra conocida del mapa de productos.
    for palabra, id_producto in MAPA_PRODUCTOS.items():
        # Si la palabra aparece en el mensaje, usamos el id asociado.
        if palabra in texto_normalizado:
            # Devolvemos el id encontrado por palabra clave.
            return id_producto
    # Si no encontramos producto, devolvemos None.
    return None

# Definimos una función router para clasificar la intención del usuario.
def clasificar_intencion(texto_usuario):
    # Normalizamos el texto para comparar palabras de forma robusta.
    texto_normalizado = normalizar_texto(texto_usuario)
    # Definimos palabras que indican una pregunta de políticas o soporte general.
    palabras_politica = ["politica", "plazo", "garantia", "envio", "regla", "aceptan", "requisito"]
    # Definimos frases que indican una acción real de devolución.
    frases_accion_devolucion = [
        # El usuario quiere devolver un producto.
        "quiero devolver",
        # El usuario necesita devolver un producto.
        "necesito devolver",
        # El usuario desea devolver un producto.
        "deseo devolver",
        # El usuario quiere hacer una devolución.
        "hacer una devolucion",
        # El usuario quiere solicitar una devolución.
        "solicitar una devolucion",
        # El usuario quiere iniciar una devolución.
        "iniciar devolucion",
        # El usuario pide generar una etiqueta.
        "generar etiqueta",
        # El usuario pide crear una etiqueta.
        "crear etiqueta",
        # El usuario pide procesar una devolución.
        "procesar devolucion",
        # El usuario habla de reembolso como acción transaccional.
        "reembolso",
        # El usuario usa una forma directa con artículo masculino.
        "devolver el",
        # El usuario usa una forma directa con artículo femenino.
        "devolver la",
        # El usuario usa una forma directa posesiva.
        "devolver mi",
    ]
    # Definimos palabras que indican saludo o conversación básica.
    palabras_saludo = ["hola", "buenos", "buenas", "gracias", "ayuda"]
    # Si el usuario pregunta por política, priorizamos RAG aunque mencione devoluciones.
    if any(palabra in texto_normalizado for palabra in palabras_politica):
        # Retornamos la ruta que recupera información del documento de políticas.
        return "consulta_rag"
    # Si alguna frase de acción aparece, clasificamos como devolución.
    if any(frase in texto_normalizado for frase in frases_accion_devolucion):
        # Retornamos la ruta del agente que usa herramientas transaccionales.
        return "devolucion"
    # Si aparece devolución junto a verbos de intención, también es una solicitud transaccional.
    if "devolucion" in texto_normalizado and any(verbo in texto_normalizado for verbo in ["quiero", "necesito", "deseo", "hacer", "solicitar", "iniciar"]):
        # Retornamos la ruta del agente que usa herramientas transaccionales.
        return "devolucion"
    # Si aparece devolver como verbo, asumimos una solicitud de acción.
    if "devolver" in texto_normalizado:
        # Retornamos la ruta del agente que usa herramientas transaccionales.
        return "devolucion"
    # Si el mensaje parece saludo, clasificamos como conversación.
    if any(palabra in texto_normalizado for palabra in palabras_saludo):
        # Retornamos una ruta directa sin herramientas.
        return "conversacion"
    # Si no hay señales claras, usamos RAG como ruta segura de soporte.
    return "consulta_rag"

# Definimos una función para responder mensajes simples sin herramientas.
def responder_conversacion(texto_usuario):
    # Construimos una respuesta amable y orientada a los casos soportados.
    respuesta = (
        "Hola, soy el asistente de EcoMarket. Puedo ayudarte con políticas de devolución "
        "o iniciar una devolución si me das el número de pedido y el producto."
    )
    # Devolvemos la respuesta directa.
    return respuesta

# Definimos el agente principal que decide qué herramienta usar y cómo responder.
def ejecutar_agente(prompt_usuario):
    # Aseguramos que existan carpetas de datos, registros y etiquetas.
    asegurar_carpetas()
    # Limpiamos espacios al inicio y al final del mensaje del usuario.
    prompt_limpio = prompt_usuario.strip()
    # Si el usuario no escribió nada, respondemos con una guía breve.
    if not prompt_limpio:
        # Construimos una respuesta de validación de entrada.
        return {
            "respuesta": "Por favor escribe una solicitud para que pueda ayudarte.",
            "intencion": "entrada_vacia",
            "herramientas_usadas": [],
            "datos": {},
        }
    # Clasificamos la intención usando el router del agente.
    intencion = clasificar_intencion(prompt_limpio)
    # Creamos una lista para registrar las herramientas utilizadas durante esta ejecución.
    herramientas_usadas = []
    # Si la intención es devolución, seguimos el flujo transaccional.
    if intencion == "devolucion":
        # Extraemos el número de pedido desde el prompt.
        numero_pedido = extraer_numero_pedido(prompt_limpio)
        # Extraemos el producto desde el prompt.
        id_producto = extraer_id_producto(prompt_limpio)
        # Si falta el pedido o el producto, pedimos la información faltante.
        if not numero_pedido or not id_producto:
            # Construimos una lista con los datos faltantes.
            faltantes = []
            # Revisamos si falta número de pedido.
            if not numero_pedido:
                # Agregamos el dato faltante a la lista.
                faltantes.append("número de pedido, por ejemplo PED-1001")
            # Revisamos si falta id de producto.
            if not id_producto:
                # Agregamos el dato faltante a la lista.
                faltantes.append("producto o id de producto, por ejemplo ECOBOTELLA-001")
            # Construimos una respuesta clara para completar datos.
            respuesta = "Para iniciar la devolución necesito: " + " y ".join(faltantes) + "."
            # Registramos que el agente no llamó herramientas por datos incompletos.
            registrar_accion(prompt_limpio, intencion, "router", "datos_faltantes")
            # Devolvemos la respuesta estructurada.
            return {
                "respuesta": respuesta,
                "intencion": intencion,
                "herramientas_usadas": herramientas_usadas,
                "datos": {"numero_pedido": numero_pedido, "id_producto": id_producto},
            }
        # Llamamos la herramienta de verificación de elegibilidad.
        verificacion = verificar_elegibilidad_producto(numero_pedido, id_producto)
        # Registramos el uso de la herramienta de elegibilidad.
        herramientas_usadas.append("verificar_elegibilidad_producto")
        # Guardamos la acción en el log de observabilidad.
        registrar_accion(prompt_limpio, intencion, "verificar_elegibilidad_producto", verificacion["motivo"])
        # Si el pedido o producto no existe, respondemos sin seguir a etiqueta.
        if not verificacion["exito"]:
            # Construimos una respuesta de error amigable.
            respuesta = f"No pude validar la devolución: {verificacion['motivo']}"
            # Devolvemos la respuesta estructurada.
            return {
                "respuesta": respuesta,
                "intencion": intencion,
                "herramientas_usadas": herramientas_usadas,
                "datos": {"numero_pedido": numero_pedido, "id_producto": id_producto, "verificacion": verificacion},
            }
        # Si el producto no es elegible, explicamos el motivo y sugerimos asesor humano.
        if not verificacion["elegible"]:
            # Construimos la respuesta de rechazo con causa concreta.
            respuesta = (
                f"Tu producto {id_producto} del pedido {numero_pedido} no es elegible para devolución automática. "
                f"Motivo: {verificacion['motivo']}. Si crees que hay un error, puedo escalar el caso a un asesor humano."
            )
            # Devolvemos la respuesta estructurada.
            return {
                "respuesta": respuesta,
                "intencion": intencion,
                "herramientas_usadas": herramientas_usadas,
                "datos": {"numero_pedido": numero_pedido, "id_producto": id_producto, "verificacion": verificacion},
            }
        # Si el producto sí es elegible, llamamos la herramienta de generación de etiqueta.
        etiqueta = generar_etiqueta_devolucion(numero_pedido, id_producto)
        # Registramos el uso de la herramienta de etiqueta.
        herramientas_usadas.append("generar_etiqueta_devolucion")
        # Guardamos la acción de generación en el log.
        registrar_accion(prompt_limpio, intencion, "generar_etiqueta_devolucion", etiqueta["motivo"])
        # Si la etiqueta se generó con éxito, construimos la respuesta final.
        if etiqueta["exito"]:
            # Construimos una respuesta amigable con código y ruta de etiqueta.
            respuesta = (
                f"¡Listo! El producto {id_producto} del pedido {numero_pedido} es elegible para devolución. "
                f"Generé la etiqueta con código {etiqueta['codigo_autorizacion']}. "
                f"Archivo de etiqueta: {etiqueta['ruta_etiqueta']}. "
                "Recuerda reutilizar el empaque original cuando sea posible."
            )
        # Si hubo un fallo inesperado al generar etiqueta, lo explicamos.
        else:
            # Construimos respuesta de error controlado.
            respuesta = f"El producto es elegible, pero no pude generar la etiqueta. Motivo: {etiqueta['motivo']}"
        # Devolvemos el resultado del flujo de devolución.
        return {
            "respuesta": respuesta,
            "intencion": intencion,
            "herramientas_usadas": herramientas_usadas,
            "datos": {"numero_pedido": numero_pedido, "id_producto": id_producto, "verificacion": verificacion, "etiqueta": etiqueta},
        }
    # Si la intención es consulta RAG, usamos la herramienta de recuperación de políticas.
    if intencion == "consulta_rag":
        # Llamamos la herramienta RAG con la pregunta del usuario.
        resultado_rag = consultar_politica_rag(prompt_limpio)
        # Registramos el uso de la herramienta RAG.
        herramientas_usadas.append("consultar_politica_rag")
        # Guardamos la acción en el log.
        registrar_accion(prompt_limpio, intencion, "consultar_politica_rag", resultado_rag["respuesta"])
        # Devolvemos la respuesta de políticas con fragmentos de contexto.
        return {
            "respuesta": resultado_rag["respuesta"],
            "intencion": intencion,
            "herramientas_usadas": herramientas_usadas,
            "datos": resultado_rag,
        }
    # Si la intención es conversación, respondemos directamente.
    respuesta = responder_conversacion(prompt_limpio)
    # Registramos que no se usaron herramientas transaccionales.
    registrar_accion(prompt_limpio, intencion, "respuesta_directa", respuesta)
    # Devolvemos la respuesta directa.
    return {
        "respuesta": respuesta,
        "intencion": intencion,
        "herramientas_usadas": herramientas_usadas,
        "datos": {},
    }

# Definimos una función de pruebas para evaluar el comportamiento del agente.
def ejecutar_pruebas_demo():
    # Creamos una lista de prompts que cubren éxito, fallo, RAG y conversación.
    prompts_prueba = [
        # Caso exitoso: producto dentro de plazo y sin usar.
        "Quiero devolver la botella del pedido PED-1001.",
        # Caso fallido: producto fuera del plazo de 30 días.
        "Necesito devolver el cargador solar ECOCARGADOR-003 del pedido PED-1002.",
        # Caso RAG: pregunta sobre política general.
        "¿Cuál es el plazo para devoluciones en EcoMarket?",
        # Caso conversación: saludo sin acción.
        "Hola, necesito ayuda.",
        # Caso error controlado: faltan datos para iniciar devolución.
        "Deseo hacer una devolución pero no recuerdo el número de pedido.",
    ]
    # Creamos una lista vacía para guardar los resultados.
    resultados = []
    # Recorremos cada prompt de prueba.
    for prompt in prompts_prueba:
        # Ejecutamos el agente con el prompt actual.
        resultado = ejecutar_agente(prompt)
        # Guardamos un resumen para revisar el comportamiento.
        resultados.append({
            # Guardamos el prompt original.
            "prompt": prompt,
            # Guardamos la intención detectada.
            "intencion": resultado["intencion"],
            # Guardamos las herramientas usadas.
            "herramientas": ", ".join(resultado["herramientas_usadas"]),
            # Guardamos la respuesta generada.
            "respuesta": resultado["respuesta"],
        })
    # Devolvemos la lista de resultados de prueba.
    return resultados
