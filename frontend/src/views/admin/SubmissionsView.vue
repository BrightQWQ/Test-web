<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">任务提交结果</h2>
      <button @click="exportCSV" class="btn-warm text-sm">导出 CSV</button>
    </div>
    <div v-if="submissions.length" class="space-y-4">
      <div v-for="s in submissions" :key="s.id" class="card">
        <div class="flex items-center justify-between mb-2">
          <span class="font-medium">{{ s.user?.name || `用户 #${s.user_id}` }}</span>
          <div class="flex items-center gap-3">
            <span class="text-xs text-text-secondary">{{ formatDate(s.created_at) }}</span>
            <button v-if="authStore.user" @click="removeSubmission(s)" class="text-xs px-2 py-1 rounded bg-red-50 text-red-500 hover:bg-red-100 transition-colors">删除</button>
          </div>
        </div>
        <pre class="bg-slate-50 p-3 rounded text-xs overflow-auto">{{ JSON.stringify(s.data, null, 2) }}</pre>
      </div>
    </div>
    <p v-else class="text-text-secondary">暂无提交</p>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import type { Submission } from '@/types'
import { submissionApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { formatDate, exportToCSV } from '@/utils/format'

const route = useRoute()
const authStore = useAuthStore()
const submissions = ref<Submission[]>([])

onMounted(async () => {
  const taskId = Number(route.params.id)
  const { data } = await submissionApi.list(taskId)
  submissions.value = data
})

async function removeSubmission(s: Submission) {
  if (!confirm(`确定要删除用户 "${s.user?.name || s.user_id}" 的这条提交记录吗？关联的文件也会被删除。`))
    return
  try {
    await submissionApi.delete(s.id)
    submissions.value = submissions.value.filter((item) => item.id !== s.id)
  } catch (e: any) {
    alert('删除失败：' + (e.response?.data?.detail || e.message))
  }
}

function exportCSV() {
  if (!submissions.value.length) return
  const rows = submissions.value.map(s => ({
    用户: s.user?.name || s.user_id,
    提交时间: formatDate(s.created_at),
    ...s.data,
  }))
  exportToCSV(rows, `submissions-task-${route.params.id}.csv`)
}
</script>
