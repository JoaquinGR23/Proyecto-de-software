<script setup>
defineProps({
  texto: { type: String, default: 'Cargando…' },
})
</script>

<template>
  <div class="carga" role="status">
    <span class="carga__giro" aria-hidden="true"></span>
    <span>{{ texto }}</span>
  </div>
</template>

<style scoped>
.carga {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 24px;
  color: var(--text-muted);
  font-size: 14px;
}
.carga__giro {
  width: 18px;
  height: 18px;
  border: 2px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: giro 0.8s linear infinite;
}
@keyframes giro {
  to {
    transform: rotate(360deg);
  }
}
</style>
