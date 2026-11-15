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

<style scoped src="@/assets/tecladoNumerico.css"></style>