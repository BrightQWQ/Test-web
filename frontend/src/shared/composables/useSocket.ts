import { onMounted, onUnmounted } from 'vue'
import { getSocket, onEvent, offEvent } from '@/shared/socket'

export function useSocket(event: string, handler: (...args: any[]) => void) {
  onMounted(() => {
    getSocket()
    onEvent(event, handler)
  })

  onUnmounted(() => {
    offEvent(event, handler)
  })
}
