import { ref } from 'vue'

/**
 * Composable para prevenir envíos duplicados.
 * @param {Function} fn - Función async a ejecutar.
 * @returns {{ run: Function, loading: Ref<boolean> }}
 */
export function useAsyncAction(fn) {
  const loading = ref(false)

  async function run(...args) {
    if (loading.value) return
    loading.value = true
    try {
      return await fn(...args)
    } finally {
      loading.value = false
    }
  }

  return { run, loading }
}
