import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User } from '@/types'
import { authApi } from '@/api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const isAuthenticated = computed(() => !!user.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isTester = computed(() => user.value?.role === 'tester')
  const isViewer = computed(() => user.value?.role === 'viewer')

  async function fetchUser() {
    try {
      const { data } = await authApi.me()
      user.value = data
    } catch {
      logout()
    }
  }

  async function login(email: string, password: string) {
    const { data } = await authApi.login({ email, password })
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  async function register(email: string, name: string, password: string) {
    const { data } = await authApi.register({ email, name, password })
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  function logout() {
    user.value = null
    localStorage.removeItem('token')
  }

  return {
    user,
    isAuthenticated,
    isAdmin,
    isTester,
    isViewer,
    fetchUser,
    login,
    register,
    logout,
  }
})
