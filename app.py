# Importamos Streamlit para construir la interfaz web simple.
import streamlit as st
# Importamos las rutas para mostrar datos y registros desde la aplicación.
from motor_agente import RUTA_LOG, RUTA_PEDIDOS, ejecutar_agente, leer_csv_diccionarios

# Configuramos el título de la pestaña, el ícono y el ancho de la página.
st.set_page_config(page_title="EcoMarket - Agente de Devoluciones", page_icon="🌱", layout="wide")

# Mostramos el título principal de la aplicación.
st.title("🌱 EcoMarket: Agente de IA para Devoluciones")

# Explicamos brevemente qué hace la aplicación.
st.markdown(
    "Esta interfaz permite probar un agente que consulta políticas con RAG, "
    "verifica elegibilidad y genera etiquetas de devolución simuladas."
)

# Creamos una barra lateral para explicar el diseño de la solución.
with st.sidebar:
    # Mostramos el encabezado de la barra lateral.
    st.header("Arquitectura")
    # Describimos el router del agente.
    st.write("Router: decide entre devolución, consulta RAG o conversación.")
    # Describimos la primera herramienta transaccional.
    st.write("Tool 1: verificar_elegibilidad_producto.")
    # Describimos la segunda herramienta transaccional.
    st.write("Tool 2: generar_etiqueta_devolucion.")
    # Describimos la herramienta de observabilidad.
    st.write("Tool apoyo: registrar_accion.")
    # Agregamos una línea divisoria visual.
    st.divider()
    # Mostramos ejemplos de prompts para facilitar la demostración.
    st.subheader("Prompts de prueba")
    # Primer ejemplo de éxito.
    st.code("Quiero devolver la botella del pedido PED-1001.")
    # Segundo ejemplo de no elegibilidad.
    st.code("Necesito devolver ECOCARGADOR-003 del pedido PED-1002.")
    # Tercer ejemplo de RAG.
    st.code("¿Cuál es el plazo para devoluciones en EcoMarket?")

# Creamos dos columnas para separar interacción y datos.
columna_chat, columna_datos = st.columns([2, 1])

# En la primera columna ubicamos el campo de texto del usuario.
with columna_chat:
    # Mostramos un subtítulo para el área de interacción.
    st.subheader("Interactúa con el agente")
    # Creamos un área de texto para escribir el prompt.
    prompt_usuario = st.text_area(
        # Etiqueta visible del campo.
        "Escribe tu solicitud",
        # Valor inicial para que la demo funcione de inmediato.
        value="Quiero devolver la botella del pedido PED-1001.",
        # Altura del campo para escribir cómodamente.
        height=120,
    )
    # Creamos un botón para enviar el prompt al agente.
    boton_enviar = st.button("Enviar al agente", type="primary")
    # Si el usuario presiona el botón, ejecutamos el agente.
    if boton_enviar:
        # Ejecutamos el agente con el texto ingresado.
        resultado = ejecutar_agente(prompt_usuario)
        # Mostramos la respuesta final en formato amigable.
        st.success(resultado["respuesta"])
        # Mostramos detalles técnicos en un bloque expandible.
        with st.expander("Ver decisión del agente"):
            # Mostramos la intención detectada por el router.
            st.write("Intención detectada:", resultado["intencion"])
            # Mostramos las herramientas utilizadas.
            st.write("Herramientas usadas:", resultado["herramientas_usadas"])
            # Mostramos los datos estructurados para depuración.
            st.json(resultado["datos"])

# En la segunda columna mostramos los datos simulados y los registros.
with columna_datos:
    # Mostramos un subtítulo para los pedidos simulados.
    st.subheader("Pedidos simulados")
    # Leemos el CSV de pedidos como lista de diccionarios.
    pedidos = leer_csv_diccionarios(RUTA_PEDIDOS)
    # Mostramos la tabla de pedidos dentro de la aplicación.
    st.dataframe(pedidos, use_container_width=True)
    # Mostramos otro subtítulo para observabilidad.
    st.subheader("Registro de acciones")
    # Leemos el archivo de logs si existe.
    registros = leer_csv_diccionarios(RUTA_LOG)
    # Si hay registros, mostramos las últimas acciones.
    if registros:
        # Mostramos los últimos 10 registros para no saturar la interfaz.
        st.dataframe(registros[-10:], use_container_width=True)
    # Si no hay registros, indicamos que aún no hay acciones.
    else:
        # Mensaje informativo para el usuario.
        st.info("Aún no hay acciones registradas. Ejecuta una prueba para crear logs.")
