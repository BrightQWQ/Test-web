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
          <span class="text-xs text-text-secondary">{{ formatDate(s.created_at) }}</span>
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
import { formatDate, exportToCSV } from '@/utils/format'

const route = useRoute()
const submissions = ref<Submission[]>([])

onMounted(async () => {
  const taskId = Number(route.params.id)
  const { data } = await submissionApi.list(taskId)
  submissions.value = data
})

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
