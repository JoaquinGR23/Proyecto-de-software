# Índice de planes: Persona 1 (Etapa 2)

Estados: `pendiente` · `en curso` · `hecho` · `bloqueado`.
Regla: un plan por vez, en el orden de la tabla, salvo que se indique otra cosa.

| # | Archivo | Plan | Tamaño | Estado | Rama | Depende de |
|---|---------|------|--------|--------|------|------------|
| 01 | 01-error-unificado.md | Formato de error unificado de la API | M | hecho | feature/p1-error-unificado | n/a |
| 02 | 02-configuration-publico.md | GET /configuration público y completo (valores semilla) | S-M | pendiente | feature/p1-configuration-publico | 01 |
| 03 | 03-health-mantenimiento.md | GET /health y 503 de mantenimiento global | S | pendiente | feature/p1-health-mantenimiento | 01 |
| 04 | (por escribir) | Portal: revisar base existente (api.js, .env, estructura por módulos) y manejo uniforme de errores | M | pendiente | n/a | 01 |
| 05 | 05-sesion-persistente.md | Portal: sesión persistente tras F5, guards con roles, acceso denegado, bloqueo de Administrador | S-M | hecho | feature/p1-portal-sesion | n/a |
| 06 | (por escribir) | Portal: layout, menú por rol, vue-sonner, loaders, estados vacíos | M | pendiente | n/a | 05 |
| 07 | (por escribir) | Ajustes admin: horarios de comidas y corte editables | M | pendiente | n/a | 02 |
| 08 | (por escribir) | Login API: bloquear Administrador, devolver user, JWT configurable | S-M | pendiente | n/a | 01 |
| 09 | (por escribir) | Portal: pantalla de mantenimiento | S | pendiente | n/a | 02, 03, 05 |
| 10 | (por escribir) | Cupos y sectores: scoping por rol, PUT sin validación de entregado, alias personnel-types | M | pendiente | n/a | 01 |
| 11 | (por escribir) | Portal: gestión de cupos | M | pendiente | n/a | 10, 06 |
| 12 | (por escribir) | POST /auth/google | M | pendiente | n/a | 08 |
| 13 | (por escribir) | Portal: botón de Google | S | pendiente | n/a | 12, 05 |
| 14 | (por escribir) | Doc: dónde se guarda el token, colección Postman, responsive y accesibilidad | S | pendiente | n/a | todos |

## Bitácora (completar al cerrar cada plan)
- 01-error-unificado: helper api_error creado, manejadores globales y decoradores migrados. cupos_api expone errors por campo con _errores_por_campo. Handlers migrados: autorizaciones_api, comidas_autorizadas_api, entregas_api, pedidos_api, usuarios_api, sectores_api, personal_api, general_api, resumenes_api, autenticacion_api. http_exception para HTTPException registrado en create_app. Swagger con ApiError y referencias. Rama feature/p1-error-unificado, 17 commits. Criterios verificados: 404 JSON en /api/v1/*, 401 sin token, 403 sin permiso, 400 con errors por campo, 415/400 JSON para errores de request, respuestas success sin modificar.
- 05-sesion-persistente: sesión persistente en portal con token en sessionStorage, hidratación antes del router, guard por roles, acceso denegado y bloqueo de Administrador. Archivos tocados: portal/src/stores/storage.js, portal/src/stores/auth.js, portal/src/main.ts, portal/src/services/api.js, portal/src/services/auth.js, portal/src/router/index.ts, portal/src/views/AccessDenied.vue, portal/src/views/LoginView.vue. Ejemplos JSON: /auth/login antes devolvía token sin validar rol; después login valida rol y lanza error si rol no permitido. /auth/me antes se llamaba sin token explícito → 401; después apiFetch acepta token y handle401:false. 401/403 en hidratación limpia sesión, 503/red mantiene token. Pendientes/dudas: /auth/login backend sigue emitiendo token a Administrador, bloqueo solo frontend; confirmar POST /api/auth/google; GET /api/configuration debe ser público y consumirse al iniciar app para modo mantenimiento 503; deuda técnica 9 errores lint preexistentes no tocados. Rama feature/p1-portal-sesion.
