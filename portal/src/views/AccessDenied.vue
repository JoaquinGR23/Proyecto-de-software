<script setup>
import { computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import logo from '../assets/logo-hiaep.png'

const auth = useAuthStore()
const rol = computed(() => auth.user?.rol)
</script>

<template>
  <main class="denegado">
    <section class="denegado__card" aria-labelledby="denegado-titulo">
      <img :src="logo" alt="Logo del Hospital Sor María Ludovica" class="denegado__logo" />
      <div class="denegado__icono" aria-hidden="true">
        <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <rect x="4" y="11" width="16" height="10" rx="2" />
          <path d="M8 11V7a4 4 0 0 1 8 0v4" />
        </svg>
      </div>
      <h1 id="denegado-titulo">Acceso denegado</h1>
      <p class="denegado__texto">No tenés permisos para ver esta sección.</p>
      <p v-if="rol" class="denegado__rol">
        Tu perfil actual: <span class="badge badge--accent">{{ rol }}</span>
      </p>
      <div class="denegado__acciones">
        <router-link :to="{ name: 'home' }" class="btn btn-primary">Volver al inicio</router-link>
      </div>
    </section>
  </main>
</template>

<style scoped>
.denegado {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  background: var(--bg-app);
}
.denegado__card {
  width: 100%;
  max-width: 440px;
  box-sizing: border-box;
  padding: 36px 32px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  text-align: center;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}
.denegado__logo { height: 56px; width: auto; margin-bottom: 8px; }
.denegado__icono {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--danger-bg);
  color: var(--danger-fg);
}
h1 { margin: 8px 0 0; font-size: 22px; color: var(--text-primary); }
.denegado__texto { margin: 0; color: var(--text-secondary); font-size: 14.5px; }
.denegado__rol { margin: 0; color: var(--text-muted); font-size: 13px; }
.denegado__acciones { margin-top: 12px; display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
</style>
