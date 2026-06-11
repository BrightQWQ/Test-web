import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import router from './router'
import App from './App.vue'
import { setNavigateToLogin } from '@/shared/api/client'
import { logger } from '@/shared/utils/logger'
import './style.css'

gsap.registerPlugin(ScrollTrigger)

setNavigateToLogin(() => router.push('/login'))

const app = createApp(App)

// Vue 全局错误处理
app.config.errorHandler = (err, instance, info) => {
  logger.error('Vue 渲染异常', err, { info, component: instance?.$options?.name })
}

app.use(createPinia())
app.use(router)
app.mount('#app')

logger.info('应用启动', {
  version: import.meta.env.VITE_APP_VERSION,
  mode: import.meta.env.MODE,
})
