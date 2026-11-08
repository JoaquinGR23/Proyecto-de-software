<script setup>
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
</script>

<template>
  <div class="card" style="padding: 24px">
    <h2>Hola, {{ auth.user?.nombre }}</h2>
    <p>Elegí una opción del menú para comenzar.</p>
  </div>
</template>
