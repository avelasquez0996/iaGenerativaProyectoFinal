# Proyecto Final: Agente de IA para Automatización de Devoluciones - EcoMarket

Este paquete contiene una implementación completa y ejecutable de un agente de IA para automatizar devoluciones de productos en EcoMarket. La solución incluye una arquitectura tipo router con una ruta RAG para preguntas de políticas y una ruta agentic workflow para verificar elegibilidad y generar etiquetas de devolución.

## Archivos incluidos

- `EcoMarket_Agente_IA_Devoluciones.ipynb`: notebook completo con diseño, código comentado línea a línea, pruebas, análisis crítico y despliegue.
- `motor_agente.py`: módulo reutilizable con el agente, herramientas, RAG simple y observabilidad.
- `app.py`: interfaz web en Streamlit.
- `datos/pedidos_clientes.csv`: base de pedidos simulada.
- `datos/politicas_ecomarket.txt`: documento de políticas para la ruta RAG.
- `datos/pruebas_agente.csv`: prompts de evaluación.
- `diagramas/flujo_devolucion.mmd`: diagrama Mermaid del flujo de trabajo.
- `registros/`: carpeta donde se guardan los logs del agente.
- `etiquetas/`: carpeta donde se crean etiquetas simuladas.
- `requirements.txt`: dependencias necesarias.

## Ejecución local

1. Instala dependencias:

```bash
pip install -r requirements.txt
```

2. Abre el notebook:

```bash
jupyter notebook EcoMarket_Agente_IA_Devoluciones.ipynb
```

3. Ejecuta la interfaz web:

```bash
streamlit run app.py
```



- `Quiero devolver la botella del pedido PED-1001.`
- `Necesito devolver el cargador solar ECOCARGADOR-003 del pedido PED-1002.`
- `¿Cuál es el plazo para devoluciones en EcoMarket?`
- `Deseo hacer una devolución pero no recuerdo el número de pedido.`
