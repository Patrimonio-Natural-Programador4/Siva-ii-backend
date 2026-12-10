#Aspectos a tener en cuenta para trabajar con este repositorio

1. Tener instalado python se recomienda version ( 11 o 12)
2. Ejecutar los siguientes comandos:

   ```
   a. Crear entorno virtual ->  python -m venv venv
   b. Inicializar entorno virtual -> venv\Scripts\activate
   c. Instalación de dependencias:
        - pip install fastapi uvicorn
        - pip install sqlalchemy psycopg2-binary python-dotenv
        - pip install fastapi-microsoft-identity
        - pip install pyjwt
        - pip install msal

   ```

3. Comando para subir API:

   ```
   uvicorn main:app --reload --host 0.0.0.0 --port 8111

   ```

4. Para que la visualización pdf funione se deben seguir los siguientes pasos

   ```
      1. Instalar Gtk3-runtime.  https://github.com/tschoonj/  GTK-for-Windows-Runtime-Environment-Installer/releases
      2.Configurar variable de entorno:
             - nombre variable : WEASYPRINT_DLL_DIRECTORIES
             - Ubicacion ejemplo: C:\Program Files\GTK3-Runtime Win64\bin
      3. Reiniciar la consola y probar con lo siguiente :
          - echo %WEASYPRINT_DLL_DIRECTORIES%

      4. Subir back y probar en el sistema

   ```

## Archivos de evaluacion de capacidades

Los documentos asociados permiten `.pdf`, `.xlsx`, `.jpg`, `.png` y `.bmp`,
con un maximo de 2 GB por archivo (2 147 483 648 bytes). Se validan extension,
tamano y firma del contenido; XLSX debe contener la estructura de un libro Excel.
La regla aplica tanto a crear como a reemplazar documentos.

El frontend envia `multipart/form-data` a
`POST /evaluaciones-de-capacidades/{guid}/documento_asociado/archivo` y
`PUT /evaluaciones-de-capacidades/{guid}/documentos/{id_documento}/archivo`.
Los campos son `archivo`, `documents_types_agreements_id` y `observations`.
En PUT, omitir `archivo` conserva el documento existente. Las rutas JSON/Base64
anteriores se mantienen compatibles, pero no se recomiendan para archivos grandes.

FastAPI recibe el archivo en almacenamiento temporal y el servicio lo copia en
bloques de 1 MB, sin cargarlo completo en memoria. Debe haber espacio suficiente
en el directorio temporal del sistema y en `soportes` (hasta 4 GB libres para
un archivo de 2 GB entre la copia temporal y la definitiva).

El Nginx del frontend permite solicitudes de hasta `2050m`, dejando margen
para los campos multipart. Si hay otro proxy, ingress o gateway delante de la
API, tambien debe permitir ese tamano de solicitud y tiempos de carga adecuados
a la conexion; esta configuracion externa no esta incluida en el repositorio.
El limite del archivo sigue siendo 2 GB y se comprueba en el backend.

## Contacto e integrantes EI de estudios previos

Los formularios de estudios previos aceptan "Contacto EI" (`contact_ei`) e
"Integrantes EI" (`participants_ei`) como texto libre opcional. Se guardan en
las columnas del mismo nombre de `previous_studies` mediante POST/PUT y se
devuelven en las consultas de listado general, por ID y de detalle por GUID.
El detalle de aprobacion tambien muestra ambos campos.

Ejecutar `alembic upgrade head` antes de usar estos campos: la revision
`c8e14ab6d932` convierte las columnas existentes de entero a texto y conserva
sus valores. Omitir los campos al actualizar conserva el contenido; enviar
`null` o una cadena vacia permite limpiarlo. El downgrade a entero falla si
hay texto no numerico; no se descarta ni transforma ese contenido.

## Objetivos, actividades y productos de estudios previos

Los endpoints `POST /estudios-previos` y `PUT /estudios-previos/{guid}` aceptan
`objetivos`, una lista de objetos con `product` y `actividades`. Cada actividad
incluye `code`, `product` y `productos`. Cada producto incluye `code`, `product`,
`unit_measure`, `quantity` (no negativa, hasta dos decimales) y `observations`
(opcional).

La jerarquia se guarda en `agreements_products`: `id_agreement` identifica el
acuerdo del estudio y `id_product` identifica al padre (nulo para objetivos).
Los objetivos nuevos reciben un codigo consecutivo; los productos nuevos tienen
`state_id = 1`. El detalle `GET /estudios-previos/{guid}/detalle` devuelve
`objetivos` con los mismos niveles y los IDs persistidos.

El paso 4 permite agregar registros y editar nombres de objetivos y codigo/nombre
de actividades, y codigo, nombre, unidad, cantidad y observaciones de productos
mediante el drawer. Los cambios se guardan junto con el estudio;
los nodos editados envian `modificar: true`. Se conservan IDs, padres, hijos,
estados y campos heredados. No se eliminan registros. Al reenviar
IDs existentes se validan el acuerdo y el padre, sin sobrescribir estados ni
otros datos heredados. Omitir `objetivos` o enviar una lista vacia no borra
registros. Los cambios se guardan junto con el formulario, no al cerrar el drawer.
No se requiere la columna temporal `session` para este flujo.

## Desembolsos de estudios previos

El quinto paso permite agregar desembolsos con numero (entero positivo), fecha
programada, valor no negativo (hasta dos decimales), estado, fechas de
solicitud/validacion/aprobacion/desembolso, documento soporte, observaciones y
al menos un producto de nivel 3. Los estados se consultan mediante
`GET /estudios-previos/catalogos/estados-desembolso`.

El mismo POST/PUT del estudio acepta `desembolsos`. Cada entrada utiliza
`product_keys`: `id:123` para un producto existente o `new:referencia` para un
producto creado en el mismo formulario. En este ultimo caso, el producto del
arbol lleva `client_id: "referencia"`; es una referencia temporal de la solicitud,
no una nueva columna. El backend resuelve los IDs antes de guardar en
`disbursement` y `disbursement_products` dentro de la misma transaccion.

No se permite asociar un producto a mas de un desembolso, ni usar objetivos,
actividades o productos ajenos al acuerdo. El drawer permite editar desembolsos
nuevos y existentes; los cambios se aplican al guardar el estudio. Las entradas
con `id` y datos completos actualizan el desembolso y sus asociaciones, conservando
su identidad y fecha de creacion. Enviar solo `id` conserva el registro sin cambios.
El pie de la tabla muestra la suma de los valores y el arbol del paso 4 inicia
contraido. El detalle del estudio devuelve
`desembolsos` con las referencias persistidas. Omitir la lista no elimina datos.
