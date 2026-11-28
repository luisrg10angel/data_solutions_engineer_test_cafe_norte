# AI_LOG: bitácora de uso de IA



## 1. Herramientas

| Herramienta | Versión / modelo | Uso |
|---|---|---|
| Claude Code (extensión de VS Code) | Modelo Claude Opus 5.5 (`claude-opus-5-5`); versión de la extensión: v2.1.332  | Análisis del enunciado y de los datos, código, pruebas, investigación de precios AWS y redacción |
| uv | 0.13.10 | Entorno y dependencias (no es IA) |
| Ninguna | | |

## 2. Flujo de trabajo

- **Un solo agente**, sin subagentes, sin *plan mode* y sin servidores MCP. El agente trabajó con la terminal (PowerShell), edición de archivos y búsqueda web (solo para precios y disponibilidad regional de AWS).
- **Por fases, con puntos de control humanos:** (1) análisis del enunciado y perfilado de los datos → revisé el análisis y decidí el stack; (2) construcción del pipeline y las pruebas → [Revice a detalle cada parte que se construyo ]; (3) propuesta y README. La IA no hizo commits ni push: esas decisiones fueron mías.
- **Restricción del entorno:** al inicio la máquina no tenía Python, lo instale y quedo resulto. La IA perfiló los datos con PowerShell y .NET. Para leer el Parquet intentó descargar el binario de DuckDB; el control de permisos de Claude Code bloqueó la descarga (ejecutar binarios descargados requiere autorización explícita). Entonces escribió un lector mínimo de Parquet en C#, solo para explorar: no forma parte del entregable porque un parser propio no es código de producción.
- **Validación cruzada deliberada:** las respuestas preliminares salieron de esa exploración en PowerShell. El pipeline final (DuckDB) se escribió por separado, y las pruebas exigen que ambos coincidan.

## 3. Prompts clave

### Prompt 1: análisis del enunciado

> "Quiero que analices de manera perfecta estas instrucciones que vienen en este archivo: …docx. Ya que necesito construir y realizar todo lo que piden, primero indicame que herramientas se recomiendan y te ire dando el Vo.Bo para cada una de ellas, al igual cada decision que vayas a tomar primero tiene que pasar por mi aprovacion"

**Qué devolvió (resumen):** extrajo el .docx y verificó que no hubiera texto oculto. Perfiló las cuatro fuentes y encontró 15 problemas con impacto medido: mapeo de SKUs incompleto, comprobantes CFDI mezclados, Shopify en tres monedas, `"N/A"` en el stock, inventario que solo cubre 45% de los pares tienda-SKU, costos con vigencia, un cuarto archivo no documentado (`exchange_rates.csv`) y fechas que terminan en mar-2026. Calculó las respuestas preliminares bajo varias interpretaciones para ver cuánto cambiaban, y propuso el stack, el plan y un borrador de correo de aclaración.



### Prompt 2: construcción

> "ya instale python y el repositorio que voy a utilizar es este"

**Qué devolvió (resumen):** detectó uv 0.13.10 con Python 3.15.2 (no aparecía en el PATH de la sesión). Revisó en PyPI qué versiones de DuckDB tienen wheel compatible y fijó versiones con al menos dos semanas de publicadas. Probó por separado cada función de DuckDB 2.0 antes de usarla, porque esa versión es posterior al conocimiento del modelo. Construyó el pipeline por capas con 13 controles bloqueantes y 19 pruebas, verificó precios de AWS en fuentes oficiales y escribió la propuesta y el README. Como el mensaje no traía enlace, asumió que el repositorio era el clon local existente y lo dijo explícitamente.


## 5. Decisiones que propuso la IA y que yo validé

| Decisión | Alternativa descartada | Mi postura |
|---|---|---|
| `N/A` = stock desconocido; corta rachas de quiebre (T016 queda como caso dudoso) | Tratar `N/A` como 0 | Nos sirve mejor en casos de stock desconocido definirlo como caso dudoso |
| Rotación solo con pares tienda-SKU que tienen inventario | Ventas de todas las tiendas / inventario de algunas | Da una mayor visibilidad |
| Inferir mapeos por número de producto, marcarlos y detenerse ante contradicciones | Usar solo el mapeo oficial (pierde CN-00001) | Mapear a traves de productos |
| Venta neta = I − E; excluir P, N y T | Sumar todos los comprobantes | De acuerdo a las validaciones es la mejor opcion |
| Hora de Shopify como hora local; e-commerce fuera de la rotación | Convertir como UTC; incluir e-commerce | Normalizar a una sola hora horaria nos da mayor alcance |
| Propuesta en us-east-1 con Quick Sight Author/Reader | mx-central-1 (sin Quick Sight); planes Pro | Esta dentro del presupuesto |

## 6. Cómo validé que el resultado es correcto (más allá de "corre sin error")

- **Dos implementaciones independientes coinciden:** la exploración en PowerShell y el pipeline en DuckDB llegan a las mismas 4 respuestas, y `tests/test_real_data.py` lo verifica en cada corrida.
- **Conciliación al centavo:** la venta neta de cada canal en el modelo es igual a la que se recalcula directamente desde los archivos fuente.
- **Cada regla tiene una prueba con datos construidos a mano**, donde la respuesta correcta se conoce de antemano.
- **Controles bloqueantes:** si una venta queda sin producto, costo o tipo de cambio, el pipeline no publica nada.
- Hice validaciones como recalcular en Excel el margen de CN-00015 o el MoM de un mes.

## 7. Autocrítica

La mayor parte de la ejecución fue de la IA: perfiló los datos, escribió el pipeline y las pruebas, investigó los precios de AWS y redactó los primeros borradores del README, de la propuesta y de esta bitácora. Sin ella me habría tomado varios días; con ella lo resolví en uno. Lo que considero mío es responder por el resultado: revisé las decisiones de interpretación de la sección 5 y dejé mi postura en cada una, corrí el pipeline y las pruebas en mi máquina y recalculé a mano en Excel la venta neta física de marzo de 2026, que coincide al centavo con la del pipeline. La IA también se equivocó (sección 4), y ninguno de esos errores se notaba leyendo el código: aparecieron al ejecutar pruebas o al contrastar con la fuente original. Eso me dejó claro que validar es ejecutar contra casos con respuesta conocida, no revisar que el código se vea bien. Lo que haría distinto: mi primera instrucción fue muy amplia («necesito construir y realizar todo lo que piden») y eso dejó que la IA definiera reglas de negocio que me tocaba fijar a mí antes de escribir código, como qué es venta neta, cómo tratar el stock "N/A" o qué cuenta como rotación. La próxima vez fijaría esas reglas primero y le pediría a la IA implementarlas, no proponerlas. También revisaría el código por partes conforme avanza y no al final, y agregaría integración continua (GitHub Actions) para que las pruebas corran en cada push.
