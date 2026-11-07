<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '../services/auth'

const router = useRouter()

const email = ref('')
const password = ref('')
const cargando = ref(false)
const error = ref(null)

async function ingresar() {
  cargando.value = true
  error.value = null
  try {
    await login(email.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.message
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <main class="login">
    <h1>Iniciar sesión</h1>

    <div class="campo">
      <label for="email">Correo electrónico</label>
      <input id="email" v-model="email" type="email" autocomplete="username" />
    </div>

    <div class="campo">
      <label for="password">Contraseña</label>
      <input
        id="password"
        v-model="password"
        type="password"
        autocomplete="current-password"
        @keyup.enter="ingresar"
      />
    </div>

    <button type="button" :disabled="cargando" @click="ingresar">
      {{ cargando ? 'Ingresando…' : 'Ingresar' }}
    </button>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </main>
</template>

<style scoped>
.login {
  max-width: 24rem;
  margin: 2rem auto;
  padding: 1rem;
  font-family: system-ui, sans-serif;
}
.campo { display: flex; flex-direction: column; gap: 0.25rem; margin-bottom: 1rem; }
input { min-height: 44px; padding: 0 0.75rem; font-size: 1rem; }
button { min-height: 44px; padding: 0 1rem; font-size: 1rem; cursor: pointer; }
.error { color: #b00020; font-weight: 600; }
</style>