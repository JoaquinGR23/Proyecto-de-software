<script setup>
import { computed } from 'vue'

const props = defineProps({
  // Días del rango, como los devuelve diasDelRango
  dias: { type: Array, required: true },
  // Fechas ISO que no se piden
  excluidas: { type: Array, default: () => [] },
  // Fechas ISO que ya tienen un pedido
  ocupadas: { type: Set, default: () => new Set() },
  // Con editable cada día es un botón; sin editable solo se muestra
  editable: { type: Boolean, default: false },
})
defineEmits(['alternar'])

const SEMANA = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']

// Un calendario por mes; los huecos hacen que el primer día caiga en su día de la semana (lunes primero)
const meses = computed(() => {
  const porMes = new Map()
  props.dias.forEach((d) => porMes.set(d.mesAnio, [...(porMes.get(d.mesAnio) ?? []), d]))
  return [...porMes].map(([titulo, lista]) => ({ titulo, huecos: (lista[0].semana + 6) % 7, dias: lista }))
})

const fuera = (iso) => props.excluidas.includes(iso)
const clases = (iso) => ({ 'cal__dia--fuera': fuera(iso), 'cal__dia--ocupado': props.ocupadas.has(iso) })
</script>

<template>
  <div class="cal__meses">
    <div v-for="m in meses" :key="m.titulo" class="cal">
      <p class="cal__titulo">{{ m.titulo }}</p>
      <div class="cal__grilla">
        <span v-for="s in SEMANA" :key="s" class="cal__cab" aria-hidden="true">{{ s }}</span>
        <span v-for="n in m.huecos" :key="`h${n}`"></span>
        <template v-for="d in m.dias" :key="d.iso">
          <button
            v-if="editable"
            type="button"
            class="cal__dia"
            :class="clases(d.iso)"
            :aria-pressed="!fuera(d.iso)"
            :aria-label="`${d.nombre}${ocupadas.has(d.iso) ? ', ya tiene pedido' : ''}`"
            @click="$emit('alternar', d.iso)"
          >
            {{ d.dia }}
          </button>
          <span v-else class="cal__dia cal__dia--lectura" :class="clases(d.iso)">
            <span aria-hidden="true">{{ d.dia }}</span>
            <span class="sr-only">{{ d.nombre }}, {{ fuera(d.iso) ? 'no se pide' : 'se pide' }}</span>
          </span>
        </template>
      </div>
    </div>
  </div>
</template>
