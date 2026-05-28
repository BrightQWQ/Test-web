<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">分区管理</h2>
      <button @click="showModal = true" class="btn-primary text-sm">+ 新建分区</button>
    </div>

    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">分区名称</th>
            <th class="text-left px-4 py-3 font-medium">描述</th>
            <th class="text-left px-4 py-3 font-medium">任务数</th>
            <th class="text-right px-4 py-3 font-medium">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="zone in zones" :key="zone.id" class="border-t border-slate-100">
            <td class="px-4 py-3 font-medium">{{ zone.name }}</td>
            <td class="px-4 py-3 text-text-secondary">{{ zone.description || '-' }}</td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-0.5 rounded bg-primary/10 text-primary">
                {{ taskCountByZone[zone.id] || 0 }} 个任务
              </span>
            </td>
            <td class="px-4 py-3 text-right space-x-2">
              <button @click="editZone(zone)" class="text-primary hover:underline text-xs">编辑</button>
              <button @click="deleteZone(zone.id)" class="text-red-500 hover:underline text-xs">删除</button>
            </td>
          </tr>
          <tr v-if="!zones.length">
            <td colspan="4" class="px-4 py-8 text-center text-text-secondary">暂无分区</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 新建/编辑分区弹窗 -->
    <div v-if="showModal" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50" @click.self="closeModal">
      <div class="bg-surface rounded-xl shadow-lg w-full max-w-md mx-4">
        <div class="p-4 border-b border-slate-100 flex items-center justify-between">
          <h3 class="font-medium">{{ editingId ? '编辑分区' : '新建分区' }}</h3>
          <button @click="closeModal" class="text-text-secondary hover:text-text-primary">✕</button>
        </div>
        <div class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium mb-1">分区名称</label>
            <input v-model="form.name" class="input" placeholder="请输入分区名称" />
          </div>
          <div>
            <label class="block text-sm font-medium mb-1">描述</label>
            <textarea v-model="form.description" rows="3" class="input resize-none" placeholder="分区描述..." />
          </div>
        </div>
        <div class="p-4 border-t border-slate-100 flex justify-end gap-3">
          <button @click="closeModal" class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg">取消</button>
          <button @click="saveZone" :disabled="saving" class="btn-primary text-sm">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import type { Zone, TestTask } from '@/types'
import { zoneApi, taskApi } from '@/api'

const zones = ref<Zone[]>([])
const tasks = ref<TestTask[]>([])
const showModal = ref(false)
const saving = ref(false)
const editingId = ref<number | null>(null)

const form = ref({
  name: '',
  description: '',
})

const taskCountByZone = computed(() => {
  const map: Record<number, number> = {}
  for (const task of tasks.value) {
    if (task.zone_id) {
      map[task.zone_id] = (map[task.zone_id] || 0) + 1
    }
  }
  return map
})

onMounted(async () => {
  await loadZones()
  await loadTasks()
})

async function loadZones() {
  try {
    const { data } = await zoneApi.list()
    zones.value = data
  } catch (e: any) {
    alert('加载分区失败：' + (e.response?.data?.detail || e.message))
  }
}

async function loadTasks() {
  try {
    const { data } = await taskApi.list()
    tasks.value = data
  } catch {
    // ignore
  }
}

function editZone(zone: Zone) {
  editingId.value = zone.id
  form.value = {
    name: zone.name,
    description: zone.description || '',
  }
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  editingId.value = null
  form.value = { name: '', description: '' }
}

async function saveZone() {
  if (!form.value.name.trim()) {
    alert('请输入分区名称')
    return
  }
  saving.value = true
  try {
    const payload = {
      name: form.value.name,
      description: form.value.description || undefined,
    }
    if (editingId.value) {
      await zoneApi.update(editingId.value, payload)
    } else {
      await zoneApi.create(payload)
    }
    closeModal()
    await loadZones()
  } catch (e: any) {
    alert(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function deleteZone(id: number) {
  if (!confirm('确认删除该分区？关联的任务将变为无分区状态。')) return
  try {
    await zoneApi.delete(id)
    await loadZones()
    await loadTasks()
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}
</script>
