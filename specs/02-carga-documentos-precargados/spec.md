# Especificación: Carga de documentos precargados

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/tL6We3iU/2-fase-2-2-carga-de-documentos-precargados (tarjeta "[Fase 2] 2. Carga de documentos precargados", tablero "My Web Agent")

## 1. Descripción
Fase 2 de "My Web Agent" (agente RAG sobre documentos propios). Se construye la carga de los documentos que vienen precargados en la carpeta `data/` (PDF, TXT, DOCX, CSV): se leen con `SimpleDirectoryReader` de LlamaIndex y cada documento conserva el nombre de su archivo de origen. Es la entrada de las fases de chunking, embeddings e índice (tarjeta 3, bloqueada por esta).

Depende de la tarea 1 (terminada). Puede avanzar en paralelo con la tarjeta 6 (UI con motor falso) y con el set de preguntas de la tarjeta 8.

## 2. Resultado esperado
El código de las fases siguientes puede llamar a una función que recibe una carpeta (por defecto `data/`) y obtiene la lista de documentos con texto y nombre de archivo, sin que un archivo problemático rompa la carga. El repositorio trae documentos de ejemplo de los cuatro formatos.

## 3. Alcance
**Incluye:**
- Función de carga para PDF, TXT, DOCX y CSV, incluyendo subcarpetas.
- Nombre del archivo de origen en los metadatos.
- Warnings para archivos omitidos.
- Carpeta `data/` con un ejemplo versionado de cada formato, de contenido inventado.
- Dependencias de lectura necesarias en `requirements.txt`.
- Pruebas unitarias sin API key ni costo.
- Nota en el README sobre `data/` y los formatos soportados.

**No incluye:**
- Chunking, embeddings, índice en Chroma ni motor de preguntas (tarjetas 3 a 5).
- Interfaz o subida de archivos por el usuario; cambios en `app.py`.
- OCR de PDFs escaneados o de imágenes.
- Otros formatos (XLSX, PPTX, MD, HTML, etc.).
- El set de preguntas de la tarjeta 8.

## 4. Usuarios y casos de uso
- **Persona desarrolladora:** deja sus documentos en `data/` y usa la función de carga desde la fase de indexado.
- No hay usuario final ni interfaz en esta tarea.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | Cargar con `SimpleDirectoryReader` los archivos `.pdf`, `.txt`, `.docx` y `.csv` de la carpeta indicada (por defecto `data/`) y devolver documentos con texto no vacío. La extensión no distingue mayúsculas. | Alta |
| RF-02 | Incluir las subcarpetas, a cualquier profundidad. | Alta |
| RF-03 | Guardar en los metadatos de cada documento el nombre del archivo de origen (`file_name`). | Alta |
| RF-04 | Omitir los archivos de formato no soportado con un warning que nombre el archivo, y seguir con los demás. | Alta |
| RF-05 | Omitir con un warning que nombre el archivo los archivos soportados que estén corruptos, no se puedan decodificar o no tengan texto extraíble, y seguir con los demás. | Alta |
| RF-06 | Devolver una lista vacía, sin excepción, si la carpeta está vacía, no contiene archivos cargables o no existe. | Alta |
| RF-07 | Incluir en `data/` un documento de ejemplo de cada formato soportado. | Media |
| RF-08 | El texto de un CSV incluye los nombres de columna además de las filas. | Media |

## 6. Requisitos no funcionales
- La carga funciona sin `OPENAI_API_KEY` y sin llamadas de red.
- Dependencias nuevas fijadas con `==`, como las existentes.
- Los ejemplos versionados no contienen datos personales ni confidenciales y son pequeños.
- Sin requisito de rendimiento: se espera un conjunto pequeño de documentos.

## 7. Datos, entradas y salidas
- **Entrada:** ruta de una carpeta (por defecto `data/` en la raíz del proyecto, sin depender del directorio desde el que se ejecute).
- **Salida:** lista de `Document` de LlamaIndex. Un archivo puede producir **varios documentos** (un PDF produce uno por página); todos llevan el mismo `file_name`.
- **Orden:** determinista, por ruta del archivo.
- No hay persistencia.

## 8. Integraciones y dependencias
- `llama-index` (`SimpleDirectoryReader`), ya presente.
- Nuevas: `llama-index-readers-file` y `pypdf` (PDF), `docx2txt` (DOCX) y `cryptography` (PDF cifrados con AES).
- No usa la API de OpenAI.

## 9. Errores y casos límite
| Caso | Comportamiento |
|------|----------------|
| Formato no soportado (p. ej. `.png`, `.xlsx`, sin extensión) | Warning, se omite |
| Archivo corrupto (p. ej. PDF o DOCX inválido) | Warning, se omite |
| Archivo vacío o solo con espacios; PDF escaneado | Warning, se omite |
| PDF con algunas páginas sin texto | Se devuelven las páginas con texto; las demás se descartan sin warning |
| TXT o CSV que no está en UTF-8 | Warning, se omite (no se pierden caracteres en silencio) |
| Archivos o carpetas ocultos (nombre que empieza con `.`) | Se ignoran sin warning |
| Carpeta vacía o inexistente | Lista vacía; la inexistente además emite warning |
| La ruta indicada es un archivo | Lista vacía y warning |
| CSV con solo encabezado | Se carga con el encabezado como texto |
| CSV con solo separadores (comas) y espacios | Warning, se omite |
| Mismo nombre en dos subcarpetas | Se cargan ambos |
| Falta una librería de lectura instalada | Error visible; no se trata como archivo corrupto |

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | una carpeta con un PDF, un TXT, un DOCX y un CSV válidos | se cargan los documentos | hay al menos un documento por archivo y todos tienen texto no vacío que corresponde al contenido del archivo |
| CA-02 | RF-01 | un archivo válido con extensión en mayúsculas (`NOTA.TXT`) | se cargan los documentos | se carga igual que en minúsculas |
| CA-03 | RF-02 | un archivo soportado dentro de una subcarpeta | se cargan los documentos | aparece en el resultado |
| CA-04 | RF-03 | los archivos de CA-01 | se revisan los metadatos | cada documento tiene `file_name` igual al nombre de su archivo de origen |
| CA-05 | RF-04 | una carpeta con un archivo no soportado y uno válido | se cargan los documentos | se devuelve solo el válido, hay un warning que nombra al otro y no hay excepción |
| CA-06 | RF-05 | una carpeta con un archivo soportado corrupto, vacío o no UTF-8 y otro válido | se cargan los documentos | se devuelve solo el válido, hay un warning que nombra al otro y no hay excepción |
| CA-07 | RF-06 | una carpeta vacía (o solo con ocultos) | se cargan los documentos | se devuelve `[]` sin excepción |
| CA-08 | RF-06 | una ruta que no existe | se cargan los documentos | se devuelve `[]` con un warning y sin excepción |
| CA-10 | RF-08 | un CSV con encabezado y filas | se cargan los documentos | el texto contiene los nombres de columna y los valores |
| CA-11 | RF-06 | una ruta que apunta a un archivo | se cargan los documentos | se devuelve `[]` con un warning y sin excepción |
| CA-09 | RF-07 | el repositorio recién clonado con dependencias instaladas | se cargan los documentos sin indicar carpeta | se obtienen documentos de los cuatro formatos, sin warnings |

## 11. Supuestos
- Carpeta inexistente se trata como vacía (la tarjeta solo menciona la vacía).
- TXT y CSV se esperan en UTF-8 (con o sin BOM).
- El orden por ruta distingue mayúsculas y es igual en Windows y Linux.
- No hay tratamiento especial de enlaces simbólicos.
- La función solo se expone como módulo; conectarla a la aplicación corresponde a fases posteriores.
- El metadato "nombre de archivo" es `file_name` (el que usa LlamaIndex); se conservan los demás metadatos por defecto.

## 12. Preguntas abiertas
Ninguna.
