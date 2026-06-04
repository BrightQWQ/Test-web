<template>
  <div ref="containerRef">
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
          <tr v-for="task in taskStore.tasks" :key="task.id" :data-id="task.id" class="border-t border-slate-100">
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

    <BaseModal v-if="showModal" title="发布任务" size="lg" @close="showModal = false">
      <div class="space-y-4">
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
            <option v-for="t in templateStore.templates" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">所属分区</label>
          <select v-model="form.zone_id" class="input">
            <option value="">无分区</option>
            <option v-for="z in zoneStore.zones" :key="z.id" :value="z.id">{{ z.name }}</option>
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
      <template #footer>
        <button @click="showModal = false" class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg">取消</button>
        <LoadingButton @click="createTask" :loading="creating" class="btn-primary text-sm">
          创建任务
        </LoadingButton>
      </template>
    </BaseModal>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import { useTaskStore } from '@/features/tasks/store'
import { useTemplateStore } from '@/features/templates/store'
import { useZoneStore } from '@/features/zones/store'
import { formatDate } from '@/shared/utils/format'
import BaseModal from '@/shared/ui/BaseModal.vue'
import LoadingButton from '@/shared/ui/LoadingButton.vue'

const taskStore = useTaskStore()
const templateStore = useTemplateStore()
const zoneStore = useZoneStore()
const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

watch(() => taskStore.tasks.length, async (len) => {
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
const creating = ref(false)

const form = ref({
  title: '',
  description: '',
  template_id: '' as string | number,
  zone_id: '' as string | number,
  repeatable: false,
})

onMounted(() => {
  taskStore.load()
  templateStore.load()
  zoneStore.load()
})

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
    await taskStore.create({
      title: form.value.title,
      description: form.value.description,
      template_id: Number(form.value.template_id),
      zone_id: form.value.zone_id ? Number(form.value.zone_id) : null,
      assignees: [],
      repeatable: form.value.repeatable,
    })
    showModal.value = false
    form.value = { title: '', description: '', template_id: '', zone_id: '', repeatable: false }
  } catch (e: any) {
    alert(e.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

async function publishTask(id: number) {
  if (!confirm('确认发布该任务？发布后测试员将可见。')) return
  try {
    await taskStore.publish(id)
  } catch (e: any) {
    alert(e.response?.data?.detail || '发布失败')
  }
}

async function closeTask(id: number) {
  if (!confirm('确认关闭该任务？关闭后不再接受提交。')) return
  try {
    await taskStore.close(id)
  } catch (e: any) {
    alert(e.response?.data?.detail || '关闭失败')
  }
}

async function deleteTask(id: number) {
  if (!confirm('确认删除该任务？此操作不可恢复。')) return
  const el = containerRef.value?.querySelector(`tr[data-id="${id}"]`)
  if (el) {
    await gsap.to(el, { opacity: 0, x: -20, duration: 0.25, ease: 'power2.in' }).then()
  }
  try {
    await taskStore.remove(id)
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}
</script>
