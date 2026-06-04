<template>
  <div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" @click.self="$emit('close')">
    <div class="card w-full max-w-5xl max-h-[90vh] overflow-auto min-w-0">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-lg font-bold">测试详情</h3>
        <div class="flex items-center gap-3">
          <button v-if="canDelete" @click="$emit('delete')" class="text-sm px-2 py-1 rounded bg-red-50 text-red-500 hover:bg-red-100 transition-colors">删除</button>
          <button @click="$emit('close')" class="text-text-secondary hover:text-text-primary">✕</button>
        </div>
      </div>

      <div class="space-y-4 min-w-0">
        <div class="grid grid-cols-2 gap-3 text-sm">
          <div><span class="text-text-secondary">用户：</span>{{ submission.user?.name || submission.user_id }}</div>
          <div><span class="text-text-secondary">任务ID：</span>{{ submission.task_id }}</div>
          <div><span class="text-text-secondary">状态：</span>{{ submission.status }}</div>
          <div><span class="text-text-secondary">提交时间：</span>{{ formatDate(submission.created_at) }}</div>
        </div>

        <!-- 表单数据 -->
        <div v-if="submission.data && Object.keys(submission.data).length">
          <h4 class="font-medium mb-2 text-sm">表单内容</h4>
          <div class="space-y-3">
            <div v-for="(value, key) in submission.data" :key="key" class="bg-slate-50 p-3 rounded">
              <div class="text-xs text-text-secondary mb-2">{{ key }}</div>
              <FieldValueRenderer :value="value" />
            </div>
          </div>
        </div>

        <!-- 独立上传文件（向后兼容） -->
        <div v-if="submission.files?.length">
          <h4 class="font-medium mb-2 text-sm">附件</h4>
          <div class="space-y-2">
            <div v-for="f in submission.files" :key="f.id" class="flex items-center gap-3 bg-slate-50 p-3 rounded">
              <span class="text-lg">{{ fileIcon(f.type) }}</span>
              <div class="flex-1 min-w-0">
                <div class="text-sm break-all">{{ f.filename || f.url.split('/').pop() }}</div>
                <div class="text-xs text-text-secondary">{{ f.type }}</div>
              </div>
              <a :href="f.url" target="_blank" class="text-sm text-primary hover:underline whitespace-nowrap">打开</a>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { Submission } from '@/types'
import { formatDate } from '@/shared/utils/format'
import { fileIcon } from '@/shared/utils/valueHelpers'
import FieldValueRenderer from './FieldValueRenderer.vue'

defineProps<{
  submission: Submission
  canDelete?: boolean
}>()

defineEmits<{
  close: []
  delete: []
}>()
</script>
