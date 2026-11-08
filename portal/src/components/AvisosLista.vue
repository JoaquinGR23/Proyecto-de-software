<script setup>
import { useAvisosStore } from '../stores/avisos'

const store = useAvisosStore()

const clases = {
  info: 'badge--accent',
  exito: 'badge--success',
  advertencia: 'badge--amber',
  error: 'badge--danger',
}
</script>

<template>
  <div class="avisos" aria-live="polite">
    <div
      v-for="a in store.avisos"
      :key="a.id"
      class="badge aviso"
      :class="clases[a.tipo]"
      :role="a.tipo === 'error' ? 'alert' : 'status'"
    >
      <span>{{ a.texto }}</span>
      <button type="button" class="aviso__cerrar" aria-label="Cerrar aviso" @click="store.quitar(a.id)">
        ×
      </button>
    </div>
  </div>
</template>

<style scoped>
.avisos {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.aviso {
  justify-content: space-between;
  gap: 12px;
  padding: 8px 14px;
  border-radius: var(--radius-sm);
}
.aviso__cerrar {
  background: none;
  border: none;
  color: inherit;
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
}
</style>
