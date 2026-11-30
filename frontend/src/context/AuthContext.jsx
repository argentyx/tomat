import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react'
import { api, setUnauthorizedHandler } from '../api/client.js'
import { useToast } from './ToastContext.jsx'

const TOKEN_KEY = 'focus.token'
const LEGACY_TOKEN_KEY = 'focus-token'

const AuthContext = createContext(null)

function readStoredToken() {
  if (typeof window === 'undefined') return null
  const stored = window.localStorage.getItem(TOKEN_KEY)
  if (stored) return stored
  const legacy = window.localStorage.getItem(LEGACY_TOKEN_KEY)
  if (legacy) {
    window.localStorage.setItem(TOKEN_KEY, legacy)
    window.localStorage.removeItem(LEGACY_TOKEN_KEY)
    return legacy
  }
  return null
}

export function AuthProvider({ children }) {
  const toast = useToast()
  const [token, setToken] = useState(readStoredToken)
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState(token ? 'loading' : 'anonymous')
  const [bootError, setBootError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const clearSession = useCallback(
    ({ notify = false } = {}) => {
      if (typeof window !== 'undefined') {
        window.localStorage.removeItem(TOKEN_KEY)
        window.localStorage.removeItem(LEGACY_TOKEN_KEY)
      }
      setToken(null)
      setUser(null)
      setStatus('anonymous')
      setBootError('')
      if (notify) {
        toast.push({
          tone: 'error',
          title: 'Сессия истекла',
          text: 'Войдите снова, чтобы продолжить.',
        })
      }
    },
    [toast]
  )

  useEffect(
    () =>
      setUnauthorizedHandler(() => {
        clearSession({ notify: true })
      }),
    [clearSession]
  )

  useEffect(() => {
    if (!token) {
      setUser(null)
      setStatus('anonymous')
      return undefined
    }
    let cancelled = false
    setStatus('loading')
    setBootError('')
    api('/auth/me', { token, skipAuthHandler: true })
      .then((profile) => {
        if (cancelled) return
        setUser(profile)
        setStatus('authenticated')
      })
      .catch((error) => {
        if (cancelled) return
        if (error.status === 401) {
          clearSession({ notify: true })
        } else {
          setBootError(error.message)
          setStatus('error')
        }
      })
    return () => {
      cancelled = true
    }
  }, [token, attempt, clearSession])

  const persistSession = useCallback((data) => {
    window.localStorage.setItem(TOKEN_KEY, data.access_token)
    window.localStorage.removeItem(LEGACY_TOKEN_KEY)
    setToken(data.access_token)
    setUser(data.user)
    setStatus('authenticated')
    setBootError('')
    return data.user
  }, [])

  const login = useCallback(
    async (email, password) => {
      const data = await api('/auth/login', {
        method: 'POST',
        body: { email, password },
      })
      return persistSession(data)
    },
    [persistSession]
  )

  const register = useCallback(
    async ({ displayName, email, password }) => {
      const data = await api('/auth/register', {
        method: 'POST',
        body: { display_name: displayName, email, password },
      })
      return persistSession(data)
    },
    [persistSession]
  )

  const updateProfile = useCallback(
    async (displayName) => {
      const profile = await api('/auth/me', {
        method: 'PATCH',
        token,
        body: { display_name: displayName },
      })
      setUser(profile)
      return profile
    },
    [token]
  )

  const changePassword = useCallback(
    async ({ currentPassword, newPassword }) => {
      const data = await api('/auth/password', {
        method: 'POST',
        token,
        body: {
          current_password: currentPassword,
          new_password: newPassword,
        },
      })
      persistSession(data)
      return data.user
    },
    [token, persistSession]
  )

  const deleteAccount = useCallback(
    async (password) => {
      await api('/auth/account', {
        method: 'DELETE',
        token,
        body: { password },
      })
      clearSession()
    },
    [token, clearSession]
  )

  const retry = useCallback(() => setAttempt((value) => value + 1), [])

  const value = useMemo(
    () => ({
      token,
      user,
      status,
      bootError,
      login,
      register,
      logout: () => clearSession(),
      updateProfile,
      changePassword,
      deleteAccount,
      retry,
      isAuthenticated: status === 'authenticated',
    }),
    [
      token,
      user,
      status,
      bootError,
      login,
      register,
      clearSession,
      updateProfile,
      changePassword,
      deleteAccount,
      retry,
    ]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
