<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold">人员管理</h1>
      <button @click="showForm = true" class="btn-primary">+ 新增人员</button>
    </div>

    <div v-if="loading" class="text-text-secondary">加载中...</div>

    <div v-else class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-b border-slate-100">
            <th class="text-left px-4 py-3 font-medium text-text-secondary">ID</th>
            <th class="text-left px-4 py-3 font-medium text-text-secondary">姓名</th>
            <th class="text-left px-4 py-3 font-medium text-text-secondary">邮箱</th>
            <th class="text-left px-4 py-3 font-medium text-text-secondary">角色</th>
            <th class="text-left px-4 py-3 font-medium text-text-secondary">创建时间</th>
            <th class="text-left px-4 py-3 font-medium text-text-secondary">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="u in users" :key="u.id" class="border-b border-slate-50 hover:bg-slate-50">
            <td class="px-4 py-3">{{ u.id }}</td>
            <td class="px-4 py-3">{{ u.name }}</td>
            <td class="px-4 py-3">{{ u.email }}</td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-1 rounded" :class="roleClass(u.role)">{{ roleLabel(u.role) }}</span>
            </td>
            <td class="px-4 py-3 text-text-secondary">{{ formatDate(u.created_at) }}</td>
            <td class="px-4 py-3">
              <button
                v-if="auth.user?.id === 4 && u.id !== auth.user?.id"
                @click="handleDelete(u)"
                class="text-xs text-red-500 hover:text-red-600 hover:underline"
              >
                删除
              </button>
              <span v-else-if="u.id === auth.user?.id" class="text-xs text-text-secondary">当前账号</span>
              <span v-else class="text-xs text-text-secondary">—</span>
            </td>
          </tr>
          <tr v-if="users.length === 0">
            <td colspan="6" class="px-4 py-8 text-center text-text-secondary">暂无用户</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 新增用户弹窗 -->
    <div v-if="showForm" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showForm = false">
      <div class="card w-full max-w-md">
        <h2 class="text-lg font-bold mb-4">新增人员</h2>
        <form @submit.prevent="handleCreate" class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-1">姓名</label>
            <input v-model="form.name" type="text" required class="input" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">邮箱</label>
            <input v-model="form.email" type="email" required class="input" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">密码</label>
            <input v-model="form.password" type="password" required minlength="6" class="input" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">角色</label>
            <select v-model="form.role" class="input">
              <option value="tester">测试员</option>
              <option value="viewer">观察员</option>
              <option value="admin">管理员</option>
            </select>
          </div>
          <p v-if="error" class="text-red-500 text-sm">{{ error }}</p>
          <div class="flex gap-3 justify-end">
            <button type="button" @click="showForm = false" class="px-4 py-2 text-sm text-text-secondary hover:text-text-primary">取消</button>
            <button type="submit" :disabled="creating" class="btn-primary">
              {{ creating ? '创建中...' : '创建' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { userApi } from '@/api'
import type { User } from '@/types'

const auth = useAuthStore()
const users = ref<User[]>([])
const loading = ref(false)
const showForm = ref(false)
const creating = ref(false)
const error = ref('')

const form = ref({
  name: '',
  email: '',
  password: '',
  role: 'tester',
})

function roleLabel(role: string) {
  const map: Record<string, string> = { admin: '管理员', tester: '测试员', viewer: '观察员' }
  return map[role] || role
}

function roleClass(role: string) {
  if (role === 'admin') return 'bg-primary/10 text-primary'
  if (role === 'tester') return 'bg-accent/10 text-emerald-600'
  return 'bg-warm/10 text-orange-600'
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleString('zh-CN')
}

async function loadUsers() {
  loading.value = true
  try {
    const { data } = await userApi.list()
    users.value = data
  } catch (err: any) {
    console.error('加载用户失败', err)
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  creating.value = true
  error.value = ''
  try {
    await userApi.create(form.value)
    showForm.value = false
    form.value = { name: '', email: '', password: '', role: 'tester' }
    await loadUsers()
  } catch (err: any) {
    error.value = err.response?.data?.detail || '创建失败'
  } finally {
    creating.value = false
  }
}

async function handleDelete(u: User) {
  if (!confirm(`确定要删除用户 "${u.name}" 吗？此操作不可撤销。`)) return
  try {
    await userApi.delete(u.id)
    await loadUsers()
  } catch (err: any) {
    alert(err.response?.data?.detail || '删除失败')
  }
}

onMounted(loadUsers)
</script>
