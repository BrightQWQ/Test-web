import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'

/**
 * Axios 客户端实例。
 *
 * baseURL 通过 Vite 代理转发到后端（开发环境：/api → http://localhost:8000）。
 * 所有请求自动携带 Content-Type: application/json。
 */
const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

/** 请求拦截器：自动从 localStorage 读取 token 并附加到 Authorization 头。 */
client.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let navigateToLogin: (() => void) | null = null

export function setNavigateToLogin(fn: () => void) {
  navigateToLogin = fn
}

/** 响应拦截器：遇到 401 时清除 token 并强制跳回登录页。 */
client.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      if (navigateToLogin) {
        navigateToLogin()
      } else {
        window.location.replace('/login')
      }
    }
    return Promise.reject(error)
  }
)

export default client
