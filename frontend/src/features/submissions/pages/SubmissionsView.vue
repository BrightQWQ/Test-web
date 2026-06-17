<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">
        任务提交结果
      </h2>
      <div class="flex items-center gap-2">
        <button
          class="btn-warm text-sm"
          @click="exportXlsx"
        >
          导出 Excel
        </button>
        <button
          class="btn-accent text-sm"
          @click="exportHtml"
        >
          导出 HTML 报告
        </button>
      </div>
    </div>
    <div
      v-if="submissionStore.submissions.length"
      class="space-y-4"
    >
      <div
        v-for="s in submissionStore.submissions"
        :key="s.id"
        :data-id="s.id"
        class="card"
      >
        <div class="flex items-center justify-between mb-2">
          <span class="font-medium">{{ s.user?.name || `用户 #${s.user_id}` }}</span>
          <div class="flex items-center gap-3">
            <span class="text-xs text-text-secondary">{{ formatDate(s.created_at) }}</span>
            <button
              v-if="authStore.user"
              class="text-xs px-2 py-1 rounded bg-red-50 text-red-500 hover:bg-red-100 transition-colors"
              @click="removeSubmission(s.id)"
            >
              删除
            </button>
          </div>
        </div>
        <div class="space-y-3">
          <div
            v-for="field in schemaFields"
            :key="field.key"
            class="border-t border-slate-100 pt-3 first:border-t-0 first:pt-0"
          >
            <div class="text-xs font-medium text-text-secondary mb-1.5">
              {{ field.label }}
            </div>
            <FieldValueRenderer :value="s.data?.[field.key]" />
          </div>
          <p
            v-if="schemaFields.length === 0 && s.data"
            class="text-xs text-text-secondary"
          >
            （该提交未关联模板字段，原始数据已隐藏）
          </p>
        </div>
      </div>
    </div>
    <p
      v-else
      class="text-text-secondary"
    >
      暂无提交
    </p>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { gsap } from 'gsap'
import { useAuthStore } from '@/features/auth/store'
import { useSubmissionStore } from '@/features/submissions/store'
import { submissionApi } from '@/features/submissions/api'
import { taskApi } from '@/features/tasks/api'
import { formatDate } from '@/shared/utils/format'
import { downloadBlob } from '@/shared/utils/download'
import FieldValueRenderer from '@/features/submissions/components/FieldValueRenderer.vue'
import { logger } from '@/shared/utils/logger'

interface FormFieldConfig {
  id?: string
  key: string
  label: string
  type?: string
}

const route = useRoute()
const authStore = useAuthStore()
const submissionStore = useSubmissionStore()
const containerRef = ref<HTMLElement | null>(null)
const schemaFields = ref<FormFieldConfig[]>([])
let animCtx: gsap.Context | null = null

watch(() => submissionStore.submissions.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('.card', {
      opacity: 0,
      y: 14,
      stagger: 0.05,
      duration: 0.35,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})

onMounted(async () => {
  const taskId = Number(route.params.id)
  submissionStore.load(taskId)
  // 拉取任务详情获取 template.schema，用于按字段顺序渲染标签
  try {
    const { data: task } = await taskApi.get(taskId)
    const schema = task?.template?.schema
    if (Array.isArray(schema)) {
      schemaFields.value = schema
        .filter((f: any) => f && (f.key || f.id))
        .map((f: any) => ({
          key: f.key || f.id,
          label: f.label || f.key || f.id,
          type: f.type,
          id: f.id,
        }))
    }
  } catch (e) {
    logger.error('加载任务模板失败，将退化为无标签渲染', e)
  }
})

async function removeSubmission(id: number) {
  if (!confirm('确定要删除这条提交记录吗？关联的文件也会被删除。')) return
  const el = containerRef.value?.querySelector(`.card[data-id="${id}"]`)
  if (el) {
    await gsap.to(el, { opacity: 0, scale: 0.92, duration: 0.25, ease: 'power2.in' }).then()
  }
  try {
    await submissionStore.remove(id)
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

async function exportXlsx() {
  const taskId = Number(route.params.id)
  if (!submissionStore.submissions.length) {
    alert('当前没有可导出的数据')
    return
  }
  try {
    const response = await submissionApi.exportXlsx(taskId)
    downloadBlob(response.data, `submissions-task-${taskId}.xlsx`)
  } catch (e: any) {
    alert('导出失败：' + (e.response?.data?.detail || e.message))
  }
}

async function exportHtml() {
  const taskId = Number(route.params.id)
  if (!submissionStore.submissions.length) {
    alert('当前没有可导出的数据')
    return
  }
  try {
    const response = await submissionApi.exportHtml(taskId)
    downloadBlob(response.data, `gallery-task-${taskId}.html`)
  } catch (e: any) {
    alert('导出失败：' + (e.response?.data?.detail || e.message))
  }
}
</script>
