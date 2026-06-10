import { onMounted, onUnmounted } from 'vue'
import { tryOnScopeDispose } from '@vueuse/core'
import { getSocket, onEvent, offEvent, socketStatus, socketError } from '@/shared/socket'

export function useSocket(event: string, handler: (...args: any[]) => void) {
  onMounted(() => {
    getSocket()
    onEvent(event, handler)
  })

  onUnmounted(() => {
    offEvent(event, handler)
  })

  tryOnScopeDispose(() => {
    offEvent(event, handler)
  })
}

export { socketStatus, socketError }
