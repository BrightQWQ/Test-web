<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">任务管理</h2>
      <button @click="showModal = true" class="btn-primary text-sm">+ 发布任务</button>
    </div>
    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">标题</th>
            <th class="text-left px-4 py-3 font-medium">分区</th>
            <th class="text-left px-4 py-3 font-medium">状态</th>
            <th class="text-left px-4 py-3 font-medium">完成方式</th>
            <th class="text-left px-4 py-3 font-medium">创建时间</th>
            <th class="text-right px-4 py-3 font-medium">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="task in tasks" :key="task.id" class="border-t border-slate-100">
            <td class="px-4 py-3">{{ task.title }}</td>
            <td class="px-4 py-3">
              <span v-if="task.zone" class="text-xs px-2 py-0.5 rounded bg-primary/10 text-primary">{{ task.zone.name }}</span>
              <span v-else class="text-xs text-text-secondary">-</span>
            </td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-0.5 rounded" :class="statusClass(task.status)">{{ statusLabel(task.status) }}</span>
            </td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-0.5 rounded" :class="task.repeatable ? 'bg-warm/10 text-warm' : 'bg-slate-100 text-text-secondary'">
                {{ task.repeatable ? '可重复' : '单次' }}
              </span>
            </td>
            <td class="px-4 py-3 text-text-secondary">{{ formatDate(task.created_at) }}</td>
            <td class="px-4 py-3 text-right space-x-2">
              <button
                v-if="task.status === 'draft'"
                @click="publishTask(task.id)"
                class="text-accent hover:underline text-xs"
              >
                发布
              </button>
              <button
                v-if="task.status === 'published'"
                @click="closeTask(task.id)"
                class="text-text-secondary hover:underline text-xs"
              >
                关闭
              </button>
              <router-link :to="`/admin/tasks/${task.id}/submissions`" class="text-primary hover:underline text-xs">查看结果</router-link>
              <button @click="deleteTask(task.id)" class="text-red-500 hover:underline text-xs">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 发布任务弹窗 -->
    <div v-if="showModal" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50" @click.self="showModal = false">
      <div class="bg-surface rounded-xl shadow-lg w-full max-w-lg mx-4">
        <div class="p-4 border-b border-slate-100 flex items-center justify-between">
          <h3 class="font-medium">发布任务</h3>
          <button @click="showModal = false" class="text-text-secondary hover:text-text-primary">✕</button>
        </div>
        <div class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium mb-1">任务标题</label>
            <input v-model="form.title" class="input" placeholder="请输入任务标题" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">任务说明</label>
            <textarea v-model="form.description" rows="3" class="input resize-none" placeholder="任务详细说明..." />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">选择模板</label>
            <select v-model="form.template_id" class="input">
              <option value="" disabled>请选择模板</option>
              <option v-for="t in templates" :key="t.id" :value="t.id">{{ t.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">所属分区</label>
            <select v-model="form.zone_id" class="input">
              <option value="">无分区</option>
              <option v-for="z in zones" :key="z.id" :value="z.id">{{ z.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">完成方式</label>
            <div class="flex gap-4 text-sm">
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="form.repeatable" type="radio" :value="false" class="text-primary" />
                单次完成（每人只能提交一次）
              </label>
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="form.repeatable" type="radio" :value="true" class="text-primary" />
                可重复完成（允许多次提交）
              </label>
            </div>
          </div>
        </div>
        <div class="p-4 border-t border-slate-100 flex justify-end gap-3">
          <button @click="showModal = false" class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg">取消</button>
          <button @click="createTask" :disabled="creating" class="btn-primary text-sm">
            {{ creating ? '创建中...' : '创建任务' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { TestTask, TestTemplate, Zone } from '@/types'
import { taskApi, templateApi, zoneApi } from '@/api'
import { formatDate } from '@/utils/format'

const tasks = ref<TestTask[]>([])
const templates = ref<TestTemplate[]>([])
const zones = ref<Zone[]>([])
const showModal = ref(false)
const creating = ref(false)

const form = ref({
  title: '',
  description: '',
  template_id: '' as string | number,
  zone_id: '' as string | number,
  repeatable: false,
})

onMounted(async () => {
  await loadTasks()
  const [{ data: tpls }, { data: zlist }] = await Promise.all([
    templateApi.list(),
    zoneApi.list(),
  ])
  templates.value = tpls
  zones.value = zlist
})

async function loadTasks() {
  const { data } = await taskApi.list()
  tasks.value = data
}

function statusClass(status: string) {
  switch (status) {
    case 'published': return 'bg-accent/10 text-accent'
    case 'closed': return 'bg-slate-100 text-text-secondary'
    default: return 'bg-primary/10 text-primary'
  }
}

function statusLabel(status: string) {
  switch (status) {
    case 'published': return '已发布'
    case 'closed': return '已关闭'
    default: return '草稿'
  }
}

async function createTask() {
  if (!form.value.title.trim()) {
    alert('请输入任务标题')
    return
  }
  if (!form.value.template_id) {
    alert('请选择模板')
    return
  }
  creating.value = true
  try {
    await taskApi.create({
      title: form.value.title,
      description: form.value.description,
      template_id: Number(form.value.template_id),
      zone_id: form.value.zone_id ? Number(form.value.zone_id) : null,
      assignees: [],
      repeatable: form.value.repeatable,
    })
    showModal.value = false
    form.value = { title: '', description: '', template_id: '', zone_id: '', repeatable: false }
    await loadTasks()
  } catch (e: any) {
    alert(e.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

async function publishTask(id: number) {
  if (!confirm('确认发布该任务？发布后测试员将可见。')) return
  try {
    await taskApi.update(id, { status: 'published' })
    await loadTasks()
  } catch (e: any) {
    alert(e.response?.data?.detail || '发布失败')
  }
}

async function closeTask(id: number) {
  if (!confirm('确认关闭该任务？关闭后不再接受提交。')) return
  try {
    await taskApi.update(id, { status: 'closed' })
    await loadTasks()
  } catch (e: any) {
    alert(e.response?.data?.detail || '关闭失败')
  }
}

async function deleteTask(id: number) {
  if (!confirm('确认删除该任务？此操作不可恢复。')) return
  try {
    await taskApi.delete(id)
    await loadTasks()
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}
</script>
