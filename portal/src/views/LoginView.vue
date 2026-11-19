<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { login, loginConGoogle } from '../services/auth'
import { notifyApiError } from '../shared/notifyApiError'
import { useAsyncAction } from '../shared/useAsyncAction'
import { initialRouteByRole } from '../stores/auth'
import logo from '../assets/logo-hiaep.png'
import { GoogleLogin } from 'vue3-google-login'

const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID

const router = useRouter()

const googleButtonConfig = ref({
  size: 'large',
  theme: 'outline',
  shape: 'rectangular',
  logo_alignment: 'left',
  width: '360'
})

function updateGoogleButtonWidth() {
  const width = typeof window !== 'undefined' && window.innerWidth < 480 ? '300' : '360'
  googleButtonConfig.value.width = width
}

onMounted(() => {
  updateGoogleButtonWidth()
  window.addEventListener('resize', updateGoogleButtonWidth)
})
onUnmounted(() => {
  window.removeEventListener('resize', updateGoogleButtonWidth)
})

const email = ref('')
const password = ref('')
const verPassword = ref(false)
const error = ref(null)
const emailError = ref('')
const passwordError = ref('')

const { run: ejecutarLogin, loading: cargando } = useAsyncAction(async () => {
  await login(email.value, password.value)
})

function validarCampos() {
  emailError.value = ''
  passwordError.value = ''
  let valido = true
  if (!email.value) {
    emailError.value = 'El email es obligatorio'
    valido = false
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
    emailError.value = 'Formato de email inválido'
    valido = false
  }
  if (!password.value) {
    passwordError.value = 'La contraseña es obligatoria'
    valido = false
  }
  return valido
}

async function ingresar() {
  error.value = null
  if (!validarCampos()) return
  try {
    await ejecutarLogin()
    await irAlDestinoAsync()
  } catch (e) {
    manejarErrorLogin(e, { onRetry: () => ejecutarLogin() })
  }
}

async function irAlDestinoAsync() {
  const { useAuthStore } = await import('../stores/auth')
  const auth = useAuthStore()
  const redirect = router.currentRoute.value.query.redirect
  const isValidRedirect = typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
  if (isValidRedirect) {
    router.push(redirect)
  } else {
    const routeName = auth.user?.rol ? initialRouteByRole[auth.user.rol] ?? 'home' : 'home'
    router.push({ name: routeName })
  }
}

function manejarErrorLogin(e, opciones = {}) {
  const status = e?.status
  if (status === 400 || status === 401 || status === 403) {
    error.value = e.message
    return
  }
  if (status === 503) {
    return
  }
  notifyApiError(e, opciones)
}

async function handleGoogleLogin(response) {
  if (cargando.value) return
  error.value = null
  const credential = response?.credential
  if (!credential) return
  try {
    await loginConGoogle(credential)
    await irAlDestinoAsync()
  } catch (e) {
    manejarErrorLogin(e)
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

    <div class="login-form-side" :style="{ pointerEvents: cargando ? 'none' : 'auto', opacity: cargando ? 0.6 : 1 }">
      <div class="login-content">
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
            :aria-describedby="emailError ? 'email-error' : (error ? 'login-error' : undefined)"
            aria-invalid="!!emailError"
          />
          <div v-if="emailError" id="email-error" class="form-error" role="alert">{{ emailError }}</div>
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
              :aria-describedby="passwordError ? 'password-error' : (error ? 'login-error' : undefined)"
              aria-invalid="!!passwordError"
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
          <div v-if="passwordError" id="password-error" class="form-error" role="alert">{{ passwordError }}</div>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="cargando">
          {{ cargando ? 'Ingresando…' : 'Ingresar' }}
        </button>
      </form>

      <div v-if="clientId" class="login-google">
        <div class="login-google__divider">o</div>
        <GoogleLogin :client-id="clientId" :callback="handleGoogleLogin" :button-config="googleButtonConfig" />
      </div>
      </div>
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
.login-google {
  margin-top: 1.25rem;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}
.login-google__divider {
  font-size: 0.875rem;
  color: #777;
}
.login-content {
  width: 100%;
  max-width: 360px;
  display: flex;
  flex-direction: column;
}
</style>
