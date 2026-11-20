# Grupo 16

## Luciano Varalli
## Joaquin Alejo Gimenez Ruiz
## Dafne Lucía Farfán
## Romina Alberdi
## Nicole Chavez

---

## Almacenamiento del token de sesión (sessionStorage)

El portal almacena el JWT de acceso en **`sessionStorage`** (clave `portal_token`) y **no** en memoria, `localStorage` ni cookies `HttpOnly`.

| Alternativa | Ventajas | Riesgos / Motivo de descarte |
|-------------|----------|------------------------------|
| **Memoria (Pinia / JS variable)** | No accesible vía `localStorage`/`sessionStorage` ante XSS. | Se pierde al recargar la página (`F5`), interrumpiendo la operación diaria en el hospital. |
| **`localStorage`** | Persiste entre pestañas y reinicios del navegador. | Expuesto indefinidamente ante XSS; compartido entre pestañas en equipos hospitalarios (mismo usuario, múltiples turnos). |
| **Cookies `HttpOnly; Secure; SameSite=Strict`** | Inaccesible desde JavaScript; defensa nativa contra CSRF. | Requiere configuración de dominios/subdominios en LINTI; la API REST es *stateless* y espera el token en header `Authorization: Bearer`, no en cookie automática. |
| **`sessionStorage` (elegido)** | Mantiene la sesión activa ante recargas (`F5`) durante todo el turno y se destruye al cerrar la pestaña/navegador. Aislado por pestaña. | Mitigado: templates escapan automáticamente (Vue 3), sin `console.log(token)`, token nunca en URL. |

El token se escribe **solo** en el body de respuesta JSON de `/auth/login` y `/auth/google` (nunca en query string), se guarda vía `writeToken()` → `sessionStorage.setItem('portal_token', ...)` y se elimina en `clearToken()` → `sessionStorage.removeItem('portal_token')` al hacer logout o recibir `401`.
