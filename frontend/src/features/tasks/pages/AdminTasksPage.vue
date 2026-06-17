<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">
        任务管理
      </h2>
      <button
        class="btn-primary text-sm"
        @click="showModal = true"
      >
        + 发布任务
      </button>
    </div>
    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">
              标题
            </th>
            <th class="text-left px-4 py-3 font-medium">
              分区
            </th>
            <th class="text-left px-4 py-3 font-medium">
              状态
            </th>
            <th class="text-left px-4 py-3 font-medium">
              完成方式
            </th>
            <th class="text-left px-4 py-3 font-medium">
              创建时间
            </th>
            <th class="text-right px-4 py-3 font-medium">
              操作
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="task in taskStore.tasks"
            :key="task.id"
            :data-id="task.id"
            class="border-t border-slate-100 hover:bg-slate-50 transition-colors"
          >
            <!-- 标题：行内编辑 -->
            <td class="px-4 py-3">
              <div
                v-if="isEditing(task.id, 'title')"
                class="flex items-center gap-1"
              >
                <input
                  v-model="editValue"
                  :data-edit="`${task.id}-title`"
                  class="input text-sm py-1 px-2 w-full"
                  @blur="saveEdit(task.id, 'title')"
                  @keydown.enter="saveEdit(task.id, 'title')"
                  @keydown.esc="editingCell = null"
                >
              </div>
              <div
                v-else
                class="group flex items-center gap-1 cursor-pointer"
                @click="startEdit(task, 'title')"
              >
                <span class="truncate">{{ task.title }}</span>
                <svg
                  class="w-3.5 h-3.5 text-text-secondary opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                ><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"
                /></svg>
              </div>
            </td>

            <!-- 分区：行内编辑 -->
            <td class="px-4 py-3">
              <div v-if="isEditing(task.id, 'zone_id')">
                <select
                  v-model="editValue"
                  :data-edit="`${task.id}-zone_id`"
                  class="input text-sm py-1 px-2"
                  @change="saveEdit(task.id, 'zone_id')"
                  @blur="saveEdit(task.id, 'zone_id')"
                >
                  <option value="">
                    无分区
                  </option>
                  <option
                    v-for="z in zoneStore.zones"
                    :key="z.id"
                    :value="String(z.id)"
                  >
                    {{ z.name }}
                  </option>
                </select>
              </div>
              <div
                v-else
                class="group flex items-center gap-1 cursor-pointer"
                @click="startEdit(task, 'zone_id')"
              >
                <span
                  v-if="task.zone"
                  class="text-xs px-2 py-0.5 rounded bg-primary/10 text-primary"
                >{{ task.zone.name }}</span>
                <span
                  v-else
                  class="text-xs text-text-secondary"
                >-</span>
                <svg
                  class="w-3.5 h-3.5 text-text-secondary opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                ><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"
                /></svg>
              </div>
            </td>

            <!-- 状态：只读 -->
            <td class="px-4 py-3">
              <span
                class="text-xs font-medium px-2 py-0.5 rounded"
                :class="statusClass(task.status)"
              >{{ statusLabel(task.status) }}</span>
            </td>

            <!-- 完成方式：行内编辑 -->
            <td class="px-4 py-3">
              <div v-if="isEditing(task.id, 'repeatable')">
                <select
                  v-model="editValue"
                  :data-edit="`${task.id}-repeatable`"
                  class="input text-sm py-1 px-2"
                  @change="saveEdit(task.id, 'repeatable')"
                  @blur="saveEdit(task.id, 'repeatable')"
                >
                  <option value="false">
                    单次
                  </option>
                  <option value="true">
                    可重复
                  </option>
                </select>
              </div>
              <div
                v-else
                class="group flex items-center gap-1 cursor-pointer"
                @click="startEdit(task, 'repeatable')"
              >
                <span
                  class="text-xs font-medium px-2 py-0.5 rounded"
                  :class="task.repeatable ? 'bg-warm/10 text-warm' : 'bg-slate-100 text-text-secondary'"
                >
                  {{ task.repeatable ? '可重复' : '单次' }}
                </span>
                <svg
                  class="w-3.5 h-3.5 text-text-secondary opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                ><path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"
                /></svg>
              </div>
            </td>
            <td class="px-4 py-3 text-text-secondary">
              {{ formatDate(task.created_at) }}
            </td>
            <td class="px-4 py-3 text-right">
              <div class="flex items-center justify-end gap-1">
                <button
                  v-if="task.status === 'draft'"
                  class="p-1.5 rounded-lg text-text-secondary hover:text-accent hover:bg-accent/5 transition-colors"
                  title="发布"
                  @click="publishTask(task.id)"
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
                    d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                  /><path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                  /></svg>
                </button>
                <button
                  v-if="task.status === 'published'"
                  class="p-1.5 rounded-lg text-text-secondary hover:text-text-primary hover:bg-slate-100 transition-colors"
                  title="关闭"
                  @click="closeTask(task.id)"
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
                    d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z"
                  /></svg>
                </button>
                <router-link
                  :to="`/admin/tasks/${task.id}/submissions`"
                  class="p-1.5 rounded-lg text-text-secondary hover:text-primary hover:bg-primary/5 transition-colors"
                  title="查看结果"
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
                    d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                  /><path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                  /></svg>
                </router-link>
                <button
                  class="p-1.5 rounded-lg text-text-secondary hover:text-red-500 hover:bg-red-50 transition-colors"
                  title="删除"
                  @click="deleteTask(task.id)"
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
        </tbody>
      </table>
    </div>

    <BaseModal
      v-if="showModal"
      title="发布任务"
      size="lg"
      @close="showModal = false"
    >
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1">任务标题</label>
          <input
            v-model="form.title"
            class="input"
            placeholder="请输入任务标题"
          >
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">任务说明</label>
          <textarea
            v-model="form.description"
            rows="3"
            class="input resize-none"
            placeholder="任务详细说明..."
          />
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">选择模板</label>
          <select
            v-model="form.template_id"
            class="input"
          >
            <option
              value=""
              disabled
            >
              请选择模板
            </option>
            <option
              v-for="t in templateStore.templates"
              :key="t.id"
              :value="t.id"
            >
              {{ t.name }}
            </option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">所属分区</label>
          <select
            v-model="form.zone_id"
            class="input"
          >
            <option value="">
              无分区
            </option>
            <option
              v-for="z in zoneStore.zones"
              :key="z.id"
              :value="z.id"
            >
              {{ z.name }}
            </option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium mb-1">完成方式</label>
          <div class="flex gap-4 text-sm">
            <label class="flex items-center gap-2 cursor-pointer">
              <input
                v-model="form.repeatable"
                type="radio"
                :value="false"
                class="text-primary"
              >
              单次完成（每人只能提交一次）
            </label>
            <label class="flex items-center gap-2 cursor-pointer">
              <input
                v-model="form.repeatable"
                type="radio"
                :value="true"
                class="text-primary"
              >
              可重复完成（允许多次提交）
            </label>
          </div>
        </div>
      </div>
      <template #footer>
        <button
          class="px-4 py-2 text-sm text-text-secondary hover:bg-slate-50 rounded-lg"
          @click="showModal = false"
        >
          取消
        </button>
        <LoadingButton
          :loading="creating"
          class="btn-primary text-sm"
          @click="createTask"
        >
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
import type { TestTask } from '@/types'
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

// === 行内编辑 ===
const editingCell = ref<{ id: number; field: string } | null>(null)
const editValue = ref('')

function startEdit(task: TestTask, field: string) {
  editingCell.value = { id: task.id, field }
  if (field === 'title') {
    editValue.value = task.title
  } else if (field === 'zone_id') {
    editValue.value = String(task.zone_id || '')
  } else if (field === 'repeatable') {
    editValue.value = String(task.repeatable)
  }
  nextTick(() => {
    const el = document.querySelector(`[data-edit="${task.id}-${field}"]`)
    if (el instanceof HTMLInputElement || el instanceof HTMLSelectElement) {
      el.focus()
    }
  })
}

async function saveEdit(taskId: number, field: string) {
  const payload: Partial<TestTask> = {}
  if (field === 'title') {
    payload.title = editValue.value.trim()
    if (!payload.title) {
      editingCell.value = null
      return
    }
  } else if (field === 'zone_id') {
    payload.zone_id = editValue.value ? Number(editValue.value) : null
  } else if (field === 'repeatable') {
    payload.repeatable = editValue.value === 'true'
  }
  try {
    await taskStore.update(taskId, payload)
  } catch (e: any) {
    alert(e.response?.data?.detail || '保存失败')
  } finally {
    editingCell.value = null
  }
}

function isEditing(taskId: number, field: string) {
  return editingCell.value?.id === taskId && editingCell.value?.field === field
}
</script>
