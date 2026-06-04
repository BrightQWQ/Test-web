import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import { setNavigateToLogin } from '@/shared/api/client'
import './style.css'

setNavigateToLogin(() => router.push('/login'))

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
