<script setup>
import { computed } from 'vue'
import { useConfigStore } from '../stores/config'
import { apiFetch } from '../services/api'
const config = useConfigStore()
const mensaje = computed(() => config.mensaje_mantenimiento || 'El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde.')

async function reintentar() {
  try {
    const cfg = await apiFetch('/configuration', { token: null, handle401: false })
    config.set(cfg)
    if (!cfg?.sitio_deshabilitado) {
      config.mantenimientoActiva = false
    }
  } catch {}
}
</script>

<template>
  <div class="mantenimiento-overlay">
    <main class="mantenimiento-box" role="dialog" aria-modal="true" aria-labelledby="mantenimiento-titulo">
      <h1 id="mantenimiento-titulo">Mantenimiento</h1>
      <p class="mensaje">{{ mensaje }}</p>
      <button class="btn btn-primary" @click="reintentar">Reintentar</button>
    </main>
  </div>
</template>

<style scoped>
.mantenimiento-overlay {
  position: fixed;
  inset: 0;
  background: rgba(255,255,255,0.95);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}
.mantenimiento-box {
  max-width: 600px;
  padding: 2rem;
  text-align: center;
}
.mensaje {
  white-space: pre-line;
}
</style>
