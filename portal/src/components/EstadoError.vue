<script setup>
defineProps({
  texto: { type: String, default: 'No se pudo cargar la información.' },
})
defineEmits(['reintentar'])
</script>

<template>
  <div class="error-carga" role="alert">
    <p>{{ texto }}</p>
    <button type="button" class="btn btn-secondary" @click="$emit('reintentar')">Reintentar</button>
  </div>
</template>

<style scoped>
.error-carga {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 32px 20px;
  text-align: center;
  color: var(--text-muted);
  font-size: 14px;
}
.error-carga p {
  margin: 0;
}
</style>
