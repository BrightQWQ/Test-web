<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">
        分区管理
      </h2>
      <button
        class="btn-primary text-sm"
        @click="openCreate"
      >
        + 新建分区
      </button>
    </div>

    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">
              分区名称
            </th>
            <th class="text-left px-4 py-3 font-medium">
              描述
            </th>
            <th class="text-left px-4 py-3 font-medium">
              操作
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="zone in zoneStore.zones"
            :key="zone.id"
            :data-id="zone.id"
            class="border-t border-slate-100 hover:bg-slate-50 transition-colors"
          >
            <td class="px-4 py-3 font-medium">
              {{ zone.name }}
            </td>
            <td class="px-4 py-3 text-text-secondary">
              {{ zone.description || '-' }}
            </td>
            <td class="px-4 py-3 text-right">
              <div class="flex items-center justify-end gap-1">
                <button
                  class="p-1.5 rounded-lg text-text-secondary hover:text-primary hover:bg-primary/5 transition-colors"
                  title="编辑"
                  @click="editZone(zone)"
                >
                  <svg
                    class="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  ><path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                  /></svg>
                </button>
                <button
                  class="p-1.5 rounded-lg text-text-secondary hover:text-red-500 hover:bg-red-50 transition-colors"
                  title="删除"
                  @click="deleteZone(zone.id)"
                >
                  <svg
                    class="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  ><path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                  /></svg>
                </button>
              </div>
            </td>
          </tr>
          <tr v-if="!zoneStore.zones.length">
            <td
              colspan="3"
              class="px-4 py-8 text-center text-text-secondary"
            >
              暂无分区
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal
      v-if="showModal"
      :title="editingId ? '编辑分区' : '新建分区'"
      @close="closeModal"
    >
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1">分区名称</label>
          <input
            v-model="form.name"
            class="input"
            placeholder="请输入分区名称"
          >
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">描述</label>
          <textarea
            v-model="form.description"
            rows="3"
            class="input resize-none"
            placeholder="分区描述..."
          />
        </div>
      </div>
      <template #footer>
        <button
          class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg"
          @click="closeModal"
        >
          取消
        </button>
        <LoadingButton
          :loading="saving"
          class="btn-primary text-sm"
          @click="saveZone"
        >
          保存
        </LoadingButton>
      </template>
    </BaseModal>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import type { Zone } from '@/types'
import { useZoneStore } from '@/features/zones/store'
import BaseModal from '@/shared/ui/BaseModal.vue'
import LoadingButton from '@/shared/ui/LoadingButton.vue'

const zoneStore = useZoneStore()
const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

watch(() => zoneStore.zones.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('tbody tr', {
      opacity: 0,
      y: 12,
      stagger: 0.04,
      duration: 0.35,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})
const showModal = ref(false)
const saving = ref(false)
const editingId = ref<number | null>(null)

const form = ref({
  name: '',
  description: '',
})

onMounted(() => {
  zoneStore.load()
})

function openCreate() {
  editingId.value = null
  form.value = { name: '', description: '' }
  showModal.value = true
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
      await zoneStore.update(editingId.value, payload)
    } else {
      await zoneStore.create(payload)
    }
    closeModal()
  } catch (e: any) {
    alert(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function deleteZone(id: number) {
  if (!confirm('确认删除该分区？关联的任务将变为无分区状态。')) return
  const el = containerRef.value?.querySelector(`tr[data-id="${id}"]`)
  if (el) {
    await gsap.to(el, { opacity: 0, x: -20, duration: 0.25, ease: 'power2.in' }).then()
  }
  try {
    await zoneStore.remove(id)
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}
</script>
