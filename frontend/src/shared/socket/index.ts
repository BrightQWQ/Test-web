import { io, Socket } from 'socket.io-client'

let socket: Socket | null = null

export function getSocket(): Socket {
  if (!socket) {
    const url = import.meta.env.VITE_SOCKET_URL || ''
    socket = io(url, {
      transports: ['websocket', 'polling'],
      autoConnect: true,
    })
  }
  return socket
}

export function disconnectSocket() {
  if (socket) {
    socket.disconnect()
    socket = null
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
