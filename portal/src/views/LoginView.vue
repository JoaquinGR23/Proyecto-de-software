<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '../services/auth'
import { notifyApiError } from '../shared/notifyApiError'
import { useAsyncAction } from '../shared/useAsyncAction'
import { initialRouteByRole } from '../stores/auth'
import logo from '../assets/logo-hiaep.png'

const router = useRouter()

const email = ref('')
const password = ref('')
const verPassword = ref(false)
const error = ref(null)

const { run: ejecutarLogin, loading: cargando } = useAsyncAction(async () => {
  await login(email.value, password.value)
})

async function ingresar() {
  error.value = null
  try {
    await ejecutarLogin()
    const auth = await import('../stores/auth').then(m => m.useAuthStore())
    const redirect = router.currentRoute.value.query.redirect
    const isValidRedirect = typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
    if (isValidRedirect) {
      router.push(redirect)
    } else {
      const routeName = auth.user?.rol ? initialRouteByRole[auth.user.rol] ?? 'home' : 'home'
      router.push({ name: routeName })
    }
  } catch (e) {
    if (e?.status === 401 || e?.status === 400 || e?.status === 403) {
      error.value = e.message
      return
    }
    notifyApiError(e)
  }
}
</script>

<template>
  <div class="login-shell">
    <div class="login-panel">
      <div class="login-panel__decor login-panel__decor--top" aria-hidden="true"></div>
      <div class="login-panel__decor login-panel__decor--bottom" aria-hidden="true"></div>

      <div class="login-panel__brand">
        <div class="login-logo">
          <img :src="logo" alt="Logo del Hospital Sor María Ludovica" />
        </div>
        <div class="sidebar__brand-text">
          <span class="sidebar__brand-name"> Servicio de Alimentación y Dietética</span>
          <span class="sidebar__brand-sub">Hospital Interzonal de Agudos Especializado en Pediatría "Sor María Ludovica"</span>
        </div>
      </div>

      <div class="login-panel__title">
        <h1>Portal para la Gestión del Servicio de Alimentación</h1>
        <p>Pedidos, autorizaciones y entregas de comidas del hospital, en un solo lugar.</p>
      </div>

      <span class="login-panel__footer"></span>
    </div>

    <div class="login-form-side">
      <form class="login-form" aria-labelledby="login-heading" @submit.prevent="ingresar">
        <div class="login-form__header">
          <h2 id="login-heading">Iniciar sesión</h2>
          <p>Ingresá con tu cuenta institucional para continuar.</p>
        </div>

        <div v-if="error" id="login-error" class="badge badge--danger login-form__alert" role="alert">{{ error }}</div>

        <div class="form-group">
          <label for="email">Email</label>
          <input
            id="email"
            v-model="email"
            type="email"
            placeholder="nombre.apellido@hospital.gob.ar"
            autocomplete="username"
            required
            autofocus
            :aria-describedby="error ? 'login-error' : undefined"
          />
        </div>

        <div class="form-group">
          <label for="password">Contraseña</label>
          <div class="password-container">
            <input
              id="password"
              v-model="password"
              :type="verPassword ? 'text' : 'password'"
              placeholder="••••••••••"
              autocomplete="current-password"
              required
              :aria-describedby="error ? 'login-error' : undefined"
            />
            <button
              type="button"
              class="toggle-password-btn"
              :aria-label="verPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'"
              @click="verPassword = !verPassword"
            >
              <svg
                width="20"
                height="20"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                <circle cx="12" cy="12" r="3" />
              </svg>
            </button>
          </div>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="cargando">
          {{ cargando ? 'Ingresando…' : 'Ingresar' }}
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.login-logo {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-sm);
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.login-logo img {
  width: 44px;
  height: auto;
}
.password-container {
  position: relative;
  display: flex;
  align-items: center;
}
.password-container input {
  width: 100%;
  padding-right: 40px;
}
.toggle-password-btn {
  position: absolute;
  right: 12px;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #666;
}
.toggle-password-btn:hover {
  color: #333;
}
</style>
