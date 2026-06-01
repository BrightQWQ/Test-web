import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type { Zone } from '@/types'
import { zoneApi } from '@/api'

export const useZoneStore = defineStore('zone', () => {
  const zones = ref<Zone[]>([])
  const loading = ref(false)

  const byId = computed(() => {
    const map: Record<number, Zone> = {}
    for (const z of zones.value) map[z.id] = z
    return map
  })

  async function load() {
    loading.value = true
    try {
      const { data } = await zoneApi.list()
      zones.value = data
    } finally {
      loading.value = false
    }
  }

  async function create(payload: Partial<Zone>) {
    const { data } = await zoneApi.create(payload)
    zones.value.push(data)
    return data
  }

  async function update(id: number, payload: Partial<Zone>) {
    const { data } = await zoneApi.update(id, payload)
    const idx = zones.value.findIndex(z => z.id === id)
    if (idx !== -1) zones.value[idx] = data
    return data
  }

  async function remove(id: number) {
    await zoneApi.delete(id)
    zones.value = zones.value.filter(z => z.id !== id)
  }

  return { zones, loading, byId, load, create, update, remove }
})
