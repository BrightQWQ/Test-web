<template>
  <div class="min-h-screen flex items-center justify-center bg-background">
    <div class="card w-full max-w-md">
      <h1 class="text-2xl font-bold text-center mb-2">AI Music Test Platform</h1>
      <p class="text-text-secondary text-center mb-8">登录到测试平台</p>

      <form @submit.prevent="handleSubmit" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1">邮箱</label>
          <input v-model="form.email" type="email" required class="input" placeholder="admin@example.com" />
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">密码</label>
          <input v-model="form.password" type="password" required class="input" placeholder="••••••" />
        </div>

        <p v-if="error" class="text-red-500 text-sm">{{ error }}</p>

        <button type="submit" :disabled="loading" class="btn-primary w-full">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const error = ref('')

const form = reactive({
  email: '',
  password: '',
})

async function handleSubmit() {
  loading.value = true
  error.value = ''
  try {
    await auth.login(form.email, form.password)
    router.push(auth.isAdmin ? '/admin/tasks' : '/dashboard')
  } catch (err: any) {
    error.value = err.response?.data?.detail || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>
