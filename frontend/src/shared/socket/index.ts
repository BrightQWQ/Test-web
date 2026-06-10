import { io, Socket } from 'socket.io-client'
import { readonly, ref } from 'vue'

type SocketStatus = 'connecting' | 'connected' | 'disconnected' | 'error'

let socket: Socket | null = null
const status = ref<SocketStatus>('disconnected')
const error = ref<string | null>(null)

export function getSocket(): Socket {
  if (!socket) {
    const url = import.meta.env.VITE_SOCKET_URL || ''
    socket = io(url, {
      transports: ['websocket', 'polling'],
      autoConnect: true,
      reconnection: true,
      reconnectionAttempts: Infinity,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      randomizationFactor: 0.5,
      timeout: 20000,
    })

    socket.on('connect', () => {
      status.value = 'connected'
      error.value = null
    })

    socket.on('connect_error', (err) => {
      status.value = 'error'
      error.value = err.message
    })

    socket.on('disconnect', (reason) => {
      status.value = 'disconnected'
      if (reason === 'io server disconnect') {
        socket?.connect()
      }
    })

    socket.on('reconnect', () => {
      status.value = 'connected'
      error.value = null
    })

    socket.on('reconnect_attempt', () => {
      status.value = 'connecting'
    })

    socket.on('reconnect_error', (err) => {
      status.value = 'error'
      error.value = err.message
    })
  }
  return socket
}

export function disconnectSocket() {
  if (socket) {
    socket.removeAllListeners()
    socket.disconnect()
    socket = null
    status.value = 'disconnected'
    error.value = null
  }
}

export function onEvent(event: string, handler: (...args: any[]) => void) {
  getSocket().on(event, handler)
}

export function offEvent(event: string, handler?: (...args: any[]) => void) {
  if (handler) {
    getSocket().off(event, handler)
  } else {
    getSocket().off(event)
  }
}

export function isSocketConnected(): boolean {
  return getSocket().connected
}

export const socketStatus = readonly(status)
export const socketError = readonly(error)
