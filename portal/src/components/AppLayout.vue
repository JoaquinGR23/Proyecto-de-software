<script setup>
import { computed, ref, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { logout } from '../services/auth'
import { useAsyncAction } from '../shared/useAsyncAction'
import { useBorradorPedidoStore } from '../modules/pedidos/stores/borradorPedido'
import { apiFetch } from '../services/api'
import logo from '../assets/logo-hiaep.png'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const cuentaAbierta = ref(false)

const sidebarAbierta = ref(false)
const sidebarColapsada = ref(false)

const rol = computed(() => auth.user?.rol ?? '')
const sector = computed(() => auth.user?.sector?.nombre ?? '')
const nombre = computed(() => (auth.user ? `${auth.user.nombre} ${auth.user.apellido}` : ''))
const iniciales = computed(() => (auth.user ? `${auth.user.nombre[0]}${auth.user.apellido[0]}`.toUpperCase() : ''))

const items = computed(() => router.getRoutes().filter((r) => r.meta?.menu && r.meta.roles?.includes(rol.value)))

const { run: ejecutarLogout, loading: cerrandoSesion } = useAsyncAction(async () => {
  await logout()
})

const loadingUser = ref(!!auth.token && !auth.user)

async function reintentarUsuario() {
  if (!auth.token) return
  loadingUser.value = true
  try {
    const user = await apiFetch('/auth/me', { handle401: false })
    auth.setSession(auth.token, user)
  } catch (e) {
    const err = e
    if (err?.status === 401 || err?.status === 403) {
      auth.clearSession()
    }
  } finally {
    loadingUser.value = false
  }
}

onMounted(() => {
  if (auth.token && !auth.user) {
    reintentarUsuario()
  }
  if (window.innerWidth < 768) {
    sidebarAbierta.value = false
  }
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

function toggleSidebarColapsada() {
  sidebarColapsada.value = !sidebarColapsada.value
}
function abrirSidebar() {
  sidebarAbierta.value = true
}
function cerrarSidebar() {
  sidebarAbierta.value = false
}

router.afterEach(() => {
  if (window.innerWidth < 768) {
    sidebarAbierta.value = false
  }
})
</script>

<template>
  <div v-if="auth.isAuthenticated && !auth.user && !loadingUser" class="error-state">
    <p>No se pudo cargar el usuario</p>
    <button type="button" @click="reintentarUsuario">Reintentar</button>
  </div>
  <div v-else>
    <a class="skip-link" href="#main-content">Saltar al contenido principal</a>
    <div class="app-shell" :class="{ 'sidebar-collapsed': sidebarColapsada, 'sidebar-open': sidebarAbierta }">
      <div v-if="sidebarAbierta" class="sidebar-overlay" @click="cerrarSidebar" aria-hidden="true"></div>

      <aside class="sidebar" aria-label="Barra lateral" id="sidebar">
        <div class="sidebar__brand">
          <div class="brand-logo"><img :src="logo" alt="" /></div>
          <div class="sidebar__brand-text">
            <span class="sidebar__brand-name">Alimentación</span>
            <span class="sidebar__brand-sub">Portal</span>
          </div>
          <button
            type="button"
            class="sidebar__toggle"
            @click="sidebarAbierta ? cerrarSidebar() : toggleSidebarColapsada()"
            :aria-label="sidebarAbierta ? 'Cerrar menú' : 'Colapsar menú'"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>
        </div>

        <nav class="sidebar__nav" aria-label="Navegación principal">
          <RouterLink
            v-for="item in items"
            :key="item.name"
            :to="{ name: item.name }"
            class="sidebar__link"
            active-class="is-active"
            @click="cerrarSidebar"
          >
            <span>{{ item.meta.menu }}</span>
          </RouterLink>
        </nav>
      </aside>

      <div class="main">
        <header class="topbar">
          <div class="topbar__left">
            <button
              type="button"
              class="topbar__hamburger"
              :class="{ 'is-desktop-visible': sidebarColapsada }"
              @click="sidebarColapsada ? toggleSidebarColapsada() : abrirSidebar()"
              aria-label="Abrir menú"
              aria-controls="sidebar"
            >
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <line x1="3" y1="6" x2="21" y2="6" />
                <line x1="3" y1="12" x2="21" y2="12" />
                <line x1="3" y1="18" x2="21" y2="18" />
              </svg>
            </button>
            <span class="topbar__title">{{ route.meta.title }}</span>
          </div>

          <div class="topbar__account" @keydown.esc="cuentaAbierta = false">
            <button
              type="button"
              class="topbar__user"
              aria-haspopup="true"
              :aria-expanded="cuentaAbierta"
              @click="cuentaAbierta = !cuentaAbierta"
              aria-controls="account-dropdown"
            >
              <div>
                <span class="topbar__user-name">{{ nombre }}</span>
                <span class="topbar__user-role">{{ rol }}<template v-if="sector"> · {{ sector }}</template></span>
              </div>
              <div class="topbar__avatar" aria-hidden="true">{{ iniciales }}</div>
              <svg class="topbar__chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
            <div id="account-dropdown" class="account-dropdown" role="menu" :hidden="!cuentaAbierta">
              <button type="button" class="account-dropdown__item" role="menuitem" @click="salir" :disabled="cerrandoSesion">
                Cerrar sesión
              </button>
            </div>
          </div>
        </header>

        <main id="main-content" class="content" tabindex="-1">
          <RouterView :key="route.fullPath" />
        </main>
      </div>
    </div>
  </div>
</template>

<style scoped>
.brand-logo { width: 36px; height: 36px; border-radius: var(--radius-sm); background: #fff; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.brand-logo img { width: 28px; height: auto; }
.sidebar__brand { display: flex; align-items: center; justify-content: space-between; }
.sidebar__toggle { background: transparent; border: none; cursor: pointer; color: var(--navy-text-muted); font-size: 20px; min-width: 44px; min-height: 44px; display: flex; align-items: center; justify-content: center; padding: 4px; margin-left: auto; }
.sidebar__toggle:hover { color: var(--navy-text); }
.topbar__left { display: flex; align-items: center; gap: 12px; }

@media (max-width: 767px) {
  .topbar__hamburger { display: flex; align-items: center; justify-content: center; background: transparent; border: none; padding: 8px; color: var(--text-primary); }
  .topbar__hamburger:hover { background: var(--neutral-bg); border-radius: var(--radius-sm); }
  .sidebar { position: fixed; top: 0; left: 0; height: 100dvh; width: 280px; max-width: 85vw; z-index: 50; transform: translateX(-100%); transition: transform 0.25s ease; box-shadow: 4px 0 24px rgba(0, 0, 0, 0.15); display: flex; flex-direction: column; }
  .app-shell.sidebar-open .sidebar { transform: translateX(0); }
  .sidebar-overlay { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.4); z-index: 40; opacity: 0; visibility: hidden; transition: opacity 0.25s ease, visibility 0.25s ease; }
  .app-shell.sidebar-open .sidebar-overlay { opacity: 1; visibility: visible; }
  .sidebar__brand { padding: 16px 24px; border-bottom: 1px solid var(--navy-border); display: flex; align-items: center; justify-content: space-between; }
  .sidebar__nav { padding: 12px 0; display: flex; flex-direction: column; justify-content: flex-start; }
  .sidebar__link { padding: 14px 24px; }
}

@media (min-width: 768px) {
  .topbar__hamburger { display: none; }
  .topbar__hamburger.is-desktop-visible {
    display: flex;
    align-items: center;
    justify-content: center;
    background: transparent;
    border: 1px solid var(--border-input);
    border-radius: var(--radius-sm);
    color: var(--text-primary);
    cursor: pointer;
  }
  .topbar__hamburger.is-desktop-visible:hover { background: var(--neutral-bg); }
  .sidebar { width: var(--sidebar-width); transition: width 0.2s ease, padding 0.2s ease; overflow: hidden; }
  .app-shell.sidebar-collapsed .sidebar { width: 0; padding: 0; }
}

.sidebar__link { min-height: 44px; display: flex; align-items: center; }
.account-dropdown__item { min-height: 44px; display: flex; align-items: center; }
.topbar__hamburger { min-width: 44px; min-height: 44px; }
.skip-link { position: absolute; left: -9999px; top: 0; z-index: 100; background: var(--accent); color: #fff; padding: 10px 16px; border-radius: 0 0 var(--radius-sm) 0; font-size: 13.5px; font-weight: 600; }
.skip-link:focus { left: 0; }
a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible, .sidebar__link:focus-visible, .pagination__page:focus-visible, .account-dropdown__item:focus-visible, .topbar__hamburger:focus-visible, .sidebar__toggle:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100vh;
  gap: 1rem;
  text-align: center;
}
.error-state button {
  min-height: 44px;
  padding: 0.75rem 1.25rem;
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #fff;
  border: none;
  cursor: pointer;
}
</style>