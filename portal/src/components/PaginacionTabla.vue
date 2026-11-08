<script setup>
defineProps({
  pagina: { type: Number, required: true },
  totalPaginas: { type: Number, required: true },
})
defineEmits(['cambiar'])
</script>

<template>
  <nav class="pagination" aria-label="Navegación de páginas">
    <div>
      Página <strong>{{ pagina }}</strong> de <strong>{{ totalPaginas }}</strong>
    </div>
    <div class="pagination__pages">
      <button
        type="button"
        class="pagination__page"
        :disabled="pagina <= 1"
        aria-label="Página anterior"
        @click="$emit('cambiar', pagina - 1)"
      >
        &laquo;
      </button>
      <button
        v-for="n in totalPaginas"
        :key="n"
        type="button"
        class="pagination__page"
        :class="{ 'is-active': n === pagina }"
        :aria-current="n === pagina ? 'page' : undefined"
        @click="$emit('cambiar', n)"
      >
        {{ n }}
      </button>
      <button
        type="button"
        class="pagination__page"
        :disabled="pagina >= totalPaginas"
        aria-label="Página siguiente"
        @click="$emit('cambiar', pagina + 1)"
      >
        &raquo;
      </button>
    </div>
  </nav>
</template>

<style scoped>
button.pagination__page {
  background: #fff;
  cursor: pointer;
}
button.pagination__page.is-active {
  background: var(--accent);
}
button.pagination__page:disabled {
  color: var(--text-disabled);
  cursor: default;
}
</style>
