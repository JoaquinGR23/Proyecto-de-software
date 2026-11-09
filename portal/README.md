# portal

This template should help get you started developing with Vue 3 in Vite.

## Recommended IDE Setup

[VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur).

## Recommended Browser Setup

- Chromium-based browsers (Chrome, Edge, Brave, etc.):
  - [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
  - [Turn on Custom Object Formatter in Chrome DevTools](http://bit.ly/object-formatters)
- Firefox:
  - [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)
  - [Turn on Custom Object Formatter in Firefox DevTools](https://fxdx.dev/firefox-devtools-custom-object-formatters/)

## Type Support for `.vue` Imports in TS

TypeScript cannot handle type information for `.vue` imports by default, so we replace the `tsc` CLI with `vue-tsc` for type checking. In editors, we need [Volar](https://marketplace.visualstudio.com/items?itemName=Vue.volar) to make the TypeScript language service aware of `.vue` types.

## Customize configuration

See [Vite Configuration Reference](https://vite.dev/config/).

## Project Setup

```sh
npm install
```

### Compile and Hot-Reload for Development

```sh
npm run dev
```

### Type-Check, Compile and Minify for Production

```sh
npm run build
```

### Lint with [ESLint](https://eslint.org/)

```sh
npm run lint
```

## Configuración de entorno

Copia `.env.example` a `.env` y ajusta `VITE_API_URL`. El archivo `.env` está ignorado por Git.

## Estructura por módulos

El portal está organizado por módulos para evitar conflictos entre personas:
```
src/
  modules/
    pedidos/
      views/ components/ services/ routes.ts
    autorizacion/
    entrega/
    reportes/
  shared/
    notifyApiError.js
    useAsyncAction.js
    formatDate.js
    toIsoDate.js
  router/
  stores/
```

Cada módulo exporta sus rutas desde `routes.ts`. `src/router/index.ts` las importa y las agrega. Para agregar una ruta nueva, edita solo el `routes.ts` de tu módulo, manteniendo `meta.roles`, `meta.title` y `meta.menu`.

## Manejo de errores

La API devuelve `{ status, message, errors? }`.

* `ApiError` expone `status`, `message` y `errors`.
* Usa `shared/notifyApiError(err)` para centralizar toasts:
  - 400 → `errors` se muestra por campo en el formulario; sin `errors` toast.
  - 403 → "No tiene permisos..."
  - 404 → "El recurso no existe..."
  - 409 → toast con `message` + callback opcional `onConflict`
  - 503 → advertencia de mantenimiento
  - Red / 500 → error genérico con opción de reintentar
* `useAsyncAction` evita envíos duplicados y provee `loading`.
* Fechas: usa `shared/formatDate` y `shared/toIsoDate` para formateo consistente sin desfase de zona horaria.
