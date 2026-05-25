import { ref } from 'vue'

export interface ToastItem {
  id: number
  message: string
  type: 'success' | 'info' | 'warning'
}

let idCounter = 0
const toasts = ref<ToastItem[]>([])

export function useToast() {
  function pushToast(message: string, type: ToastItem['type'] = 'info') {
    const id = ++idCounter
    toasts.value.push({ id, message, type })
    setTimeout(() => {
      removeToast(id)
    }, 4000)
  }

  function removeToast(id: number) {
    const idx = toasts.value.findIndex((t) => t.id === id)
    if (idx !== -1) {
      toasts.value.splice(idx, 1)
    }
  }

  return { toasts, pushToast, removeToast }
}
