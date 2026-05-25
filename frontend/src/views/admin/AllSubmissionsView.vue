<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">全部提交</h2>
      <button @click="exportCSV" class="btn-warm text-sm">导出 CSV</button>
    </div>
    <div class="card overflow-hidden">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-text-secondary">
          <tr>
            <th class="text-left px-4 py-3 font-medium">任务</th>
            <th class="text-left px-4 py-3 font-medium">用户</th>
            <th class="text-left px-4 py-3 font-medium">状态</th>
            <th class="text-left px-4 py-3 font-medium">提交时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in submissions" :key="s.id" class="border-t border-slate-100">
            <td class="px-4 py-3">{{ s.task_id }}</td>
            <td class="px-4 py-3">{{ s.user?.name || s.user_id }}</td>
            <td class="px-4 py-3">
              <span class="text-xs px-2 py-0.5 rounded" :class="s.status === 'submitted' ? 'bg-accent/10 text-accent' : 'bg-primary/10 text-primary'">
                {{ s.status }}
              </span>
            </td>
            <td class="px-4 py-3 text-text-secondary">{{ formatDate(s.created_at) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { Submission } from '@/types'
import { submissionApi } from '@/api'
import { formatDate, exportToCSV } from '@/utils/format'

const submissions = ref<Submission[]>([])

onMounted(async () => {
  const { data } = await submissionApi.list()
  submissions.value = data
})

function exportCSV() {
  const rows = submissions.value.map(s => ({
    任务ID: s.task_id,
    用户: s.user?.name || s.user_id,
    状态: s.status,
    提交时间: formatDate(s.created_at),
    ...s.data,
  }))
  exportToCSV(rows, 'all-submissions.csv')
}
</script>
