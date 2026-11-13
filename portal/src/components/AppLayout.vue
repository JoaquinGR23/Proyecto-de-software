<script setup>
import { computed, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { logout } from '../services/auth'
import { useAsyncAction } from '../shared/useAsyncAction'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import logo from '../assets/logo-hiaep.png'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const cuentaAbierta = ref(false)

const rol = computed(() => auth.user?.rol ?? '')
const sector = computed(() => auth.user?.sector?.nombre ?? '')
const nombre = computed(() => (auth.user ? `${auth.user.nombre} ${auth.user.apellido}` : ''))
const iniciales = computed(() =>
  auth.user ? `${auth.user.nombre[0]}${auth.user.apellido[0]}`.toUpperCase() : '',
)

// El menú sale de las rutas que declaran meta.menu y permiten el rol actual
const items = computed(() =>
  router.getRoutes().filter((r) => r.meta?.menu && r.meta.roles?.includes(rol.value)),
)

const { run: ejecutarLogout, loading: cerrandoSesion } = useAsyncAction(async () => {
  await logout()
})

async function salir() {
  cuentaAbierta.value = false
  try {
    await ejecutarLogout()
    useBorradorPedidoStore().limpiar()
    router.push('/login')
  } catch (e) {
    // 401 ya se maneja en apiFetch, otros errores se notifican
    // Se mantiene la sesión cerrada si el logout falla, no se bloquea la UI
  }
}
</script>

<template>
  <a class="skip-link" href="#main-content">Saltar al contenido principal</a>

  <div class="app-shell">
    <aside class="sidebar" aria-label="Barra lateral">
      <div class="sidebar__brand">
        <div class="brand-logo">
          <img :src="logo" alt="" />
        </div>
        <div class="sidebar__brand-text">
          <span class="sidebar__brand-name">Alimentación</span>
          <span class="sidebar__brand-sub">Portal</span>
        </div>
      </div>

      <nav class="sidebar__nav" aria-label="Navegación principal">
        <RouterLink
          v-for="item in items"
          :key="item.name"
          :to="{ name: item.name }"
          class="sidebar__link"
          active-class="is-active"
        >
          <span>{{ item.meta.menu }}</span>
        </RouterLink>
      </nav>
    </aside>

    <div class="main">
      <header class="topbar">
        <div>
          <span class="topbar__title">{{ route.meta.title }}</span>
        </div>

        <div class="topbar__account" @keydown.esc="cuentaAbierta = false">
          <button
            type="button"
            class="topbar__user"
            aria-haspopup="true"
            :aria-expanded="cuentaAbierta"
            @click="cuentaAbierta = !cuentaAbierta"
          >
            <div>
              <span class="topbar__user-name">{{ nombre }}</span>
              <span class="topbar__user-role">
                {{ rol }}<template v-if="sector"> · {{ sector }}</template>
              </span>
            </div>
            <div class="topbar__avatar" aria-hidden="true">{{ iniciales }}</div>
            <svg
              class="topbar__chevron"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
              focusable="false"
            >
              <polyline points="6 9 12 15 18 9" />
            </svg>
          </button>
          <div class="account-dropdown" role="menu" :hidden="!cuentaAbierta">
            <button type="button" class="account-dropdown__item" role="menuitem" @click="salir" :disabled="cerrandoSesion">
              Cerrar sesión
            </button>
          </div>
        </div>
      </header>

      <main id="main-content" class="content" tabindex="-1">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.brand-logo {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.brand-logo img {
  width: 28px;
  height: auto;
}
@media (min-width: 861px) {
  .sidebar {
    padding-top: 0;
  }
  .sidebar__brand {
    height: var(--topbar-height);
    padding-bottom: 0;
  }
}
</style>
