<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-50 flex justify-end">
      <!-- 遮罩 -->
      <div
        class="absolute inset-0 bg-black/30 transition-opacity"
        @click="$emit('close')"
      />

      <!-- 抽屉主体 -->
      <div class="relative w-full max-w-2xl h-full bg-white shadow-2xl flex flex-col transition-transform duration-300 ease-out translate-x-0">
        <!-- 顶部栏：标题 + 导航 + 关闭 -->
        <div class="flex items-center justify-between px-6 py-4 border-b border-slate-100 shrink-0">
          <div class="flex items-center gap-3">
            <h3 class="text-lg font-bold">
              测试详情
            </h3>
            <span class="text-xs text-text-secondary">
              {{ currentIndex + 1 }} / {{ totalCount }}
            </span>
          </div>

          <div class="flex items-center gap-2">
            <!-- 上一个 -->
            <button
              :disabled="!hasPrev"
              class="p-1.5 rounded-lg text-text-secondary hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              title="上一个 (←)"
              @click="$emit('prev')"
            >
              <svg
                class="w-5 h-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M15 19l-7-7 7-7"
                />
              </svg>
            </button>
            <!-- 下一个 -->
            <button
              :disabled="!hasNext"
              class="p-1.5 rounded-lg text-text-secondary hover:bg-slate-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              title="下一个 (→)"
              @click="$emit('next')"
            >
              <svg
                class="w-5 h-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M9 5l7 7-7 7"
                />
              </svg>
            </button>
            <div class="w-px h-5 bg-slate-200 mx-1" />
            <button
              v-if="canDelete"
              class="p-1.5 rounded-lg text-red-500 hover:bg-red-50 transition-colors"
              title="删除"
              @click="$emit('delete')"
            >
              <svg
                class="w-5 h-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                />
              </svg>
            </button>
            <button
              class="p-1.5 rounded-lg text-text-secondary hover:bg-slate-100 transition-colors"
              title="关闭 (Esc)"
              @click="$emit('close')"
            >
              <svg
                class="w-5 h-5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>
        </div>

        <!-- 内容区 -->
        <div class="flex-1 overflow-y-auto p-6 space-y-4 min-w-0">
          <div class="bg-slate-50 rounded-xl p-4">
            <div class="grid grid-cols-2 gap-3 text-sm">
              <div><span class="text-text-secondary">用户：</span><span class="font-medium">{{ submission.user?.name || submission.user_id }}</span></div>
              <div><span class="text-text-secondary">任务ID：</span><span class="font-medium">{{ submission.task_id }}</span></div>
              <div><span class="text-text-secondary">状态：</span><span class="font-medium">{{ submission.status === 'submitted' ? '已提交' : '草稿' }}</span></div>
              <div><span class="text-text-secondary">提交时间：</span><span class="font-medium">{{ formatDate(submission.created_at) }}</span></div>
            </div>
          </div>

          <div v-if="submission.data && Object.keys(submission.data).length">
            <h4 class="font-semibold text-sm mb-3">
              表单内容
            </h4>
            <div class="space-y-4">
              <div
                v-for="(value, key) in submission.data"
                :key="key"
                class="bg-slate-50 p-4 rounded-xl"
              >
                <div class="text-sm font-semibold text-text-primary mb-3">
                  {{ key }}
                </div>
                <FieldValueRenderer :value="value" />
              </div>
            </div>
          </div>

          <div v-if="submission.files?.length">
            <h4 class="font-semibold text-sm mb-3">
              附件
            </h4>
            <div class="space-y-2">
              <div
                v-for="f in submission.files"
                :key="f.id"
                class="flex items-center gap-3 bg-slate-50 p-3 rounded"
              >
                <span class="text-lg">{{ fileIcon(f.type) }}</span>
                <div class="flex-1 min-w-0">
                  <div class="text-sm break-all">
                    {{ f.filename || (f.url ? f.url.split('/').pop() : '未命名文件') }}
                  </div>
                  <div class="text-xs text-text-secondary">
                    {{ f.type }}
                  </div>
                </div>
                <a
                  :href="f.url"
                  target="_blank"
                  class="text-sm text-primary hover:underline whitespace-nowrap"
                >打开</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import type { Submission } from '@/types'
import { formatDate } from '@/shared/utils/format'
import { fileIcon } from '@/shared/utils/valueHelpers'
import FieldValueRenderer from './FieldValueRenderer.vue'

defineProps<{
  submission: Submission
  canDelete?: boolean
  hasPrev?: boolean
  hasNext?: boolean
  currentIndex?: number
  totalCount?: number
}>()

defineEmits<{
  close: []
  delete: []
  prev: []
  next: []
}>()
</script>
