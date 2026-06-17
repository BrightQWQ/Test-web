<template>
  <div class="min-h-screen flex">
    <aside class="w-64 bg-surface border-r border-slate-100 flex flex-col">
      <div class="px-6 py-4 border-b border-slate-100">
        <Logo size="lg" />
      </div>
      <nav class="flex-1 p-4 space-y-1">
        <router-link
          to="/admin/templates"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm"
          :class="$route.path.includes('/templates') ? 'bg-primary/10 text-primary font-medium' : 'text-text-secondary hover:bg-slate-50'"
        >
          模板管理
        </router-link>
        <router-link
          to="/admin/tasks"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm"
          :class="$route.path.includes('/tasks') && !$route.path.includes('/submissions') ? 'bg-primary/10 text-primary font-medium' : 'text-text-secondary hover:bg-slate-50'"
        >
          任务管理
        </router-link>
        <router-link
          to="/admin/submissions"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm"
          :class="$route.path === '/admin/submissions' ? 'bg-primary/10 text-primary font-medium' : 'text-text-secondary hover:bg-slate-50'"
        >
          测试结果
        </router-link>
        <router-link
          to="/admin/users"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm"
          :class="$route.path === '/admin/users' ? 'bg-primary/10 text-primary font-medium' : 'text-text-secondary hover:bg-slate-50'"
        >
          人员管理
        </router-link>
        <router-link
          to="/admin/zones"
          class="flex items-center gap-2 px-3 py-2 rounded-lg text-sm"
          :class="$route.path === '/admin/zones' ? 'bg-primary/10 text-primary font-medium' : 'text-text-secondary hover:bg-slate-50'"
        >
          分区管理
        </router-link>
      </nav>
      <div class="p-4 border-t border-slate-100 space-y-3">
        <div class="flex items-center gap-2">
          <span class="text-xs text-text-secondary">主题</span>
          <div class="flex gap-2">
            <button
              v-for="t in themes"
              :key="t.name"
              :title="t.label"
              class="w-5 h-5 rounded-full border-2 transition-all"
              :class="currentTheme === t.name ? 'border-text-primary scale-110' : 'border-transparent hover:scale-105'"
              :style="{ backgroundColor: t.color }"
              @click="currentTheme = t.name"
            />
          </div>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-sm">{{ auth.user?.name }}</span>
          <button
            class="text-sm text-text-secondary hover:text-red-500"
            @click="handleLogout"
          >
            退出
          </button>
        </div>
      </div>
    </aside>
    <main class="flex-1 p-6">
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
import { useTheme } from '@/shared/composables/useTheme'

const auth = useAuthStore()
const router = useRouter()
const { pushToast } = useToast()
const { themes, currentTheme } = useTheme()

function handleLogout() {
  auth.logout()
  router.push('/login')
}

useSocket('submission:updated', (data: any) => {
  pushToast(`收到新提交（任务 #${data.task_id}）`, 'success')
})

useSocket('task:published', (data: any) => {
  pushToast(`新任务发布：${data.title}`, 'info')
})
</script>
