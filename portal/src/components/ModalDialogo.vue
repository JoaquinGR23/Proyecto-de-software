<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  abierto: { type: Boolean, required: true },
  titulo: { type: String, required: true },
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
  <dialog ref="dialogo" class="modal" @close="emit('cerrar')" @click.self="emit('cerrar')">
    <header class="modal__encabezado">
      <h2>{{ titulo }}</h2>
      <button type="button" class="modal__cerrar" aria-label="Cerrar" @click="emit('cerrar')">
        &times;
      </button>
    </header>
    <div class="modal__cuerpo">
      <slot />
    </div>
  </dialog>
</template>

<style scoped>
.modal {
  width: min(480px, calc(100vw - 32px));
  padding: 0;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: #fff;
  color: var(--text-primary);
}
.modal::backdrop {
  background: rgba(0, 0, 0, 0.4);
}
.modal__encabezado {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}
.modal__encabezado h2 {
  font-size: 16px;
}
.modal__cerrar {
  border: 0;
  background: none;
  font-size: 24px;
  line-height: 1;
  color: var(--text-secondary);
  cursor: pointer;
}
.modal__cuerpo {
  padding: 20px;
}
</style>
