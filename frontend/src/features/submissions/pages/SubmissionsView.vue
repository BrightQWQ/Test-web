<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">任务提交结果</h2>
      <div class="flex items-center gap-2">
        <button @click="exportXlsx" class="btn-warm text-sm">导出 Excel</button>
        <button @click="exportHtml" class="btn-accent text-sm">导出 HTML 报告</button>
      </div>
    </div>
    <div v-if="submissionStore.submissions.length" class="space-y-4">
      <div v-for="s in submissionStore.submissions" :key="s.id" :data-id="s.id" class="card">
        <div class="flex items-center justify-between mb-2">
          <span class="font-medium">{{ s.user?.name || `用户 #${s.user_id}` }}</span>
          <div class="flex items-center gap-3">
            <span class="text-xs text-text-secondary">{{ formatDate(s.created_at) }}</span>
            <button v-if="authStore.user" @click="removeSubmission(s.id)" class="text-xs px-2 py-1 rounded bg-red-50 text-red-500 hover:bg-red-100 transition-colors">删除</button>
          </div>
        </div>
        <pre class="bg-slate-50 p-3 rounded text-xs overflow-auto">{{ JSON.stringify(s.data, null, 2) }}</pre>
      </div>
    </div>
    <p v-else class="text-text-secondary">暂无提交</p>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { gsap } from 'gsap'
import { useAuthStore } from '@/features/auth/store'
import { useSubmissionStore } from '@/features/submissions/store'
import { submissionApi } from '@/features/submissions/api'
import { formatDate } from '@/shared/utils/format'
import { downloadBlob } from '@/shared/utils/download'

const route = useRoute()
const authStore = useAuthStore()
const submissionStore = useSubmissionStore()
const containerRef = ref<HTMLElement | null>(null)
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

onMounted(() => {
  const taskId = Number(route.params.id)
  submissionStore.load(taskId)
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
