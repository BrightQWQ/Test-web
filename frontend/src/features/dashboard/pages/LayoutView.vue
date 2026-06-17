<template>
  <div class="min-h-screen">
    <header class="bg-surface border-b border-slate-100 px-6 py-4 flex items-center justify-between">
      <div class="flex items-center gap-6">
        <Logo size="lg" />
        <nav class="flex gap-4">
          <router-link
            to="/dashboard"
            class="text-sm hover:text-primary"
            :class="$route.path === '/dashboard' ? 'text-primary font-medium' : 'text-text-secondary'"
          >
            看板
          </router-link>
          <router-link
            v-if="auth.isTester || auth.isAdmin"
            to="/dashboard/tasks"
            class="text-sm hover:text-primary"
            :class="$route.path.includes('/tasks') ? 'text-primary font-medium' : 'text-text-secondary'"
          >
            任务大厅
          </router-link>
          <router-link
            v-if="auth.isViewer || auth.isAdmin"
            to="/admin/submissions"
            class="text-sm hover:text-primary"
            :class="$route.path === '/admin/submissions' ? 'text-primary font-medium' : 'text-text-secondary'"
          >
            全部提交
          </router-link>
        </nav>
      </div>
      <div class="flex items-center gap-4">
        <span
          v-if="auth.isAdmin"
          class="text-xs bg-primary/10 text-primary px-2 py-1 rounded"
        >管理员</span>
        <span
          v-else-if="auth.isViewer"
          class="text-xs bg-warm/10 text-warm px-2 py-1 rounded"
        >观察员</span>
        <span class="text-sm text-text-secondary">{{ auth.user?.name }}</span>
        <button
          class="text-sm text-text-secondary hover:text-red-500"
          @click="handleLogout"
        >
          退出
        </button>
      </div>
    </header>
    <main class="p-6">
      <router-view />
    </main>
    <ToastContainer />
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/features/auth/store'
import ToastContainer from '@/shared/ui/ToastContainer.vue'
import Logo from '@/shared/ui/Logo.vue'
import { useSocket } from '@/shared/composables/useSocket'
import { useToast } from '@/shared/composables/useToast'

const auth = useAuthStore()
const router = useRouter()
const { pushToast } = useToast()

function handleLogout() {
  auth.logout()
  router.push('/login')
}

useSocket('task:published', (data: any) => {
  pushToast(`新任务发布：${data.title}`, 'info')
})
</script>
