<script setup>
defineProps({
  etiqueta: { type: String, required: true },
  peligro: { type: Boolean, default: false },
})
</script>

<template>
  <button
    type="button"
    class="btn-icono"
    :class="{ 'btn-icono--peligro': peligro }"
    :aria-label="etiqueta"
    :title="etiqueta"
  >
    <slot />
  </button>
</template>

<style scoped>
.btn-icono {
  display: inline-flex;
  padding: 6px;
  border: 0;
  border-radius: 6px;
  background: none;
  color: var(--text-secondary);
  cursor: pointer;
}
.btn-icono:hover {
  background: var(--neutral-bg);
  color: var(--text-primary);
}
.btn-icono--peligro:hover {
  background: var(--danger-bg);
  color: var(--danger-fg);
}
</style>
