import { useEffect, useRef } from 'react'

export default function useWebSocket({ token, onEvent }) {
  const handlerRef = useRef(onEvent)

  useEffect(() => {
    handlerRef.current = onEvent
  }, [onEvent])

  useEffect(() => {
    if (!token || typeof window === 'undefined') return undefined

    const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
    let socket = null
    let retryTimer = null
    let pingTimer = null
    let closed = false
    let attempt = 0

    function cleanupSocket() {
      if (pingTimer) {
        window.clearInterval(pingTimer)
        pingTimer = null
      }
      if (socket) {
        socket.onopen = null
        socket.onmessage = null
        socket.onclose = null
        socket.onerror = null
      }
    }

    function connect() {
      if (closed) return
      socket = new WebSocket(`${scheme}://${window.location.host}/ws`)

      socket.onopen = () => {
        attempt = 0
        socket.send(JSON.stringify({ token }))
        pingTimer = window.setInterval(() => {
          if (socket?.readyState === WebSocket.OPEN) socket.send('ping')
        }, 25_000)
      }

      socket.onmessage = (event) => {
        let payload
        try {
          payload = JSON.parse(event.data)
        } catch {
          return
        }
        if (!payload || payload.type === 'ready' || payload.type === 'pong') return
        handlerRef.current?.(payload)
      }

      socket.onclose = () => {
        cleanupSocket()
        if (closed) return
        attempt += 1
        const delay = Math.min(15_000, 800 * 2 ** Math.min(attempt, 4))
        retryTimer = window.setTimeout(connect, delay)
      }

      socket.onerror = () => {
        socket?.close()
      }
    }

    connect()

    return () => {
      closed = true
      if (retryTimer) window.clearTimeout(retryTimer)
      cleanupSocket()
      socket?.close()
    }
  }, [token])
}
