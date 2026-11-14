<script setup>
import { computed, ref, watch } from 'vue'
import EstadoCarga from '@/components/EstadoCarga.vue'
import EstadoVacio from '@/components/EstadoVacio.vue'
import PaginacionTabla from '@/components/PaginacionTabla.vue'

const props = defineProps({
  titulo: { type: String, required: true },
  personas: { type: Array, required: true },
  comidas: { type: Array, required: true },
  porPagina: { type: Number, default: 10 },
  cargando: { type: Boolean, default: false },
  textoVacio: { type: String, default: 'No hay personas para mostrar.' },
})

// ids tildados por comida: { almuerzo: [1, 5], ... } (se comparte con la pantalla)
const seleccion = defineModel({ required: true })

const busqueda = ref('')
const pagina = ref(1)
watch(busqueda, () => {
  pagina.value = 1
})

const normalizar = (s) =>
  String(s ?? '')
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()

// Busca en nombre, apellido, DNI y menú; cada palabra escrita tiene que coincidir con algo
const filtradas = computed(() => {
  const palabras = normalizar(busqueda.value).split(/\s+/).filter(Boolean)
  if (!palabras.length) return props.personas
  return props.personas.filter((p) => {
    const texto = normalizar(`${p.apellido} ${p.nombre} ${p.dni} ${p.tipo_menu}`)
    return palabras.every((palabra) => texto.includes(palabra))
  })
})

const totalPaginas = computed(() => Math.max(1, Math.ceil(filtradas.value.length / props.porPagina)))
const visibles = computed(() =>
  filtradas.value.slice((pagina.value - 1) * props.porPagina, pagina.value * props.porPagina),
)

// Las personas inactivas (solo al editar un pedido) quedan bloqueadas: tampoco entran en "marcar todos"
const activas = computed(() => filtradas.value.filter((p) => p.activo !== false))

const todosMarcados = (c) =>
  activas.value.length > 0 && activas.value.every((p) => seleccion.value[c].includes(p.id))

// Marca o desmarca todo lo que muestra la búsqueda actual, en todas las páginas
function marcarTodos(c) {
  const ids = activas.value.map((p) => p.id)
  seleccion.value[c] = todosMarcados(c)
    ? seleccion.value[c].filter((i) => !ids.includes(i))
    : [...seleccion.value[c], ...ids.filter((i) => !seleccion.value[c].includes(i))]
}
</script>

<template>
  <section class="card">
    <header class="encabezado">
      <h2>{{ titulo }}</h2>
      <input
        v-model="busqueda"
        type="search"
        class="buscador"
        placeholder="Buscar por nombre, DNI o menú…"
        :aria-label="`Buscar en ${titulo}`"
      />
    </header>

    <EstadoCarga v-if="cargando" texto="Cargando…" />
    <EstadoVacio v-else-if="personas.length === 0">{{ textoVacio }}</EstadoVacio>
    <EstadoVacio v-else-if="filtradas.length === 0">Ninguna persona coincide con la búsqueda.</EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table class="tabla-compacta">
          <thead>
            <tr>
              <th scope="col">Nombre y apellido</th>
              <th scope="col">Menú</th>
              <th v-for="c in comidas" :key="c" scope="col" class="num">
                <label class="marcar-todos">
                  <input
                    type="checkbox"
                    :checked="todosMarcados(c)"
                    title="Marca o desmarca a todos los que muestra la búsqueda, en todas las páginas"
                    @change="marcarTodos(c)"
                  />
                  {{ c }}
                </label>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in visibles" :key="p.id" :class="{ 'fila-inactiva': p.activo === false }">
              <td>
                {{ p.apellido }}, {{ p.nombre }}
                <span v-if="p.activo === false" class="badge badge--neutral">Inactivo</span>
              </td>
              <td class="is-muted">{{ p.tipo_menu ?? '—' }}</td>
              <td v-for="c in comidas" :key="c" class="num">
                <input
                  v-model="seleccion[c]"
                  type="checkbox"
                  :value="p.id"
                  :disabled="p.activo === false"
                  :aria-label="`${c}: ${p.apellido}, ${p.nombre}`"
                />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginacionTabla :pagina="pagina" :total-paginas="totalPaginas" @cambiar="pagina = $event" />
    </template>
  </section>
</template>
