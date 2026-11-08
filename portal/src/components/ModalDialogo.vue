<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  abierto: { type: Boolean, required: true },
  titulo: { type: String, default: '' },
  ancho: { type: Boolean, default: false },
})
const emit = defineEmits(['cerrar'])

const dialogo = ref(null)

watch(
  () => props.abierto,
  (abierto) => {
    if (abierto && !dialogo.value.open) dialogo.value.showModal()
    if (!abierto && dialogo.value.open) dialogo.value.close()
  },
)
</script>

<template>
  <dialog ref="dialogo" class="modal" :class="{ 'modal--ancho': ancho }" @close="emit('cerrar')" @click.self="emit('cerrar')">
    <header class="modal__encabezado">
      <h2><slot name="titulo">{{ titulo }}</slot></h2>
      <button type="button" class="modal__cerrar" aria-label="Cerrar" @click="emit('cerrar')">
        &times;
      </button>
    </header>
    <div class="modal__cuerpo">
      <slot />
    </div>
  </dialog>
</template>
