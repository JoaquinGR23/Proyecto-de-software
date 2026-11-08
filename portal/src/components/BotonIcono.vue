<script setup>
defineProps({
  etiqueta: { type: String, required: true },
  peligro: { type: Boolean, default: false },
  deshabilitado: { type: Boolean, default: false },
})
</script>

<template>
  <button
    type="button"
    class="btn-icono"
    :class="{ 'btn-icono--peligro': peligro }"
    :disabled="deshabilitado"
    :aria-label="etiqueta"
    :title="etiqueta"
  >
    <slot />
  </button>
</template>
