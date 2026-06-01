import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { Submission } from '@/types'
import { submissionApi } from '@/api'

export const useSubmissionStore = defineStore('submission', () => {
  const submissions = ref<Submission[]>([])
  const loading = ref(false)

  const byTaskId = computed(() => {
    const map: Record<number, Submission[]> = {}
    for (const s of submissions.value) {
      if (!map[s.task_id]) map[s.task_id] = []
      map[s.task_id].push(s)
    }
    return map
  })

  const submittedTaskIds = computed(() =>
    new Set(submissions.value.filter(s => s.status === 'submitted').map(s => s.task_id))
  )

  async function load(taskId?: number) {
    loading.value = true
    try {
      const { data } = await submissionApi.list(taskId)
      submissions.value = data
    } finally {
      loading.value = false
    }
  }

  async function remove(id: number) {
    await submissionApi.delete(id)
    submissions.value = submissions.value.filter(s => s.id !== id)
  }

  async function removeAll() {
    await submissionApi.deleteAll()
    submissions.value = []
  }

  return { submissions, loading, byTaskId, submittedTaskIds, load, remove, removeAll }
})
