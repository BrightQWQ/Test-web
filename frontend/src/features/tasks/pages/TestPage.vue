<template>
  <div>
    <div class="flex items-center justify-between mb-2">
      <div>
        <h2 class="text-xl font-bold">
          {{ task?.title }}
        </h2>
        <p class="text-text-secondary">
          {{ task?.description }}
        </p>
      </div>
      <div class="flex items-center gap-3">
        <span
          v-if="autoSaveStatus"
          class="text-xs text-text-secondary"
        >{{ autoSaveStatus }}</span>
        <LoadingButton
          :loading="saving"
          class="text-sm px-4 py-2 rounded-lg transition-all duration-300"
          :class="saveSuccess ? 'bg-accent text-white' : 'btn-primary'"
          @click="saveDraft"
        >
          {{ saveSuccess ? '保存成功~' : '保存草稿' }}
        </LoadingButton>
        <LoadingButton
          :loading="saving"
          :disabled="!canSubmit"
          class="btn-accent text-sm"
          @click="submit"
        >
          提交结果
        </LoadingButton>
      </div>
    </div>

    <div
      v-if="pageLoading"
      class="card space-y-4"
    >
      <SkeletonCard
        v-for="n in 3"
        :key="n"
      />
    </div>
    <div
      v-else
      class="card space-y-4"
    >
      <!-- 预置媒体 -->
      <div v-if="presetMedia">
        <div class="text-sm font-medium mb-2">
          🎯 参考媒体
        </div>
        <video
          v-if="presetMedia.type?.startsWith('video/')"
          :src="fullUrl(presetMedia.url)"
          controls
          class="w-full max-h-64 rounded"
        />
        <AudioWaveform
          v-else-if="presetMedia.type?.startsWith('audio/')"
          :url="fullUrl(presetMedia.url)"
          class="w-full"
        />
      </div>

      <DynamicForm
        v-if="fields.length"
        v-model="formData"
        :fields="fields"
      />
      <p
        v-else
        class="text-text-secondary"
      >
        该任务暂无表单配置
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, computed } from 'vue'
import { useRoute } from 'vue-router'
import DynamicForm, { type FormFieldConfig } from '@/features/forms/components/DynamicForm.vue'
import LoadingButton from '@/shared/ui/LoadingButton.vue'
import SkeletonCard from '@/shared/ui/SkeletonCard.vue'
import AudioWaveform from '@/shared/ui/AudioWaveform.vue'
import { taskApi, submissionApi } from '@/api'
import { logger } from '@/shared/utils/logger'
import type { TestTask, Submission } from '@/types'

const route = useRoute()
const taskId = computed(() => Number(route.params.taskId))

const task = ref<TestTask | null>(null)
const fields = ref<FormFieldConfig[]>([])
const formData = ref<Record<string, any>>({})
const submission = ref<Submission | null>(null)
const saving = ref(false)
const pageLoading = ref(true)
const autoSaveStatus = ref('')
const saveSuccess = ref(false)
let saveSuccessTimer: ReturnType<typeof setTimeout> | null = null

const presetMedia = computed(() => task.value?.template?.preset_media || null)

function fullUrl(url: string): string {
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
}

const canSubmit = computed(() => {
  if (!fields.value.length) return false
  return fields.value
    .filter(f => f.required)
    .every(f => {
      const v = formData.value[f.key]
      return v !== undefined && v !== '' && v !== null && v !== false
    })
})

onMounted(async () => {
  try {
    const { data } = await taskApi.get(taskId.value)
    task.value = data
    fields.value = (data.template?.schema as FormFieldConfig[]) || []

    try {
      const { data: sub } = await submissionApi.getMine(taskId.value)
      submission.value = sub
      formData.value = { ...sub.data }
    } catch {
      // 没有草稿，从空开始
    }
  } finally {
    pageLoading.value = false
  }
})

let autoSaveTimer: ReturnType<typeof setTimeout> | null = null
let skipNextAutoSave = false
watch(formData, () => {
  if (skipNextAutoSave) {
    skipNextAutoSave = false
    return
  }
  logger.debug('[TestView] formData changed', { formData: JSON.parse(JSON.stringify(formData.value)) })
  autoSaveStatus.value = '待保存...'
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
  autoSaveTimer = setTimeout(() => {
    saveDraft(true)
  }, 2000)
}, { deep: true })

onUnmounted(() => {
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
  saving.value = false
})

async function saveDraft(silent = false): Promise<boolean> {
  if (!taskId.value) return false
  saving.value = true
  const timeout = setTimeout(() => {
    saving.value = false
    if (!silent) alert('保存超时，请检查网络后重试')
  }, 30000)
  try {
    const payload = {
      task_id: taskId.value,
      data: formData.value,
      status: 'draft' as const,
    }
    if (submission.value) {
      try {
        const { data } = await submissionApi.update(submission.value.id, payload)
        submission.value = data
        // 同步更新 formData，避免后续自动保存使用过时的文件路径覆盖后端处理结果
        if (JSON.stringify(formData.value) !== JSON.stringify(data.data)) {
          skipNextAutoSave = true
          formData.value = { ...data.data }
        }
      } catch (e: any) {
        // 404 说明 submission 已被删除，重置后重新创建
        if (e.response?.status === 404) {
          submission.value = null
          const { data } = await submissionApi.create(payload)
          submission.value = data
        } else {
          throw e
        }
      }
    } else {
      const { data } = await submissionApi.create(payload)
      submission.value = data
    }
    if (!silent) {
      autoSaveStatus.value = '已保存'
      saveSuccess.value = true
      if (saveSuccessTimer) clearTimeout(saveSuccessTimer)
      saveSuccessTimer = setTimeout(() => {
        saveSuccess.value = false
      }, 3000)
    }
    return true
  } catch (e: any) {
    const msg = e.response?.data?.detail || '保存失败'
    if (!silent) alert(msg)
    return false
  } finally {
    clearTimeout(timeout)
    saving.value = false
  }
}

async function submit() {
  if (!confirm('确认提交？')) return
  saving.value = true
  try {
    const ok = await saveDraft(true)
    if (!ok || !submission.value) {
      alert('保存失败，无法提交')
      return
    }
    await submissionApi.update(submission.value.id, {
      status: 'submitted',
      data: formData.value,
    })

    if (task.value?.repeatable) {
      // 可重复任务：清空表单，准备下一轮
      submission.value = null
      formData.value = {}
    }

    alert('提交成功')
  } catch (e: any) {
    alert(e.response?.data?.detail || '提交失败')
  } finally {
    saving.value = false
  }
}
</script>
