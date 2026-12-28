# Spec: HootsiTP — Sistema de inventario de mercancía y enseres
Estado: aprobado · Fecha: 2026-12-27

## 1. Contexto
HootsiTP es hoy un prototipo CRUD en Flask + SQLAlchemy + MySQL con campos rígidos pensados para equipos de red (`mac_address`, `serial_number`, `manufacturer`), sin usuarios, sin pruebas y sin separación entre tipos de inventario. La empresa necesita controlar dos realidades distintas en una misma aplicación:
- **Mercancía:** artículos con existencias dinámicas que entran y salen con frecuencia.
- **Enseres:** activos de la empresa que solo cambian de estado al comprarse, desgastarse o darse de baja.

Si no se resuelve, la empresa no conoce sus existencias reales ni el estado actual de sus enseres.
*Supuesto:* no existe hoy un proceso centralizado y auditable para consultar stock y enseres por ubicación y responsable.

Trabajo a resolver: Cuando necesito controlar la mercancía y los enseres de la empresa, quiero registrar entradas/salidas de stock, estados de enseres y definir las características que se guardan de cada artículo, para saber en todo momento qué existencias hay y en qué estado están.

## 2. Objetivos
- OBJ-1: El 100% de los movimientos de entrada/salida de mercancía actualiza el saldo exacto sin permitir stock negativo (verificable con pruebas automáticas de integración).
- OBJ-2: El 100% de los enseres registra su estado de ciclo de vida (`activo`, `desgastado`, `de_baja`), ubicación y responsable actual con historial de cambios (verificable con pruebas automáticas).
- OBJ-3: El administrador puede agregar, editar y desactivar atributos personalizados por categoría/tipo de artículo sin modificar código ni perder datos guardados (verificable con pruebas E2E).
- OBJ-4: Un operador nuevo completa el registro de una entrada de mercancía o un cambio de estado de enser en <= 60 segundos sin asistencia en una prueba guiada con 3 operadores reales (mide la facilidad de uso e intuición de forma verificable).
- OBJ-5: Soportar entre 10 y 50 usuarios concurrentes y hasta 50.000 artículos sobre PostgreSQL cumpliendo los tiempos de respuesta definidos en los requisitos no funcionales.

**No objetivos:**
- No sustituir un sistema contable, de facturación ni de nómina.
- No incluir datos personales sensibles ni procesamiento de pagos.
- No reemplazar a HootsiTP por un producto de terceros en esta etapa (se deja documentado como alternativa evaluada).

## 3. Alcance
**Incluye (MVP):**
- Autenticación y dos roles: `admin` y `operador`.
- Gestión de categorías/tipos de artículo diferenciando naturaleza (`mercancia` vs. `enser`).
- Atributos base conservados (`name`, `price`, `serial_number`, `manufacturer`, `description`) y **definición dinámica de atributos personalizados** por categoría (alta, edición, desactivación sin borrar valores históricos).
- Gestión de **ubicaciones** y **responsables** (por área o persona).
- **Mercancía:** registro de entradas y salidas con historial de movimientos, cálculo de stock actual y bloqueo de salidas mayores al disponible.
- **Enseres:** registro de compra/alta, cambio de estado (`activo`, `desgastado`, `de_baja`), reasignación de ubicación/responsable e historial de cambios.
- Baja lógica (inactivación) de artículos, categorías y campos; sin borrado físico que destruya historial.
- Interfaz web (HTML) + **API REST** para todas las operaciones del MVP.
- Migración de la capa de datos de MySQL a **PostgreSQL**.

**Fuera de alcance (MVP):**
- Códigos QR / códigos de barras y escaneo móvil, porque requieren hardware/flujos adicionales no críticos para validar el control base.
- Alertas automáticas de stock mínimo (email/notificaciones), porque dependen de servicios externos de mensajería.
- Depreciación contable y reportes financieros avanzados, porque corresponden a un módulo contable posterior.
- App móvil nativa y soporte offline.

**Más adelante (visión fase 2):**
- Alertas de stock mínimo y reposición.
- Generación/escaneo de etiquetas QR y códigos de barras.
- Importación/exportación masiva CSV/Excel y reportes descargables.
- Depreciación y vida útil estimada de enseres.
- Permisos granulares por ubicación o área.

## 4. Interfaces y API
La aplicación expone **interfaz web (HTML)** para usuarios humanos y **API REST (JSON)** con las mismas reglas de negocio y permisos.

### Pantallas web (HTML)
- `/login`, `/logout`: inicio y cierre de sesión.
- `/`: resumen de inventario con filtros por tipo (`mercancia`/`enser`), categoría, ubicación, estado y búsqueda por texto (`name`, `serial_number`, `manufacturer`).
- `/items`, `/items/new`, `/items/{id}`: listado, alta y detalle de artículo (renderiza los atributos dinámicos activos de su categoría y muestra historial).
- `/items/{id}/movements`: registro de entrada/salida (mercancía) o cambio de estado/ubicación/responsable (enser).
- `/admin/categories`: gestión de categorías y sus atributos personalizados (solo `admin`).
- `/admin/locations`: gestión de ubicaciones y responsables (solo `admin`).
- `/admin/users`: gestión de usuarios y roles (solo `admin`).

### API REST (`/api/v1`)
| Método y ruta | Entrada | Salida | Errores | Permiso |
|---|---|---|---|---|
| `POST /api/v1/auth/login` | `email`, `password` | `200` sesión/token + rol | `400`, `401` | público |
| `POST /api/v1/auth/logout` | - | `200` confirmación | `401` | autenticado |
| `GET /api/v1/categories` | filtros opcionales (`kind`, `active`) | `200` lista de categorías y campos | `401` | `admin`, `operador` |
| `POST /api/v1/categories` | `name`, `kind` (`mercancia`/`enser`) | `201` categoría creada | `400`, `401`, `403`, `409` | `admin` |
| `PATCH /api/v1/categories/{id}` | `name`, `active` | `200` categoría actualizada | `400`, `401`, `403`, `404` | `admin` |
| `POST /api/v1/categories/{id}/fields` | `key`, `label`, `type` (`text`/`number`/`date`/`boolean`/`select`), `required`, `options` | `201` campo creado | `400`, `401`, `403`, `404`, `409` | `admin` |
| `PATCH /api/v1/categories/{id}/fields/{field_id}` | `label`, `required`, `options`, `active` | `200` campo actualizado | `400`, `401`, `403`, `404` | `admin` |
| `GET /api/v1/locations` | `active` | `200` lista de ubicaciones | `401` | `admin`, `operador` |
| `POST /api/v1/locations` | `name`, `area`, `description` | `201` ubicación creada | `400`, `401`, `403`, `409` | `admin` |
| `GET /api/v1/items` | `kind`, `category_id`, `location_id`, `status`, `q`, `active`, `page`, `page_size` | `200` `{items, total, page, page_size}` | `400`, `401` | `admin`, `operador` |
| `POST /api/v1/items` | campos base + `category_id`, `location_id`, `responsible_id`, `attributes` (dict) | `201` artículo creado | `400`, `401`, `404` | `admin`, `operador` |
| `GET /api/v1/items/{id}` | - | `200` artículo + atributos + stock/estado actual | `401`, `404` | `admin`, `operador` |
| `PATCH /api/v1/items/{id}` | campos base editables, `attributes`, `active` | `200` artículo actualizado | `400`, `401`, `404` | `admin`, `operador` |
| `GET /api/v1/items/{id}/movements` | `page`, `page_size` | `200` historial cronológico | `401`, `404` | `admin`, `operador` |
| `POST /api/v1/items/{id}/movements` | `mercancia`: `{type: "in"|"out", quantity, reason, location_id}`; `enser`: `{event: "estado"|"reasignacion"|"baja", status, location_id, responsible_id, reason}` | `201` movimiento + estado/stock resultante | `400`, `401`, `404`, `409` (stock insuficiente) | `admin`, `operador` |
| `GET /api/v1/users` | - | `200` lista de usuarios (sin hashes) | `401`, `403` | `admin` |
| `POST /api/v1/users` | `name`, `email`, `password`, `role` (`admin`/`operador`) | `201` usuario creado | `400`, `401`, `403`, `409` | `admin` |
| `PATCH /api/v1/users/{id}` | `name`, `role`, `active` | `200` usuario actualizado | `400`, `401`, `403`, `404` | `admin` |

## 5. Requisitos
### Funcionales
| ID | Requisito | Prioridad | Objetivo |
|---|---|---|---|
| RF-001 | El sistema debe autenticar usuarios con correo y contraseña y restringir toda operación web/API (salvo login) a sesiones válidas | Must | OBJ-1, OBJ-2 |
| RF-002 | El sistema debe distinguir los roles `admin` y `operador`, permitiendo solo a `admin` gestionar categorías, campos dinámicos, ubicaciones y usuarios | Must | OBJ-3 |
| RF-003 | El sistema debe permitir crear y editar categorías marcadas como `mercancia` o `enser`, conservando en todos los artículos los campos base (`name`, `price`, `serial_number`, `manufacturer`, `description`) | Must | OBJ-1, OBJ-2 |
| RF-004 | El sistema debe permitir al `admin` agregar, editar y desactivar atributos personalizados por categoría con tipo validado (`text`, `number`, `date`, `boolean`, `select`) | Must | OBJ-3 |
| RF-005 | Al desactivar un atributo personalizado, el sistema debe ocultarlo en formularios nuevos y conservar íntegros los valores ya guardados en artículos existentes | Must | OBJ-3 |
| RF-006 | El sistema debe registrar entradas (`in`) y salidas (`out`) de mercancía con cantidad entera > 0, motivo, fecha, usuario y ubicación, recalculando el stock disponible | Must | OBJ-1 |
| RF-007 | El sistema debe rechazar con `409` (y mensaje visible en web) cualquier salida de mercancía cuya cantidad supere el stock disponible, sin alterar el saldo | Must | OBJ-1 |
| RF-008 | El sistema debe registrar para enseres el estado de ciclo de vida (`activo`, `desgastado`, `de_baja`), ubicación y responsable actual, guardando cada cambio en el historial con usuario, fecha y motivo | Must | OBJ-2 |
| RF-009 | El sistema debe aplicar baja lógica (`active=false`) para artículos, categorías y ubicaciones, sin borrado físico que elimine su historial de movimientos | Must | OBJ-1, OBJ-2 |
| RF-010 | El sistema debe exponer búsqueda y filtros paginados por `kind`, `category_id`, `location_id`, `status` y texto (`name`, `serial_number`, `manufacturer`) tanto en web como en API | Should | OBJ-4, OBJ-5 |
| RF-011 | El sistema debe exponer un resumen/dashboard con totales de existencias por categoría y conteo de enseres por estado y ubicación | Should | OBJ-4 |
| RF-012 | El sistema debe mantener las operaciones CRUD consistentes mediante `POST`/`PATCH` (eliminando borrados por `GET` como el actual `/delete/<id>`) | Must | OBJ-1, OBJ-2 |
| RF-013 | El sistema debe usar PostgreSQL como base de datos única (sustituyendo MySQL) y almacenar credenciales solo por variables de entorno | Must | OBJ-5 |
| RF-014 | El sistema debe ofrecer generación de etiquetas QR y exportación CSV | Won't | - |

### No funcionales
| ID | Requisito (con número o condición comprobable) | Prioridad |
|---|---|---|
| RNF-001 | Los endpoints `GET /api/v1/items` (página de 25 registros) responden en < 500 ms (p95) con 50.000 artículos en PostgreSQL y 50 usuarios concurrentes | Should |
| RNF-002 | Las operaciones de escritura de movimientos (`POST /api/v1/items/<id>/movements`) se ejecutan dentro de una transacción atómica con bloqueo de fila para evitar condiciones de carrera en stock | Must |
| RNF-003 | Las contraseñas se almacenan únicamente como hash (bcrypt o Argon2, factor de costo configurable) y nunca se devuelven en respuestas API ni logs | Must |
| RNF-004 | En ejecución en contenedor/producción la app corre sin `debug=True`, expuesta en `0.0.0.0` y con configuración de BD leída desde variables de entorno (`.env` fuera de git) | Must |
| RNF-005 | Todas las respuestas de error de la API siguen formato JSON uniforme `{"error": {"code", "message", "details"}}` | Should |
| RNF-006 | La interfaz web funciona en navegadores modernos de escritorio (ancho >= 1280px) y móvil (ancho >= 360px) sin desbordamiento horizontal en los flujos de alta y movimiento | Should |
| RNF-007 | La solución se levanta de forma reproducible con un único comando (`docker compose up`) usando PostgreSQL y persistencia en volumen | Must |

## 6. Escenarios

### ESC-001: autenticación obligatoria (RF-001)
- Dado un cliente sin sesión iniciada
- Cuando solicita `GET /api/v1/items` o `GET /items`
- Entonces la API devuelve `401` y la web redirige a `/login`

### ESC-002: restricción por rol en configuración (RF-002)
- Dado un usuario con rol `operador`
- Cuando envía `POST /api/v1/categories` o `POST /api/v1/users`
- Entonces recibe `403` y no se crea ningún registro

### ESC-003: crear categoría y atributos dinámicos (RF-003, RF-004)
- Dado un `admin` autenticado
- Cuando crea la categoría `Laptops` (`kind: "enser"`) y le agrega el campo `ram_gb` (`type: "number"`, `required: true`)
- Entonces el formulario web y `POST /api/v1/items` exigen `ram_gb` numérico para artículos de esa categoría y rechazan con `400` valores no numéricos o faltantes

### ESC-004: desactivar atributo sin perder datos (RF-005)
- Dado un artículo existente con `ram_gb: 16` guardado
- Cuando el `admin` marca el campo `ram_gb` como `active: false`
- Entonces el campo ya no aparece en el formulario de alta de nuevos artículos, pero `GET /api/v1/items/<id>` y la vista de detalle del artículo existente siguen mostrando `ram_gb: 16`

### ESC-005: entrada y salida válida de mercancía (RF-006)
- Dado un artículo de tipo `mercancia` con stock inicial `0`
- Cuando el `operador` registra una entrada (`in`, `quantity: 10`) y luego una salida (`out`, `quantity: 4`)
- Entonces el stock resultante es `6` y `GET /api/v1/items/<id>/movements` devuelve los 2 movimientos con usuario, fecha, ubicación y motivo

### ESC-006: salida mayor al stock disponible (RF-007)
- Dado un artículo de tipo `mercancia` con stock actual `6`
- Cuando el `operador` intenta registrar una salida (`out`, `quantity: 10`)
- Entonces recibe `409` (y mensaje de error en web), no se guarda el movimiento y el stock permanece en `6`

### ESC-007: ciclo de vida y reasignación de enser (RF-008)
- Dado un enser en estado `activo` asignado a la ubicación `Bodega Central`
- Cuando el `operador` registra un evento de cambio a estado `desgastado` y reasigna la ubicación a `Taller` con motivo `Falla de bisagra`
- Entonces el estado actual es `desgastado`, la ubicación es `Taller` y el evento queda registrado en el historial

### ESC-008: baja lógica sin pérdida de historial (RF-009)
- Dado un artículo con movimientos registrados
- Cuando un usuario lo marca como inactivo (`active: false`)
- Entonces deja de aparecer en el listado activo por defecto, pero sigue accesible por `GET /api/v1/items/<id>` y su historial de movimientos permanece intacto

### ESC-009: salidas concurrentes de mercancía (RNF-002)
- Dado un artículo de mercancía con stock `5`
- Cuando dos peticiones concurrentes intentan sacar `4` unidades al mismo tiempo
- Entonces exactamente una responde `201` (dejando stock `1`) y la otra responde `409` (stock insuficiente)

### ESC-010: sin borrado ni mutación por GET (RF-012)
- Dado un usuario autenticado con un artículo existente
- Cuando envía `GET /delete/1` o `GET /api/v1/items/1/delete`
- Entonces el servidor responde `404` o `405` y el artículo no se modifica ni elimina

### ESC-011: arranque sobre PostgreSQL sin credenciales en código (RF-013)
- Dado un entorno con variables `DATABASE_URL` (o `POSTGRES_*`) configuradas en `.env`
- Cuando se ejecuta `docker compose up`
- Entonces la aplicación se conecta a PostgreSQL, crea/migra el esquema sin errores y no utiliza MySQL ni credenciales hardcodeadas

## 7. Verificación
| Requisito | Método | Criterio de aceptación |
|---|---|---|
| RF-001 | prueba automática | ESC-001 pasa en API y web |
| RF-002 | prueba automática | ESC-002 pasa con `operador` y permite `201` con `admin` |
| RF-003 | prueba automática | ESC-003 crea categorías `mercancia` y `enser` conservando los 5 campos base |
| RF-004 | prueba automática | ESC-003 pasa para los 5 tipos de campo (`text`, `number`, `date`, `boolean`, `select`) |
| RF-005 | prueba automática | ESC-004 pasa y los valores previos no cambian |
| RF-006 | prueba automática | ESC-005 pasa y suma/resta coincide en todos los casos |
| RF-007 | prueba automática | ESC-006 pasa y devuelve `409` sin crear fila en movimientos |
| RF-008 | prueba automática | ESC-007 pasa y conserva historial completo |
| RF-009 | prueba automática | ESC-008 pasa; no existen rutas de borrado físico para artículos con historial |
| RF-010 | prueba automática | Filtros (`kind`, `category_id`, `location_id`, `status`, `q`) y paginación devuelven conteo exacto |
| RF-011 | prueba automática | El resumen devuelve totales por categoría, estado y ubicación coincidentes con la BD |
| RF-012 | prueba automática + revisión | ESC-010 pasa; operaciones mutables usan `POST`/`PATCH` |
| RF-013 | prueba de arranque | ESC-011 pasa usando PostgreSQL y variables de entorno |
| RF-014 | no aplica | Fuera del alcance del MVP (`Won't`) |
| RNF-001 | medición de carga | p95 < 500 ms con 50.000 filas y 50 usuarios concurrentes |
| RNF-002 | prueba de concurrencia | ESC-009 pasa en PostgreSQL sin dejar stock negativo |
| RNF-003 | revisión automática/manual | Ninguna respuesta ni log incluye hash de contraseña |
| RNF-004 | revisión de configuración | La app en contenedor corre sin `debug=True`, en `0.0.0.0` y sin `.env` en git |
| RNF-005 | prueba automática | Errores `400/401/403/404/409` cumplen el esquema JSON uniforme |
| RNF-006 | prueba manual | Flujos principales sin scroll horizontal en 360px y 1280px |
| RNF-007 | prueba de arranque | `docker compose up` levanta app + PostgreSQL y los datos persisten tras reiniciar el contenedor |
| OBJ-4 | prueba manual guiada | 3 operadores completan un registro en <= 60 segundos sin asistencia |

## 8. Decisiones y alternativas descartadas
| Alternativa | Por qué sí o no |
|---|---|
| Híbrido escalonado (1 → 2) | Sí: elegida por el usuario para validar el MVP real sin retrasar la entrega con QR, alertas o depreciación |
| Solo versión ambiciosa (2) desde el día 1 | No: alto riesgo de sobrecoste y abandono antes de validar uso diario |
| Esquema ultraminimalista sin atributos editables (4) | No: el usuario requiere editar qué características se guardan por artículo/categoría |
| Solo modelo de eventos sin ficha de estado/stock (3) | Parcial: se adopta el historial obligatorio de movimientos, pero manteniendo consulta directa de stock/estado actual |
| Adoptar Snipe-IT o InvenTree sin desarrollar (5) | No por ahora: se prefiere continuar con control propio sobre HootsiTP; queda como referencia comparativa |
| Mantener MySQL | No: el usuario decidió migrar a PostgreSQL (adecuado además para atributos dinámicos y transacciones concurrentes) |
| Solo interfaz HTML sin API REST | No: el usuario decidió incluir API REST desde el MVP |

## 9. Supuestos y riesgos
| Supuesto o riesgo | Impacto si falla | Cómo comprobarlo |
|---|---|---|
| Los operadores adoptan el registro diario de entradas/salidas en la app | Alto: si no registran, el stock vuelve a quedar desactualizado | Piloto de 1–2 semanas con 10 artículos de mercancía y 10 enseres reales (OBJ-4) |
| Incluir API REST + PostgreSQL + roles + ubicaciones + atributos dinámicos desde el MVP aumenta el esfuerzo inicial | Alto: retraso en la primera versión utilizable | Dividir la implementación en hitos verticales (auth/BD → mercancía → enseres → atributos dinámicos → API completa) |
| Posible secreto histórico (`.env` en commits `64444bb`/`53cb778` reportado por `docs/diagnostico-scout.md`) | Alto: riesgo de seguridad si el valor era real | Revisar en fase de seguridad, rotar si aplica y limpiar historial git antes de publicar |
| El diseño de atributos dinámicos puede degradar búsquedas con 50.000 artículos | Medio: incumplimiento de RNF-001 | Medir consultas con índices apropiados en PostgreSQL antes de cerrar la fase de tests |

## 10. Preguntas abiertas
- ¿Cuál es el método exacto de autenticación preferido para la API REST (cookie de sesión compartida con la web vs. JWT/token)? *(la responde el responsable técnico/usuario; bloquea el diseño detallado de RF-001 en documentación/desarrollo)*.
- ¿El campo `price` debe manejar una única moneda o múltiples monedas? *(la responde el usuario; afecta validaciones y reportes futuros)*.
- ¿Qué estrategia de respaldo (backup) y retención de datos en PostgreSQL requiere la empresa? *(la responde el usuario/operaciones; bloquea el diseño de despliegue)*.
- ¿El `SECRET_KEY` del `.env` histórico señalado en `docs/diagnostico-scout.md` correspondía a un entorno real? *(la responde el usuario; bloquea el cierre de seguridad)*.
