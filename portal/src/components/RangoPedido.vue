<script setup>
defineProps({
  rango: { type: Object, required: true },
})
</script>

<template>
  <div class="rango">
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <rect x="3" y="4" width="18" height="18" rx="2" />
      <path d="M16 2v4M8 2v4M3 10h18" />
    </svg>
    <div class="rango__fechas">
      <span>Cubre del</span>
      <strong>{{ rango.desde }}</strong>
      <span>al</span>
      <strong>{{ rango.hasta }}</strong>
    </div>
    <span class="badge">{{ rango.dias }} {{ rango.dias === 1 ? 'día' : 'días' }}</span>
  </div>
</template>
