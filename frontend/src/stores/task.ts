import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { TestTask } from '@/types'
import { taskApi } from '@/api'

export const useTaskStore = defineStore('task', () => {
  const tasks = ref<TestTask[]>([])
  const loading = ref(false)

  const publishedTasks = computed(() => tasks.value.filter(t => t.status === 'published'))

  const byId = computed(() => {
    const map: Record<number, TestTask> = {}
    for (const t of tasks.value) map[t.id] = t
    return map
  })

  const byZone = computed(() => {
    const map: Record<number, TestTask[]> = {}
    for (const t of tasks.value) {
      const zid = t.zone_id ?? 0
      if (!map[zid]) map[zid] = []
      map[zid].push(t)
    }
    return map
  })

  async function load() {
    loading.value = true
    try {
      const { data } = await taskApi.list()
      tasks.value = data
    } finally {
      loading.value = false
    }
  }

  async function create(payload: Partial<TestTask>) {
    const { data } = await taskApi.create(payload)
    tasks.value.push(data)
    return data
  }

  async function update(id: number, payload: Partial<TestTask>) {
    const { data } = await taskApi.update(id, payload)
    const idx = tasks.value.findIndex(t => t.id === id)
    if (idx !== -1) tasks.value[idx] = data
    return data
  }

  async function remove(id: number) {
    await taskApi.delete(id)
    tasks.value = tasks.value.filter(t => t.id !== id)
  }

  async function publish(id: number) {
    return update(id, { status: 'published' })
  }

  async function close(id: number) {
    return update(id, { status: 'closed' })
  }

  return { tasks, loading, publishedTasks, byId, byZone, load, create, update, remove, publish, close }
})
