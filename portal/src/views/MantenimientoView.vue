<script setup>
import { computed } from 'vue'
import { useConfigStore } from '../stores/config'
const config = useConfigStore()
const mensaje = computed(() => config.mensaje_mantenimiento || 'El sitio se encuentra en mantenimiento. Por favor, vuelva más tarde.')
</script>

<template>
  <div class="mantenimiento-overlay">
    <div class="mantenimiento-box">
      <h1>Mantenimiento</h1>
      <p class="mensaje">{{ mensaje }}</p>
    </div>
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
