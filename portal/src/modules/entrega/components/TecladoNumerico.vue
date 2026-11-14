<script setup>
const props = defineProps({
  modelValue: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'buscar'])

function agregarDigito(digito) {
  if (props.disabled) return
  if (props.modelValue.length >= 8) return
  emit('update:modelValue', props.modelValue + digito)
}

function borrarUltimo() {
  if (props.disabled) return
  emit('update:modelValue', props.modelValue.slice(0, -1))
}

function limpiar() {
  if (props.disabled) return
  emit('update:modelValue', '')
}
</script>

<template>
  <div class="teclado-kiosco">
    <div class="teclado-grid">
      <button
        v-for="n in ['1', '2', '3', '4', '5', '6', '7', '8', '9']"
        :key="n"
        type="button"
        class="btn-tecla"
        :disabled="disabled"
        @click="agregarDigito(n)"
      >
        {{ n }}
      </button>
      <button type="button" class="btn-tecla btn-secundario" :disabled="disabled" @click="limpiar">
        Limpiar
      </button>
      <button type="button" class="btn-tecla" :disabled="disabled" @click="agregarDigito('0')">
        0
      </button>
      <button type="button" class="btn-tecla btn-secundario" :disabled="disabled" @click="borrarUltimo">
        ⌫
      </button>
    </div>
    <button
      type="button"
      class="btn-buscar-dni"
      :disabled="disabled || modelValue.length < 7"
      @click="emit('buscar')"
    >
      Buscar DNI ({{ modelValue || '—' }})
    </button>
  </div>
</template>

<style scoped>
.teclado-kiosco {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 340px;
}
.teclado-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}
.btn-tecla {
  height: 58px;
  font-size: 1.4rem;
  font-weight: 600;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  background: #ffffff;
  color: #1e293b;
  cursor: pointer;
  user-select: none;
}
.btn-tecla:active:not(:disabled) {
  background: #e2e8f0;
}
.btn-secundario {
  font-size: 1rem;
  background: #f1f5f9;
}
.btn-buscar-dni {
  height: 52px;
  font-size: 1.1rem;
  font-weight: 600;
  border: none;
  border-radius: 10px;
  background: #0f766e;
  color: white;
  cursor: pointer;
}
.btn-buscar-dni:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}
</style>
