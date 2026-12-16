# Casos de prueba: Carga de documentos precargados

- **Especificación:** specs/02-carga-documentos-precargados/spec.md
- **Arquitectura:** specs/02-carga-documentos-precargados/architecture.md

Salvo indicación, las pruebas unitarias llaman a `load_documents()` sobre una carpeta `tmp_path`, con las librerías de lectura reales, y capturan los warnings con `caplog`. "Válido" significa que contiene una frase única y conocida, para comprobar el texto real y no solo que no esté vacío.

## Matriz de casos de prueba

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | unitaria | feliz | Un PDF, un TXT, un DOCX y un CSV válidos, cada uno con una frase distinta | Cargar la carpeta | Al menos un documento por archivo; cada texto contiene la frase de su archivo. El PDF y el DOCX no contienen bytes ni marcas internas (`%PDF`, `PK`); no hay warnings |
| CP-02 | CA-01 | unitaria | borde | TXT y CSV en UTF-8 con BOM, con tildes y "ñ" | Cargar la carpeta | Los acentos se conservan y el texto no empieza con `﻿` |
| CP-03 | CA-01 | unitaria | borde | PDF de 3 páginas; la segunda sin texto | Cargar la carpeta | 2 documentos con texto, mismo `file_name`, sin warnings |
| CP-04 | CA-01 | unitaria | error | Archivos válidos; simular que falta `docx2txt` (o `pypdf`) de modo que la lectura lance `ImportError` | Cargar la carpeta | El error se propaga; no se convierte en warning ni en omisión |
| CP-05 | CA-01 | unitaria | error | PDF y DOCX válidos; simular que el paquete `llama-index-readers-file` completo no está instalado | Cargar la carpeta | Error visible (spec, sección 9). No se devuelve el contenido leído como texto plano |
| CP-06 | CA-01 | unitaria | seguridad | `OPENAI_API_KEY` ausente y conexiones de socket bloqueadas; los cuatro formatos | Cargar la carpeta | La carga termina igual que en CP-01, sin intentos de red |
| CP-07 | CA-01 | unitaria | borde | Varios archivos creados en orden no alfabético, en la raíz y en subcarpetas; nombres en minúsculas | Cargar dos veces seguidas | Ambas listas tienen el mismo orden, por ruta; no se duplican documentos ni quedan resultados de la primera carga |
| CP-08 | CA-02 | unitaria | feliz | `NOTA.TXT` válido | Cargar la carpeta | Se carga con su texto y `file_name == "NOTA.TXT"`, sin warnings |
| CP-09 | CA-02 | unitaria | borde | `A.PDF`, `B.Docx`, `C.CsV` válidos | Cargar la carpeta | Los tres se leen con el lector de su formato (texto real, no binario), sin warnings |
| CP-10 | CA-03 | unitaria | feliz | Un TXT válido en `sub/` | Cargar la carpeta raíz | El documento aparece en el resultado |
| CP-11 | CA-03 | unitaria | borde | Archivos válidos en `a/b/c/d/`, uno por formato; una carpeta vacía intermedia | Cargar la carpeta raíz | Aparecen todos, sin warnings ni excepción por las carpetas |
| CP-12 | CA-03 | unitaria | borde | `uno/nota.txt` y `dos/nota.txt` con textos distintos | Cargar la carpeta raíz | Se cargan ambos, cada uno con su texto y `file_name == "nota.txt"` |
| CP-13 | CA-03 | unitaria | borde | La carpeta indicada está dentro de una carpeta oculta (`tmp_path/.oculta/data/`), como ocurre en un worktree bajo `.claude/` | Cargar esa carpeta | Se cargan sus archivos visibles: la regla de ocultos no se aplica a los ancestros de la carpeta indicada |
| CP-14 | CA-03 | unitaria | borde | Una subcarpeta llamada `informe.pdf/` con un TXT válido dentro | Cargar la carpeta raíz | Se trata como carpeta: se carga el TXT, sin warning ni excepción |
| CP-15 | CA-04 | unitaria | feliz | Los archivos de CA-01, con el PDF de varias páginas | Revisar `metadata` de cada documento | Todos tienen `file_name` igual al nombre del archivo (sin ruta), incluidas todas las páginas del PDF |
| CP-16 | CA-04 | unitaria | borde | Nombres con espacios, tildes, "ñ" y varios puntos (`informe año 1.v2.txt`) | Cargar la carpeta | `file_name` es idéntico al nombre en disco |
| CP-17 | CA-05 | unitaria | feliz | `foto.png` y `nota.txt` | Cargar la carpeta | Solo el TXT; un warning que nombra `foto.png`; sin excepción |
| CP-18 | CA-05 | unitaria | borde | `datos.xlsx`, `leeme.md`, `pagina.html`, `LICENSE` (sin extensión), `nota.txt.bak`, `~$doc.docx` (temporal de Word) y un TXT válido | Cargar la carpeta | Solo el TXT; un warning por cada uno de los demás que lo nombra. Ninguno se lee como texto plano |
| CP-19 | CA-05 | unitaria | error | Carpeta con solo archivos no soportados | Cargar la carpeta | `[]`, un warning por archivo, sin excepción |
| CP-20 | CA-06 | unitaria | feliz | `roto.pdf` con bytes basura y un TXT válido | Cargar la carpeta | Solo el TXT; un warning que nombra `roto.pdf`; sin excepción ni traza impresa como única señal |
| CP-21 | CA-06 | unitaria | error | `roto.docx` (no es un ZIP) y un DOCX truncado, más un válido | Cargar la carpeta | Solo el válido; un warning por cada corrupto |
| CP-22 | CA-06 | unitaria | borde | TXT, PDF, DOCX y CSV de 0 bytes, más un TXT válido | Cargar la carpeta | Solo el válido; cuatro warnings, uno por archivo |
| CP-23 | CA-06 | unitaria | borde | TXT solo con espacios y saltos de línea; DOCX sin texto; CSV solo con comas o solo con encabezado; más un válido | Cargar la carpeta | Los archivos sin texto se omiten con warning. El CSV con solo comas se omite con warning; el de solo encabezado se carga con el encabezado (no se omite) |
| CP-24 | CA-06 | unitaria | borde | PDF escaneado (solo imagen) y un TXT válido | Cargar la carpeta | Solo el TXT; un warning que nombra el PDF |
| CP-25 | CA-06 | unitaria | error | TXT y CSV en Latin-1 con "á", "ñ", más un válido | Cargar la carpeta | Solo el válido; un warning por cada uno; ningún texto con caracteres perdidos |
| CP-26 | CA-06 | unitaria | error | PDF protegido con contraseña y un TXT válido | Cargar la carpeta | Solo el TXT; warning que nombra el PDF; sin excepción ni petición de contraseña |
| CP-27 | CA-06 | unitaria | error | Simular `PermissionError` (o archivo borrado tras el recorrido) en uno de dos archivos | Cargar la carpeta | El otro se carga; warning que nombra el fallido; sin excepción |
| CP-28 | CA-06 | unitaria | borde | El archivo corrupto está ordenado primero, en medio y último entre archivos válidos, en una subcarpeta | Cargar la carpeta | Se cargan todos los válidos; el warning identifica la ruta del corrupto, no la de otro |
| CP-29 | CA-07 | unitaria | feliz | Carpeta vacía | Cargar la carpeta | `[]`, sin excepción y sin warnings |
| CP-30 | CA-07 | unitaria | borde | Solo `.env`, `.DS_Store`, `.nota.txt`, `.oculta/nota.txt` y `sub/.x.pdf` | Cargar la carpeta | `[]`, sin excepción y sin warnings |
| CP-31 | CA-07 | unitaria | seguridad | `.env` con una clave ficticia junto a un TXT válido | Cargar la carpeta | Solo el TXT; la clave no aparece en documentos ni en logs |
| CP-32 | CA-07 | unitaria | borde | Carpeta que solo contiene subcarpetas vacías | Cargar la carpeta | `[]` sin excepción |
| CP-33 | CA-08 | unitaria | feliz | Ruta inexistente, pasada como `Path` y como `str` | Cargar la ruta | `[]` con un warning, sin excepción; la carpeta no se crea |
| CP-34 | CA-11 | unitaria | borde | La ruta indicada es un archivo, no una carpeta | Cargar la ruta | `[]` con un warning, sin excepción (CA-11) |
| CP-35 | CA-09 | integración | feliz | Clon limpio en Windows (con y sin `core.autocrlf`), venv nuevo e instalación desde `requirements.txt` | Llamar a `load_documents()` sin argumentos | Documentos de los cuatro formatos con su texto esperado, sin warnings ni avisos de lector faltante |
| CP-36 | CA-09 | unitaria | borde | Directorio actual cambiado a `tmp_path` (`monkeypatch.chdir`) | Llamar a `load_documents()` sin argumentos | Carga el `data/` de la raíz del proyecto, igual que desde la raíz |
| CP-37 | CA-09 | unitaria | seguridad | Archivos versionados en `data/` | Revisar su contenido y metadatos (autor del PDF y DOCX) y su tamaño | Contenido inventado, sin datos personales ni confidenciales; archivos pequeños; exactamente un ejemplo por formato |
| CP-38 | CA-10 | unitaria | feliz | CSV con encabezado `producto,precio` y dos filas | Cargar la carpeta | El texto contiene `producto`, `precio` y los valores de ambas filas |

No se incluyen casos de concurrencia (la función solo lee y no guarda estado) ni de volumen (la especificación no pide rendimiento).

## Riesgos detectados

- **CP-05:** si falta `llama-index-readers-file` completo, `SimpleDirectoryReader` puede leer PDF y DOCX como texto plano sin lanzar `ImportError`. Dejar pasar `ImportError`, como propone la arquitectura, no bastaría para cumplir la sección 9 de la spec. No verificado con la versión instalada (no hay entorno).
- **CP-13:** si el filtro de ocultos mira la ruta absoluta, en un worktree bajo `.claude/` se omitiría todo.
- **CP-23 y CP-25:** `encoding` y `errors` de `SimpleDirectoryReader` pueden no aplicarse a los lectores de CSV y PDF; confirmarlo al implementar.

## Preguntas abiertas

Ninguna. Resueltas en la especificación: un CSV incluye sus nombres de columna (solo encabezado se carga, solo comas se omite); una ruta que es un archivo devuelve `[]` con warning; el orden por ruta distingue mayúsculas; los enlaces simbólicos no tienen tratamiento especial.
