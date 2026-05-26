import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User } from '@/types'
import { authApi } from '@/api'

/**
 * 认证状态管理 Store（Pinia Composition API 风格）。
 *
 * 管理当前登录用户信息、认证状态、角色判断及登录/登出操作。
 */
export const useAuthStore = defineStore('auth', () => {
  // 当前登录用户，未登录时为 null
  const user = ref<User | null>(null)

  // 计算属性：是否已登录
  const isAuthenticated = computed(() => !!user.value)

  // 计算属性：角色判断
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isTester = computed(() => user.value?.role === 'tester')
  const isViewer = computed(() => user.value?.role === 'viewer')

  /** 获取当前用户信息（从后端 /auth/me 接口）。失败则自动登出。 */
  async function fetchUser() {
    try {
      const { data } = await authApi.me()
      user.value = data
    } catch {
      logout()
    }
  }

  /** 登录：调用后端接口，存储 token，然后获取用户信息。 */
  async function login(email: string, password: string) {
    const { data } = await authApi.login({ email, password })
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  /** 注册：调用后端接口，存储 token，然后获取用户信息。 */
  async function register(email: string, name: string, password: string) {
    const { data } = await authApi.register({ email, name, password })
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  /** 登出：清除用户状态和本地 token。 */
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
