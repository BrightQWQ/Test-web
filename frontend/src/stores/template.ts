import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { TestTemplate } from '@/types'
import { templateApi } from '@/api'

export const useTemplateStore = defineStore('template', () => {
  const templates = ref<TestTemplate[]>([])
  const loading = ref(false)

  const byId = computed(() => {
    const map: Record<number, TestTemplate> = {}
    for (const t of templates.value) map[t.id] = t
    return map
  })

  async function load() {
    loading.value = true
    try {
      const { data } = await templateApi.list()
      templates.value = data
    } finally {
      loading.value = false
    }
  }

  return { templates, loading, byId, load }
})
