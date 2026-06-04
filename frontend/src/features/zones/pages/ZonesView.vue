<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">分区管理</h2>
      <button @click="openCreate" class="btn-primary text-sm">+ 新建分区</button>
    </div>

    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">分区名称</th>
            <th class="text-left px-4 py-3 font-medium">描述</th>
            <th class="text-left px-4 py-3 font-medium">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="zone in zoneStore.zones" :key="zone.id" :data-id="zone.id" class="border-t border-slate-100">
            <td class="px-4 py-3 font-medium">{{ zone.name }}</td>
            <td class="px-4 py-3 text-text-secondary">{{ zone.description || '-' }}</td>
            <td class="px-4 py-3 text-right space-x-2">
              <button @click="editZone(zone)" class="text-primary hover:underline text-xs">编辑</button>
              <button @click="deleteZone(zone.id)" class="text-red-500 hover:underline text-xs">删除</button>
            </td>
          </tr>
          <tr v-if="!zoneStore.zones.length">
            <td colspan="3" class="px-4 py-8 text-center text-text-secondary">暂无分区</td>
          </tr>
        </tbody>
      </table>
    </div>

    <BaseModal v-if="showModal" :title="editingId ? '编辑分区' : '新建分区'" @close="closeModal">
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1">分区名称</label>
          <input v-model="form.name" class="input" placeholder="请输入分区名称" />
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">描述</label>
          <textarea v-model="form.description" rows="3" class="input resize-none" placeholder="分区描述..." />
        </div>
      </div>
      <template #footer>
        <button @click="closeModal" class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg">取消</button>
        <LoadingButton @click="saveZone" :loading="saving" class="btn-primary text-sm">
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
