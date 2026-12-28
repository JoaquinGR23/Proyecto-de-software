# Sistema para la gestión del servicio de alimentación (Grupo 16)

> Aplicación web que digitaliza el circuito completo de **solicitud, autorización y entrega de comidas** del Servicio de Alimentación y Dietética del Hospital Interzonal de Agudos Especializado en Pediatría **"Sor María Ludovica"**: reemplaza las planillas en papel por un sistema con pedidos nominados, autorización por persona y comida, kiosco de entrega por DNI y reportes consolidados con exportación a CSV.

El proyecto se divide en dos aplicaciones que trabajan sobre la misma base de datos y la misma API:

- **`admin/`** — *Etapa 1*: aplicación privada de administración en **Python/Flask + Jinja** (panel del rol Administrador, modelos, seeds) y la **API REST** (`/api/v1`) que consume el portal.
- **`portal/`** — *Etapa 2*: aplicación web en **Vue 3 + TypeScript + Pinia** para los tres roles operativos: **Jefe de Servicio**, **Servicio de Alimentación** y **Sector Comedor**.

## Deploy

| Aplicación | URL |
|---|---|
| **Portal** (Vue 3 — Jefe de Servicio, Servicio de Alimentación y Sector Comedor) | [grupo16.proyecto2026.linti.unlp.edu.ar](https://grupo16.proyecto2026.linti.unlp.edu.ar/login?redirect=/) |
| **Panel de administración** (Flask — rol Administrador) | [admin-grupo16.proyecto2026.linti.unlp.edu.ar](https://admin-grupo16.proyecto2026.linti.unlp.edu.ar/auth/) |
| **Swagger de la API** | [admin-grupo16.proyecto2026.linti.unlp.edu.ar/docs/](https://admin-grupo16.proyecto2026.linti.unlp.edu.ar/docs/) |

## Links a documentaciones claves

- **Estructura detallada del proyecto**: [sección de este README](#estructura-del-proyecto).
- **Swagger de la API**: [admin-grupo16.proyecto2026.linti.unlp.edu.ar/docs/](https://admin-grupo16.proyecto2026.linti.unlp.edu.ar/docs/).
- **Seguridad del token de sesión**: [Almacenamiento del token de sesión (sessionStorage)](#almacenamiento-del-token-de-sesion).

## Cómo lo desarrollamos

El desarrollo siguió las dos etapas definidas por la cátedra:

- **Etapa 1** — Aplicación privada y API: layout con Jinja, módulo de usuarios, roles y permisos (`modulo_accion`), login y sesiones con Flask-Session, gestión de sectores, personal, tipos de personal y tipos de menú, cupos, ajustes del sistema y la API REST con autenticación por JWT (local y Google).
- **Etapa 2** — Portal operativo en Vue 3: módulos de pedidos (con calendario, cupos y condición Regular/Excepción), autorización de pedidos (individual y masiva), kiosco de entrega con teclado numérico, reportes con gráficos y exportación CSV, y generación de almuerzos de residentes.

| Integrante | Módulos principales | Otras tareas |
|---|---|---|
| Joaquin Alejo Gimenez Ruiz | Etapa 1: gestión de sectores; API de sectores, datos generales y resúmenes. Etapa 2: reportes y estadísticas (filtros, agrupamientos, indicadores, 4 gráficos, tablas de detalle y CSV); resúmenes por condición Regular/Excepción; exportaciones CSV en el backend; almuerzos de residentes. | Sector "Residentes" en seeds, 409/500 en `POST /resident-lunches`, corrección del conteo de autorizadas, casos de prueba y revisión final de la Etapa 2. |
| Luciano Varalli | Base del portal: login (email y Google), sesión, guards y rutas por rol, cliente HTTP único (`apiFetch`) | Manejo uniforme de errores de la API, endpoint `/configuration` público y modo mantenimiento (503), ajustes de paginación en los servicios del portal. |
| Dafne Lucía Farfán | Autorización (vistas diaria y semanal, calendario, filtros, autorización individual y masiva, rechazo con motivo, corrección). | Exportación a CSV de personas autorizadas y de totales, documentación Swagger de `authorization-dates` y de cupos. |
| Romina Alberdi | Carga de pedidos del Jefe de Servicio (periodicidad, cupos y totales en vivo, horario de corte, consulta y detalle de pedidos). Gestión de personal y búsqueda de residentes. | Paginación de listados, validación de residentes entre sectores, criterio de excepciones y revisión general con la rúbrica. |
| Nicole Chavez | Entrega en modo kiosco (búsqueda por DNI, nombre y sector, teclado numérico propio, retiro con responsable, comidas en curso). | Estados con color, ícono y texto, vuelta automática a la búsqueda por inactividad, aviso de pérdida de conexión, entregas del turno y totales del día. |

<a id="tabla-de-contenido"></a>

## Tabla de contenido

- [Descripción general del sistema](#descripcion)
- [Roles de usuario](#roles-de-usuario)
- [Tecnologías](#tecnologias)
- [Requisitos previos](#requisitos-previos)
- [Herramientas de desarrollo](#herramientas-de-desarrollo)
- [Instalación de dependencias](#instalacion-de-dependencias)
- [Ejecución del proyecto](#ejecucion-del-proyecto)
- [Ciclo de vida de un pedido de comida](#ciclo-de-vida-de-un-pedido)
- [Seeds](#seeds)
- [Testing](#testing)
- [Estructura del Proyecto detallada](#estructura-del-proyecto)
- [Almacenamiento del token de sesión (sessionStorage)](#almacenamiento-del-token-de-sesion)
- [Autores](#autores)
- [Licencia](#licencia)

<a id="descripcion"></a>

## Descripción general del sistema · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

El Servicio de Alimentación y Dietética del hospital gestiona las comidas del personal autorizado de los distintos sectores/servicios. El circuito tiene tres instancias coordinadas:

1. Los **Jefes de Servicio** declaran las viandas requeridas por su sector (personal nominado, por nombre y DNI).
2. El **Servicio de Alimentación** revisa, ajusta y autoriza o rechaza esos pedidos.
3. El **Sector Comedor** verifica las autorizaciones vigentes y registra la entrega física de las comidas.

El sistema mantiene siempre diferenciadas las cantidades **pedidas**, **autorizadas** y **entregadas**, registra fecha/hora y responsable de cada operación, y conserva el historial para garantizar la trazabilidad del circuito. Las comidas se gestionan de manera independiente (**desayuno**, **almuerzo**, **merienda**, **cena**) y se distinguen los tipos de menú (**General**, **Vegetariano**, **Celíaco**) y la condición **Regular** o **Excepción** de cada solicitud según el cupo del sector.


<a id="roles-de-usuario"></a>

## Roles de usuario · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

| Rol | Alcance principal |
|---|---|
| **Administrador** | Panel privado (`admin/`): usuarios y roles, bloqueo de cuentas, sectores y sus jefes, personal, tipos de personal y de menú, ajustes del sistema (paginado, mantenimiento). |
| **Jefe de Servicio** | Portal: gestión del personal de su sector, armado de pedidos nominados (diario/semanal/mensual, con días excluidos), consulta de cupos de su sector y estado de sus pedidos. |
| **Servicio de Alimentación** | Portal: autorización/rechazo de pedidos por persona y comida (individual o masiva), administración de cupos, reportes y estadísticas, almuerzos de residentes y exportaciones CSV. |
| **Sector Comedor** | Portal: kiosco de entrega optimizado para tablet — búsqueda por DNI con teclado numérico, consulta de comidas autorizadas del día y registro de entregas (simples o múltiples, con retiro por terceros). |

<a id="tecnologias"></a>

## Tecnologías · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

### Backend (`admin/`)

| Tecnología | Versión / uso |
|---|---|
| **Python** | `>=3.12,<4.0` (definido en `pyproject.toml`). |
| **Flask** | `>=3.1.3,<4.0.0` — panel de administración con Jinja, blueprints y middleware de mantenimiento. |
| **SQLAlchemy** (`flask-sqlalchemy-lite`) | `>=0.2.1,<0.3.0` — ORM y modelo de datos (pedidos, detalles, autorizaciones, entregas, cupos, personal, usuarios, permisos). |
| **PostgreSQL** (`psycopg2-binary` / `psycopg[binary]`) | Base de datos principal (`postgresql+psycopg`). |
| **Flask-Session** | `>=0.8.0,<0.9.0` — sesiones del lado del servidor para el panel de administración. |
| **Flask-Bcrypt** | `>=1.0.1,<2.0.0` — hash seguro de contraseñas. |
| **PyJWT** | `>=2.15.1,<3.0.0` — tokens de la API (expiración diferenciada por rol; 10 h para el kiosco del Comedor). |
| **flask-cors** | `>=6.0.5,<7.0.0` — CORS para el portal. |
| **google-auth** | `>=2.0.0,<3.0.0` — verificación del `id_token` de Google (login con Google). |
| **flask-swagger-ui** | `>=5.33.0,<6.0.0` — documentación OpenAPI (`/api/v1/swagger.json`). |
| **python-dotenv** | `>=1.2.4,<2.0.0` — carga de `.env`. |
| **Poetry** | Gestor de dependencias y entorno virtual (`.venv` dentro del proyecto). |
| **pytest** | `>=9.1.1,<10.0.0` — pruebas automatizadas (grupo `test`). |

### Frontend (`portal/`)

| Tecnología | Versión / uso |
|---|---|
| **Vue** | `3.5` (Composition API, `<script setup>`). |
| **Vite** | `8.2` con `@vitejs/plugin-vue` y devtools. |
| **TypeScript** | `6.0` (`vue-tsc` para chequeo de tipos). |
| **Pinia** | `4.0` — estado global (auth, avisos, configuración) y por módulo (autorización, pedidos). |
| **Vue Router** | `5.3` — rutas por módulo con guardas de sesión y rol. |
| **Chart.js + vue-chartjs** | `4.6` / `5.3` — gráficos de reportes (barras, dona, línea). |
| **vue-sonner** | `2.0` — notificaciones toast. |
| **vue3-google-login** | `2.1` — login con Google. |
| **ESLint 10 + oxlint + Prettier** | Linting y formato (`npm run lint`, `npm run format`). |
| **Node.js** | `^22.18.0 || >=24.12.0` (requisito de engines). |

<a id="requisitos-previos"></a>

## Requisitos previos · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

- **Python 3.12 o superior** y **Poetry 2.x**.
- **PostgreSQL** corriendo localmente (o una `DATABASE_URL` accesible).
- **Node.js `^22.18.0` o `>=24.12.0`** y **npm**.
- **Git**.
- Para el login con Google: un **Client ID de OAuth** configurado en el backend (`GOOGLE_CLIENT_ID`) y en el portal (`VITE_GOOGLE_CLIENT_ID`). Sin él, funciona el login con email y contraseña.

<a id="herramientas-de-desarrollo"></a>

## Herramientas de desarrollo · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

| Herramienta | Para qué se usa | Comando / archivo |
|---|---|---|
| **Poetry** | Entorno virtual y dependencias del backend. | `poetry install`, `poetry run ...` (`pyproject.toml`, `poetry.lock`) |
| **Flask CLI** | Comandos de base de datos: recrear tablas y cargar seeds. | `flask --app main reset-db`, `flask --app main seed-db` |
| **pytest** | Pruebas del backend (100 tests). | `poetry run pytest tests -q` |
| **npm** | Dependencias y scripts del portal. | `npm install`, `npm run ...` (`package.json`) |
| **Vite** | Servidor de desarrollo y build de producción. | `npm run dev`, `npm run build` (`vite.config.ts`) |
| **vue-tsc** | Chequeo estático de tipos del portal. | `npm run type-check` (`tsconfig*.json`) |
| **ESLint + oxlint** | Linting del portal. | `npm run lint` (`eslint.config.ts`, `.oxlintrc.json`) |
| **Prettier** | Formato consistente del portal. | `npm run format` (`.prettierrc.json`) |
| **Git** | Control de versiones. | `git status`, `git diff`, etc. |

<a id="instalacion-de-dependencias"></a>

## Instalación de dependencias · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

La instalación se hace por separado para el backend y el frontend. Todos los comandos se ejecutan desde la raíz del repositorio.

### Backend (Flask + SQLAlchemy)

```bash
cd admin

# 1. Instalar dependencias y crear el entorno virtual administrado por Poetry
poetry install

# 2. Copiar la plantilla de variables de entorno (no contiene secretos)
cp .env.example .env

# 3. Crear las tablas en la base de datos PostgreSQL
poetry run flask --app main reset-db

# 4. Cargar los datos iniciales (roles, sectores, personal, pedidos de ejemplo, etc.)
poetry run flask --app main seed-db
```

> En Windows/PowerShell, `cp` equivale a `Copy-Item .env.example .env`.

### Frontend (Vue 3 + Vite + TypeScript)

```bash
cd portal

# 1. Instalar dependencias
npm install

# 2. Copiar la configuración del frontend
cp .env.example .env
```

> El `.env.example` trae `VITE_API_URL=/api/v1`. Como Vite **no tiene proxy** configurado, en desarrollo local conviene apuntarlo al backend completo: `VITE_API_URL=http://localhost:5000/api/v1`.

### Configuración

#### Backend: variables de entorno (`admin/.env.example`)

| Grupo | Variables | Para qué sirven |
|---|---|---|
| **Aplicación** | `SECRET_KEY`, `LOG_LEVEL`, `LOG_FILE` | Clave secreta para JWT y sesiones (obligatoria en producción: `python -c "import secrets; print(secrets.token_hex(32))"`), nivel y archivo de log. |
| **Base de datos** | `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_SCHEME` | Conexión PostgreSQL (por defecto `localhost:5432`, base `grupo16`, dialecto `postgresql+psycopg`). |
| **Base de datos (opcional)** | `DATABASE_URL` | URL completa de conexión para producción; tiene prioridad sobre las variables sueltas. |
| **JWT** | `JWT_EXP_HOURS` (2), `JWT_EXP_HOURS_COMEDOR` (10) | Expiración del token para Jefe de Servicio y Servicio de Alimentación, y para el kiosco del Sector Comedor (turno largo). |
| **Google OAuth** | `GOOGLE_CLIENT_ID` | Verificación del `id_token` en el login con Google. |

#### Frontend: variables de entorno (`portal/.env.example`)

| Variable | Valor por defecto | Uso |
|---|---|---|
| `VITE_API_URL` | `/api/v1` | URL base de la API. En desarrollo local sin proxy: `http://localhost:5000/api/v1`. |
| `VITE_GOOGLE_CLIENT_ID` | — | Client ID de Google para el login con Google. |

<a id="ejecucion-del-proyecto"></a>

## Ejecución del proyecto · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

Se necesitan dos terminales: una para el backend y otra para el frontend.

### 1. Backend (panel de administración + API)

```bash
cd admin
poetry run python main.py
```

- Panel de administración (Flask + Jinja): `http://127.0.0.1:5000/`
- API REST: `http://127.0.0.1:5000/api/v1/`
- Documentación Swagger: `http://127.0.0.1:5000/api/v1/swagger.json`

La API usa **JWT Bearer**: el portal obtiene el token en `POST /api/v1/auth/login` (o `/auth/google`) y lo envía en el header `Authorization` en cada pedido. El token se guarda en `sessionStorage` (ver [sección de seguridad](#almacenamiento-del-token-de-sesion)).

### 2. Frontend (portal)

```bash
cd portal
npm run dev
```

- Aplicación: `http://localhost:5173`

Para un build de producción:

```bash
npm run build      # type-check + vite build -> dist/
npm run preview    # sirve el build localmente
```

<a id="ciclo-de-vida-de-un-pedido"></a>

## Ciclo de vida de un pedido de comida · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

| # | Etapa | Quién actúa | Qué ocurre |
|---|---|---|---|
| 1 | **Armado del pedido** | Jefe de Servicio | Elige periodicidad (diaria, semanal o mensual), fecha de inicio y opcionalmente días excluidos; selecciona nominativamente a las personas (de su sector o residentes) por cada tipo de comida. El tipo de menú se toma de la ficha de cada persona. El sistema valida el horario de corte y rechaza fechas vencidas. |
| 2 | **Condición Regular / Excepción** | Sistema | Al confirmar, cada solicitud se clasifica automáticamente: las primeras ocupan el cupo del sector para esa comida (**Regular**) y las que exceden el cupo quedan como **Excepción**. |
| 3 | **Pedido confirmado** | Jefe de Servicio | El pedido queda visible en el listado de su sector y puede modificarse o eliminarse mientras esté en estado `confirmado` (no revisado aún). |
| 4 | **Autorización nominada** | Servicio de Alimentación | Revisa los pedidos de todos los sectores y autoriza solicitud por solicitud (persona + comida), de forma individual o masiva; también puede rechazar el pedido completo. Se registra un historial de cambios de estado. Las cantidades autorizadas **no sobrescriben** las pedidas. |
| 5 | **Entrega en el kiosco** | Sector Comedor | Busca a la persona por DNI (teclado numérico en pantalla), consulta sus comidas autorizadas del día y el tipo de menú, verifica qué ya fue entregada y registra la entrega — simple o de varias comidas a la vez. Puede registrar un retiro por terceros (DNI/nombre del responsable). Una misma comida no puede entregarse dos veces. |
| 6 | **Reportes y exportación** | Servicio de Alimentación | Consulta resúmenes de pedidas / autorizadas / entregadas agrupadas por período (día/semana/mes), sector, tipo de comida, tipo de menú o condición, con indicadores, gráficos y descarga CSV con los mismos filtros. |

<a id="seeds"></a>

## Seeds · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

Los seeds cargan datos iniciales y de prueba: roles, permisos, sectores, tipos de personal y de menú, usuarios, personal, cupos, pedidos con detalles, entregas y ajustes del sistema.

```bash
cd admin
poetry run flask --app main reset-db   # recrea las tablas (borra los datos)
poetry run flask --app main seed-db    # carga los seeds en orden de dependencias
```

### Cuentas del seed

| Email | Nombre y apellido | DNI | Rol | Sector | Contraseña |
|---|---|---|---|---|---|
| `user@example.com` | Jorge Suarez | 12345678 | Administrador | — | `placeholder_hash` |
| `user2@example.com` | Roxana García | 87654321 | Administrador | — | `placeholder_hash` |
| `user3@example.com` | Sergio López | 11223344 | Administrador | — | `placeholder_hash` |
| `jefe@example.com` | Juan Pérez | 22334455 | Jefe de Servicio | Sector asignado | `placeholder_hash` |
| `servicio@example.com` | María González | 33445566 | Servicio de Alimentación | — (gestiona todos los sectores) | `placeholder_hash` |
| `comedor@example.com` | Carlos Rodríguez | 44556677 | Sector Comedor | — (solo lectura global) | `placeholder_hash` |

> **Sobre las contraseñas:** `crear_usuario()` hashea con Flask-Bcrypt el valor que recibe, así que la contraseña de todas las cuentas del seed es literalmente **`placeholder_hash`** (el texto que trae el campo `contrasena_hash` del seed) y las seis cuentas pueden iniciar sesión con ella. Para el deploy conviene cambiar estas contraseñas desde el panel de administración (Usuarios → editar) o actualizando el hash en la base de datos.

### Recorrido sugerido en la aplicación

1. **Administrador**: entrar al panel, revisar usuarios/sectores/personal y los ajustes del sistema (paginado, mantenimiento).
2. **Jefe de Servicio** (`jefe@example.com`): gestionar el personal de su sector, armar un pedido semanal con su personal (ver la condición Regular/Excepción según el cupo) y confirmarlo.
3. **Servicio de Alimentación** (`servicio@example.com`): autorizar el pedido (individual o masivo), ajustar cupos, generar almuerzos de residentes y mirar los reportes con su CSV.
4. **Sector Comedor** (`comedor@example.com`): en el kiosco, buscar por DNI y registrar la entrega de las comidas autorizadas del día.

<a id="testing"></a>

## Testing · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

### Backend

La suite corre con pytest sobre los módulos de validación, servicios y enums del core, sin necesidad de base de datos (los tests que consultan repositorios usan monkeypatching):

```bash
cd admin
poetry run pytest tests -q
```

- **100 tests** en 8 archivos: `test_validaciones_conversiones.py`, `test_validaciones_texto.py`, `test_validaciones_entero.py`, `test_validaciones_fechas_opciones.py`, `test_enums.py`, `test_exportacion_service.py`, `test_resumen_service.py` y `test_pedido_service.py`.
- Cubren: validaciones de entrada (texto, email, DNI, enteros, fechas ISO, opciones, paginación), conversiones y booleanos tolerantes, enums del dominio, exportación a CSV (formato, rango obligatorio, celdas seguras anti-fórmulas, BOM UTF-8), armado de resúmenes (filtros, total general, diferencia pedidas − autorizadas) y reglas de fechas de los pedidos (periodicidad diaria/semanal/mensual, fechas excluidas, horario de corte).

### Frontend

```bash
cd portal
npm run type-check   # chequeo de tipos con vue-tsc
npm run lint         # ESLint + oxlint
npm run build        # build de producción con chequeo de tipos
```

<a id="estructura-del-proyecto"></a>

## Estructura del Proyecto detallada · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

```text
code/
├── admin/                                                    # Backend en Python/Flask: API REST, panel de administración, modelos y base de datos
│   ├── .venv/                                                # Entorno virtual de Python con las dependencias instaladas (generado, ignorado por Git)
│   ├── .vscode/                                              # Configuración local de Visual Studio Code
│   │   └── settings.json                                     # Configura Poetry como gestor de entornos y paquetes de Python
│   ├── flask_session/                                        # Archivos de sesión del servidor generados por Flask-Session en ejecución (ignorado por Git)
│   ├── logs/                                                 # Registros de la aplicación; contiene app.log generado en ejecución (ignorado por Git)
│   ├── src/                                                  # Código fuente del backend, dividido en núcleo (core) y capa web
│   │   ├── core/                                             # Núcleo de la aplicación: modelos, repositorios, seeds, servicios y utilidades
│   │   │   ├── models/                                       # Modelos SQLAlchemy que definen las tablas y relaciones de la base de datos
│   │   │   │   ├── ajuste.py                                 # Modelo Ajustes: horarios de comidas, horario de corte, mantenimiento e ítems por página
│   │   │   │   ├── cupo.py                                   # Modelo Cupo: cantidad máxima de comidas por sector y tipo de comida
│   │   │   │   ├── detalle_entrega.py                        # Modelo DetalleEntrega: vínculo entre una entrega y cada detalle de pedido entregado
│   │   │   │   ├── detalle_pedido.py                         # Modelo DetallePedido: comida pedida por persona, con menú, condición y autorización
│   │   │   │   ├── entrega.py                                # Modelo Entrega: cabecera con responsable, DNI/nombre y fecha-hora de entrega
│   │   │   │   ├── enums.py                                  # Enumeraciones: EstadoPedido (confirmado/autorizado/rechazado), TipoComida y Condicion
│   │   │   │   ├── historial_autorizacion.py                 # Modelo HistorialAutorizacion: auditoría de cambios de estado de autorización
│   │   │   │   ├── pedido.py                                 # Modelo Pedido: pedido de un sector para una fecha, estado y datos de revisión
│   │   │   │   ├── permiso.py                                # Modelo Permiso: módulo y acción autorizable
│   │   │   │   ├── personal.py                               # Modelo Personal: personas con DNI, tipo de personal, sector y tipo de menú
│   │   │   │   ├── rol.py                                    # Modelo Roles: roles del sistema y su relación con usuarios y permisos
│   │   │   │   ├── rol_permiso.py                            # Modelo RolPermiso: tabla asociativa entre roles y permisos
│   │   │   │   ├── sectores.py                               # Modelo Sectores: nombre, descripción, estado activo y usuarios asociados
│   │   │   │   ├── tipo_menu.py                              # Modelo TipoMenu: tipos de menú (General, Vegetariano, Celíaco, etc.)
│   │   │   │   ├── tipo_personal.py                          # Modelo TipoPersonal: tipos de personal (fijo, residente, etc.)
│   │   │   │   └── usuarios.py                               # Modelo Usuarios: cuentas con email, credenciales, rol y sector
│   │   │   ├── Repository/                                   # Repositorios: consultas y operaciones de base de datos por entidad
│   │   │   │   ├── ajuste_repository.py                      # Obtiene y actualiza el registro único de ajustes del sistema
│   │   │   │   ├── almuerzos_residentes_repository.py        # Consulta residentes activos y almuerzos existentes; guarda almuerzos generados
│   │   │   │   ├── cupo_repository.py                        # CRUD y búsqueda de cupos; verifica si un cupo tiene pedidos asociados
│   │   │   │   ├── detalle_entrega_repository.py             # Crea detalles de entrega y consulta qué detalles ya fueron entregados
│   │   │   │   ├── detalle_pedido_repository.py              # Crea, lista y actualiza los detalles (comidas por persona) de cada pedido
│   │   │   │   ├── entrega_repository.py                     # Registra entregas con sus detalles, las lista/filtra y calcula totales
│   │   │   │   ├── exportacion_repository.py                 # Consulta agregada de comidas autorizadas por persona para exportar
│   │   │   │   ├── menu_repository.py                        # CRUD, búsqueda y validación de uso de tipos de menú
│   │   │   │   ├── pedido_repository.py                      # CRUD, filtros, totales, autorización/rechazo y conflictos de pedidos
│   │   │   │   ├── permisos_repository.py                    # Crea, lista, obtiene y actualiza permisos
│   │   │   │   ├── personal_repository.py                    # CRUD, búsquedas y consultas de personal (incluye carga masiva y validación de uso)
│   │   │   │   ├── resumen_repository.py                     # Consultas de agregación para resúmenes de pedidos, autorizaciones y entregas
│   │   │   │   ├── rol_permiso_repository.py                 # Asigna, consulta y quita permisos de un rol
│   │   │   │   ├── roles_repository.py                       # Crea, lista, actualiza y consulta roles y si poseen un permiso
│   │   │   │   ├── sectores_repository.py                    # CRUD, búsqueda y asociación de jefes/usuarios con sectores
│   │   │   │   ├── tipos_personal_repository.py              # Crea, lista y actualiza tipos de personal
│   │   │   │   └── usuarios_repository.py                    # CRUD, búsqueda, cambio de estado y validación de email/DNI de usuarios
│   │   │   ├── Seeds/                                        # Datos iniciales y de prueba para poblar la base de datos
│   │   │   │   ├── __init__.py                               # Ejecuta todos los seeds en orden de dependencias mediante run()
│   │   │   │   ├── ajuste_seeds.py                           # Crea el registro inicial de ajustes (horarios y corte) si no existe
│   │   │   │   ├── cupo_seeds.py                             # Carga cupos iniciales por sector y tipo de comida
│   │   │   │   ├── detalle_entrega_seeds.py                  # Carga detalles de entrega de ejemplo
│   │   │   │   ├── detalle_pedido_seeds.py                   # Carga las comidas/personas de los pedidos de ejemplo
│   │   │   │   ├── entrega_seeds.py                          # Carga entregas de ejemplo
│   │   │   │   ├── menu_seeds.py                             # Crea los tipos de menú iniciales (General, Vegetariano, Celíaco)
│   │   │   │   ├── pedido_seeds.py                           # Crea pedidos de prueba en distintos estados y fechas
│   │   │   │   ├── permisos_seeds.py                         # Crea permisos iniciales por módulo y acción
│   │   │   │   ├── personal_seeds.py                         # Carga personal de ejemplo en distintos sectores
│   │   │   │   ├── rol_permiso_seeds.py                      # Asigna permisos iniciales a cada rol
│   │   │   │   ├── roles_seeds.py                            # Crea los roles iniciales (Administrador, Jefe de Servicio, Servicio de Alimentación, Sector Comedor)
│   │   │   │   ├── sectores_seeds.py                         # Crea los sectores iniciales
│   │   │   │   ├── tipos_personal_seeds.py                   # Crea los tipos de personal iniciales
│   │   │   │   └── usuarios_seeds.py                         # Crea usuarios de ejemplo con rol y sector
│   │   │   ├── services/                                     # Lógica de negocio y validaciones; orquesta repositorios y modelos
│   │   │   │   ├── ajuste_service.py                         # Valida y guarda los ajustes del sistema (horarios, corte, mantenimiento, paginación)
│   │   │   │   ├── almuerzos_residentes_service.py           # Genera almuerzos para residentes activos y reporta los omitidos con su motivo
│   │   │   │   ├── autorizacion_service.py                   # Lista autorizaciones, obtiene el detalle y autoriza/rechaza pedidos
│   │   │   │   ├── cupo_service.py                           # Valida datos/filtros y gestiona alta, edición, listado y baja de cupos
│   │   │   │   ├── entrega_service.py                        # Registra entregas simples/múltiples, las lista y calcula resúmenes
│   │   │   │   ├── exportacion_service.py                    # Valida filtros y genera CSV de comidas autorizadas y totales
│   │   │   │   ├── google_auth_service.py                    # Verifica el id_token de Google y traduce errores propios del servicio
│   │   │   │   ├── login_service.py                          # Autentica usuarios con email/contraseña y cierra sesión
│   │   │   │   ├── pedido_service.py                         # Reglas de pedidos: fechas, horario de corte, condición, conflictos y armado de filas
│   │   │   │   ├── permisos_service.py                       # Comprueba permisos por rol y expone decoradores de autorización
│   │   │   │   ├── personal_service.py                       # Valida y gestiona personal, permisos por sector y carga de CSV
│   │   │   │   ├── resumen_service.py                        # Valida filtros y arma resúmenes de pedidos, autorizaciones y entregas
│   │   │   │   ├── sectores_service.py                       # Valida y gestiona sectores, jefes y reglas de activación/eliminación
│   │   │   │   ├── session_service.py                        # Sesión web: autenticación, decorador login_required e inicio de sesión
│   │   │   │   ├── tipo_menu_service.py                      # Valida y gestiona tipos de menú (alta, edición, baja)
│   │   │   │   ├── usuario_service.py                        # Valida y gestiona usuarios (alta, edición, cambio de estado, baja)
│   │   │   │   └── validaciones.py                           # Helpers de validación de textos, email, DNI, fechas, enteros y paginación
│   │   │   ├── __init__.py                                   # Inicializador del paquete core (vacío)
│   │   │   ├── bcrypt.py                                     # Instancia compartida de Flask-Bcrypt para hashear y verificar contraseñas
│   │   │   └── database.py                                   # Configura SQLAlchemy: extiende la app, define Base y reset_db() para recrear tablas
│   │   └── web/                                              # Capa web de Flask: controladores, API, middleware, plantillas y configuración
│   │       ├── controllers/                                  # Controladores de vistas HTML del panel de administración (blueprints)
│   │       │   ├── admin.py                                  # Dashboard y perfil del usuario autenticado
│   │       │   ├── ajustes.py                                # Formulario y guardado de ajustes del sistema
│   │       │   ├── auth.py                                   # Login web, autenticación y logout
│   │       │   ├── cupos.py                                  # Listado y CRUD web de cupos
│   │       │   ├── personal.py                               # Listado, alta/edición, baja/activación e importación CSV de personal
│   │       │   ├── sectores.py                               # Listado y CRUD web de sectores
│   │       │   ├── tipos_menu.py                             # Listado y CRUD web de tipos de menú
│   │       │   └── usuarios.py                               # Listado y CRUD web de usuarios (incluye activar/desactivar)
│   │       ├── handlers/                                     # Manejadores de errores, documentación Swagger y endpoints de la API
│   │       │   ├── api/                                      # Blueprints de la API REST v1
│   │       │   │   ├── almuerzos_residentes_api.py           # Endpoint para generar almuerzos de residentes
│   │       │   │   ├── autenticacion_api.py                  # Login, login con Google, logout, /auth/me y decoradores de token/rol/permiso
│   │       │   │   ├── autorizaciones_api.py                 # Listado, detalle, autorización, rechazo y fechas de autorizaciones
│   │       │   │   ├── comidas_autorizadas_api.py            # Consulta de comidas autorizadas por persona y con filtros
│   │       │   │   ├── cupos_api.py                          # CRUD REST de cupos (/quotas)
│   │       │   │   ├── entregas_api.py                       # Registro y consulta de entregas, detalle y resumen
│   │       │   │   ├── errores_api.py                        # Helper api_error() para respuestas de error JSON unificadas
│   │       │   │   ├── exportacion_csv.py                    # Endpoints y helpers para descargar exportaciones en CSV
│   │       │   │   ├── general_api.py                        # Endpoints públicos de configuración, tipos de menú y tipos de personal
│   │       │   │   ├── pedidos_api.py                        # CRUD y validación de pedidos (/requests)
│   │       │   │   ├── personal_api.py                       # Listado, detalle y CRUD de personal, y personal por sector
│   │       │   │   ├── resumenes_api.py                      # Resúmenes estadísticos de pedidos, autorizaciones y entregas
│   │       │   │   ├── sectores_api.py                       # Listado y detalle de sectores
│   │       │   │   └── usuarios_api.py                       # Listado, creación y edición de usuarios
│   │       │   ├── error.py                                  # Manejadores HTML de errores HTTP (404, 405, 401, 403, 500)
│   │       │   └── swagger_api.py                            # Especificación OpenAPI (/api/v1/swagger.json) que consume Swagger UI
│   │       ├── middleware/                                   # Middlewares de Flask
│   │       │   └── mantenimiento.py                          # Bloquea rutas web (no API) en mantenimiento, salvo login y ajustes
│   │       ├── templates/                                    # Plantillas Jinja2 del panel de administración
│   │       │   ├── admin/                                    # Páginas del panel de administración
│   │       │   │   ├── ajustes.html                          # Formulario de ajustes del sistema
│   │       │   │   ├── cupos.html                            # Listado de cupos
│   │       │   │   ├── dashboard.html                        # Panel principal de administración
│   │       │   │   ├── form_cupo.html                        # Formulario de alta/edición de cupo
│   │       │   │   ├── form_sector.html                      # Formulario de alta/edición de sector
│   │       │   │   ├── form_tipo_menu.html                   # Formulario de alta/edición de tipo de menú
│   │       │   │   ├── form_usuario.html                     # Formulario de alta/edición de usuario
│   │       │   │   ├── perfil.html                           # Datos del perfil del usuario autenticado (solo lectura)
│   │       │   │   ├── sectores.html                         # Listado de sectores
│   │       │   │   ├── tipos_menu.html                       # Listado de tipos de menú
│   │       │   │   └── usuarios.html                         # Listado de usuarios
│   │       │   ├── auth/                                     # Plantillas de autenticación
│   │       │   │   └── login.html                            # Página de inicio de sesión web
│   │       │   ├── personal/                                 # Plantillas de gestión de personal
│   │       │   │   ├── form.html                             # Formulario de alta/edición de personal
│   │       │   │   └── index.html                            # Listado de personal
│   │       │   ├── about.html                                # Página informativa "Acerca de"
│   │       │   ├── error.html                                # Página genérica de error HTTP
│   │       │   ├── home.html                                 # Página de bienvenida/inicio
│   │       │   ├── layout.html                               # Plantilla base con barra lateral, navegación, macros de íconos y estilos
│   │       │   └── mantenimiento.html                        # Página mostrada cuando el sitio está en mantenimiento
│   │       ├── __init__.py                                   # Fábrica create_app(): configura Flask, sesiones, CORS, blueprints, middleware y errores
│   │       └── config.py                                     # Configuración por entorno (desarrollo/producción/testing), CORS, JWT y logging
│   ├── static/                                               # Archivos estáticos servidos por Flask
│   │   └── styles.css                                        # Hoja de estilos global del panel de administración (tokens, layout y componentes)
│   ├── tests/                                                # Pruebas del backend (pytest): 100 tests sobre validaciones, servicios y enums
│   │   ├── __init__.py                                       # Inicializador del paquete de tests (vacío)
│   │   ├── test_validaciones_conversiones.py                 # limpiar_texto, a_entero, parsear_bool y cálculo de páginas
│   │   ├── test_validaciones_texto.py                        # Validación de textos, correos electrónicos y DNI
│   │   ├── test_validaciones_entero.py                       # Validación de enteros y del número de página
│   │   ├── test_validaciones_fechas_opciones.py              # Validación de fechas ISO y de opciones permitidas
│   │   ├── test_enums.py                                     # Enums del dominio (EstadoPedido, TipoComida, Condicion)
│   │   ├── test_exportacion_service.py                       # Exportación a CSV: formato, rango, celdas seguras y armado de archivos
│   │   ├── test_resumen_service.py                           # Filtros de resúmenes, total general y diferencia pedidas−autorizadas
│   │   └── test_pedido_service.py                            # Reglas de fechas de los pedidos: periodicidad y exclusiones
│   ├── .env.example                                          # Plantilla de variables de entorno (BD, SECRET_KEY, JWT, Google, logs, CORS)
│   ├── .gitignore                                            # Archivos y carpetas ignorados por Git (entornos, logs, sesiones, caché, etc.)
│   ├── main.py                                               # Punto de entrada: carga .env y ejecuta la aplicación Flask en modo debug
│   ├── poetry.lock                                           # Versiones exactas de dependencias resueltas por Poetry
│   ├── poetry.toml                                           # Configura Poetry para crear el entorno virtual dentro del proyecto (.venv)
│   ├── pyproject.toml                                        # Metadatos, dependencias del proyecto y grupo de dependencias de tests
│   ├── README.md                                             # Nota breve del proyecto de admin
│   └── requirements.txt                                      # Dependencias con versiones fijadas (salida de pip freeze)
│
├── portal/                                                   # Frontend en Vue 3 + TypeScript + Pinia + Vite para Jefes de Servicio, Alimentación y Comedor
│   ├── .vscode/                                              # Configuración local de Visual Studio Code
│   │   └── extensions.json                                   # Extensiones recomendadas (Volar, ESLint, Prettier, Oxlint, EditorConfig)
│   ├── public/                                               # Archivos estáticos públicos que Vite copia tal cual a la build
│   │   └── favicon.ico                                       # Ícono de la pestaña del navegador
│   ├── src/                                                  # Código fuente del portal
│   │   ├── assets/                                           # Estilos e imágenes compartidas
│   │   │   ├── autorizacion.css                              # Estilos específicos del módulo de Autorización
│   │   │   ├── kiosco.css                                    # Estilos de la pantalla de kiosco de entrega
│   │   │   ├── logo-hiaep.png                                # Logo del Hospital HIAEP usado en login, acceso denegado y layout
│   │   │   ├── main.css                                      # Reset mínimo y estilos base (el estilo principal está en styles.css)
│   │   │   ├── styles.css                                    # Estilos globales y tokens de diseño (colores, tipografía, componentes)
│   │   │   └── tecladoNumerico.css                           # Estilos del teclado numérico del kiosco
│   │   ├── components/                                       # Componentes UI reutilizables de toda la aplicación
│   │   │   ├── AppLayout.vue                                 # Layout principal: sidebar por rol, header, menú, cuenta y cierre de sesión
│   │   │   ├── BotonIcono.vue                                # Botón con ícono accesible, con estados de peligro y deshabilitado
│   │   │   ├── EstadoCarga.vue                               # Indicador visual de carga con spinner y texto
│   │   │   ├── EstadoError.vue                               # Mensaje de error con botón "Reintentar"
│   │   │   ├── EstadoVacio.vue                               # Mensaje para listados sin resultados
│   │   │   ├── ModalDialogo.vue                              # Modal basado en <dialog> con título, cierre y tamaño ancho opcional
│   │   │   └── PaginacionTabla.vue                           # Controles de paginación (anterior, números de página, siguiente)
│   │   ├── modules/                                          # Módulos funcionales organizados por dominio
│   │   │   ├── autorizacion/                                 # Módulo de autorización de pedidos (Servicio de Alimentación)
│   │   │   │   ├── components/
│   │   │   │   │   └── AutorizacionTabla.vue                 # Tabla paginada de pedidos del período con exportación
│   │   │   │   ├── services/
│   │   │   │   │   ├── almuerzosResidentesService.js         # Llama a POST /resident-lunches y traduce errores de validación
│   │   │   │   │   ├── Autorizacionapi.js                    # Cliente API de pedidos, detalle, fechas y autorizar/rechazar
│   │   │   │   │   └── exportacionAutorizacionesService.js   # Descarga CSV de comidas autorizadas y totales
│   │   │   │   ├── stores/
│   │   │   │   │   └── Autorizacion.js                       # Store de pedidos, filtros, sectores/menús y acciones autorizar/rechazar
│   │   │   │   ├── views/
│   │   │   │   │   ├── AlmuerzosResidentesView.vue           # Generación de almuerzos de residentes por rango de fechas
│   │   │   │   │   ├── AutorizacionDetalleView.vue           # Detalle de un pedido con decisiones por persona y confirmación
│   │   │   │   │   └── AutorizacionView.vue                  # Pantalla principal de autorización con filtros, totales y exportación
│   │   │   │   └── routes.ts                                 # Rutas del módulo (/autorizaciones, detalle y almuerzos de residentes)
│   │   │   ├── cupos/                                        # Módulo de cupos por sector y tipo de comida
│   │   │   │   ├── services/
│   │   │   │   │   └── cuposService.js                       # Cliente API de cupos (listar, obtener, crear, editar, eliminar) y sectores
│   │   │   │   ├── views/
│   │   │   │   │   ├── FormularioCupoView.vue                # Formulario de alta/edición de cupo
│   │   │   │   │   └── ListadoCuposView.vue                  # Listado de cupos por sector con filtros, orden y eliminación
│   │   │   │   └── routes.ts                                 # Rutas del módulo (/cupos, nuevo y edición)
│   │   │   ├── entrega/                                      # Módulo de kiosco de entrega de comidas (Sector Comedor)
│   │   │   │   ├── components/
│   │   │   │   │   └── TecladoNumerico.vue                   # Teclado en pantalla para ingresar DNI en el kiosco
│   │   │   │   ├── services/
│   │   │   │   │   └── entregaService.js                     # Cliente API de comidas autorizadas y registro/consulta de entregas
│   │   │   │   ├── views/
│   │   │   │   │   └── KioscoEntregaView.vue                 # Kiosco: busca comidas autorizadas y registra entregas
│   │   │   │   └── routes.ts                                 # Ruta del kiosco (/kiosco), exclusiva del Sector Comedor
│   │   │   ├── pedidos/                                      # Módulo de pedidos y personal del sector (Jefe de Servicio)
│   │   │   │   ├── components/
│   │   │   │   │   ├── CalendarioDias.vue                    # Calendario mensual de días del rango; marca excluidos y ocupados
│   │   │   │   │   ├── RangoPedido.vue                       # Muestra el rango de fechas cubierto y la cantidad de días
│   │   │   │   │   └── TablaSeleccion.vue                    # Tabla paginada de personas con búsqueda y selección de comidas
│   │   │   │   ├── services/
│   │   │   │   │   ├── configuracion.js                      # Obtiene el horario de corte desde /configuration
│   │   │   │   │   ├── cupos.js                              # Obtiene los cupos del sector indexados por tipo de comida
│   │   │   │   │   ├── pedidos.js                            # Cliente API de pedidos: listar, obtener, crear, validar, editar y eliminar
│   │   │   │   │   └── personal.js                           # Cliente API de personal, tipos de personal y tipos de menú
│   │   │   │   ├── stores/
│   │   │   │   │   ├── borradorPedido.js                     # Store del pedido en armado (fecha, periodicidad, excluidas y selección)
│   │   │   │   │   └── corte.js                              # Store del horario de corte y reglas para modificar/eliminar pedidos
│   │   │   │   ├── views/
│   │   │   │   │   ├── NuevoPedidoView.vue                   # Armado/edición de pedido con calendario, cupos y selección
│   │   │   │   │   ├── PedidoDetalleView.vue                 # Detalle del pedido con comparación entre pedido y autorizado
│   │   │   │   │   ├── PedidosView.vue                       # Listado de pedidos del sector con filtros, cupos y acciones
│   │   │   │   │   ├── PersonalView.vue                      # Gestión de personal del sector (listado, alta, edición y baja)
│   │   │   │   │   └── ResumenPedidoView.vue                 # Resumen previo a confirmar el pedido y validación de conflictos
│   │   │   │   └── routes.ts                                 # Rutas del módulo (personal, pedidos, nuevo, detalle y resumen)
│   │   │   └── reportes/                                     # Módulo de reportes y estadísticas (Servicio de Alimentación)
│   │   │       ├── components/
│   │   │       │   ├── GraficoReporte.vue                    # Gráfico reutilizable con Chart.js (barras, dona o línea)
│   │   │       │   └── TablaResumen.vue                      # Tabla de detalle de reporte con totales y descarga CSV
│   │   │       ├── services/
│   │   │       │   └── reportesService.js                    # Cliente API de resúmenes (/summaries/*), filtros y descarga CSV
│   │   │       ├── views/
│   │   │       │   └── ReportesView.vue                      # Reportes con filtros, indicadores, gráficos y tablas
│   │   │       └── routes.ts                                 # Ruta del módulo (/reportes), solo Servicio de Alimentación
│   │   ├── router/                                           # Configuración de Vue Router
│   │   │   └── index.ts                                      # Router principal: rutas base, rutas por módulo y guardas de sesión/rol
│   │   ├── services/                                         # Servicios HTTP generales
│   │   │   ├── api.js                                        # apiFetch central (URL base, token Bearer, manejo de 401/errores) y clase ApiError
│   │   │   └── auth.js                                       # Login local y con Google, completar sesión validando rol y logout
│   │   ├── shared/                                           # Utilidades compartidas entre módulos
│   │   │   ├── formatDate.js                                 # Formatea fecha ISO YYYY-MM-DD a DD/MM/YYYY sin desfase horario
│   │   │   ├── notifyApiError.js                             # Traduce errores de la API a avisos/toasts centralizados
│   │   │   ├── toIsoDate.js                                  # Convierte fechas DD/MM/YYYY o YYYY-MM-DD a YYYY-MM-DD
│   │   │   └── useAsyncAction.js                             # Composable que evita envíos duplicados y expone loading
│   │   ├── stores/                                           # Stores Pinia globales
│   │   │   ├── auth.js                                       # Sesión (token/usuario), ruta inicial por rol y set/clear de sesión
│   │   │   ├── avisos.js                                     # API de notificaciones toast (info, éxito, advertencia, error)
│   │   │   ├── config.js                                     # Configuración del sistema (mantenimiento, paginación, horarios) y polling
│   │   │   └── storage.js                                    # Lectura, escritura y borrado del token en sessionStorage
│   │   ├── utils/                                            # Funciones utilitarias
│   │   │   ├── fechas.js                                     # Cálculo de rangos, días del rango, formatos y reglas de horario de corte
│   │   │   └── validaciones.js                               # Validaciones de formularios equivalentes a las del backend
│   │   ├── views/                                            # Vistas generales fuera de los módulos
│   │   │   ├── AccessDenied.vue                              # Página de acceso denegado por rol
│   │   │   ├── HomeView.vue                                  # Inicio con saludo al usuario y acceso al menú
│   │   │   ├── LoginView.vue                                 # Inicio de sesión con email/contraseña y Google
│   │   │   └── MantenimientoView.vue                         # Pantalla de sitio en mantenimiento con opción de reintentar
│   │   ├── App.vue                                           # Componente raíz: configuración inicial, modo mantenimiento, rehidratación y toasts
│   │   ├── main.ts                                           # Punto de entrada: hidrata sesión/configuración y monta Vue + Pinia + router
│   │   └── shims-vue.d.ts                                    # Declaración de tipos para importar archivos .vue en TypeScript
│   ├── .editorconfig                                         # Reglas de formato para editores (UTF-8, 2 espacios, LF, largo máximo 100)
│   ├── .env.example                                          # Plantilla de variables de entorno (VITE_API_URL y VITE_GOOGLE_CLIENT_ID)
│   ├── .env.local                                            # Variables de entorno para desarrollo local (API en 127.0.0.1:5000; ignorado por Git)
│   ├── .env.production                                       # Variables de entorno para producción (URL de API y Client ID de Google)
│   ├── .gitattributes                                        # Normaliza los finales de línea a LF
│   ├── .gitignore                                            # Archivos y carpetas ignorados por Git (node_modules, dist, .env, logs, etc.)
│   ├── .oxlintrc.json                                        # Configuración de Oxlint (plugins, entorno browser y reglas de corrección)
│   ├── .prettierrc.json                                      # Configuración de Prettier (sin punto y coma, comillas simples, ancho 100)
│   ├── env.d.ts                                              # Tipos de Vite (vite/client) para TypeScript
│   ├── eslint.config.ts                                      # Configuración de ESLint con Vue, TypeScript, Oxlint y Prettier
│   ├── index.html                                            # HTML de entrada con #app, favicon y fuente Google
│   ├── package-lock.json                                     # Árbol exacto de dependencias npm
│   ├── package.json                                          # Metadatos, scripts (dev/build/lint/format) y dependencias del portal
│   ├── README.md                                             # Documentación de uso del portal (setup, módulos y manejo de errores)
│   ├── tsconfig.app.json                                     # Configuración de TypeScript para la app (DOM, alias @ y chequeo estricto)
│   ├── tsconfig.json                                         # Configuración raíz de TypeScript que referencia app y node
│   ├── tsconfig.node.json                                    # Configuración de TypeScript para archivos de herramientas Node (Vite/ESLint)
│   └── vite.config.ts                                        # Configuración de Vite (plugin Vue, devtools y alias @ hacia src)
│
├── LICENSE                                                   # Licencia MIT del código y la documentación del proyecto
└── README.md                                                 # Este documento
```

<a id="almacenamiento-del-token-de-sesion"></a>

## Almacenamiento del token de sesión (sessionStorage) · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

El portal almacena el JWT de acceso en **`sessionStorage`** (clave `portal_token`) y **no** en memoria, `localStorage` ni cookies `HttpOnly`.

| Alternativa | Ventajas | Riesgos / Motivo de descarte |
|-------------|----------|------------------------------|
| **Memoria (Pinia / JS variable)** | No accesible vía `localStorage`/`sessionStorage` ante XSS. | Se pierde al recargar la página (`F5`), interrumpiendo la operación diaria en el hospital. |
| **`localStorage`** | Persiste entre pestañas y reinicios del navegador. | Expuesto indefinidamente ante XSS; compartido entre pestañas en equipos hospitalarios (mismo usuario, múltiples turnos). |
| **Cookies `HttpOnly; Secure; SameSite=Strict`** | Inaccesible desde JavaScript; defensa nativa contra CSRF. | Requiere configuración de dominios/subdominios en LINTI; la API REST es *stateless* y espera el token en header `Authorization: Bearer`, no en cookie automática. |
| **`sessionStorage` (elegido)** | Mantiene la sesión activa ante recargas (`F5`) durante todo el turno y se destruye al cerrar la pestaña/navegador. Aislado por pestaña. | Mitigado: templates escapan automáticamente (Vue 3), sin `console.log(token)`, token nunca en URL. |

El token se escribe **solo** en el body de respuesta JSON de `/auth/login` y `/auth/google` (nunca en query string), se guarda vía `writeToken()` → `sessionStorage.setItem('portal_token', ...)` y se elimina en `clearToken()` → `sessionStorage.removeItem('portal_token')` al hacer logout o recibir `401`.

<a id="autores"></a>

## Autores · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

**Grupo 16**

- **Joaquin Alejo Gimenez Ruiz**
- **Luciano Varalli**
- **Dafne Lucía Farfán**
- **Romina Alberdi**
- **Nicole Chavez**

<a id="licencia"></a>

## Licencia · <small>[↑ Volver a la tabla de contenido](#tabla-de-contenido)</small>

El código y la documentación originales de este repositorio están bajo la **licencia MIT** (ver [`LICENSE`](LICENSE)).

Esta licencia **no cubre**:

- El nombre y el logo del **Hospital Interzonal de Agudos Especializado en Pediatría "Sor María Ludovica" (HIAEP)**, que pertenecen a la institución y se usan en este prototipo académico con fines exclusivamente educativos. El permiso no se extiende a terceros.
- Las dependencias de terceros (npm, Poetry), que conservan sus propias licencias.

Este proyecto es un **prototipo educativo** desarrollado como Trabajo Integrador 2026 de la cátedra (UNLP — LINTI). No está pensado para uso productivo en un entorno hospitalario real y se distribuye **sin garantía**.
