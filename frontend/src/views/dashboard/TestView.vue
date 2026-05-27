<template>
  <div>
    <div class="flex items-center justify-between mb-2">
      <div>
        <h2 class="text-xl font-bold">{{ task?.title }}</h2>
        <p class="text-text-secondary">{{ task?.description }}</p>
      </div>
      <div class="flex items-center gap-3">
        <span v-if="autoSaveStatus" class="text-xs text-text-secondary">{{ autoSaveStatus }}</span>
        <button
          @click="saveDraft"
          :disabled="saving"
          class="text-sm px-4 py-2 rounded-lg transition-all duration-300"
          :class="saveSuccess ? 'bg-accent text-white' : 'btn-primary'"
        >
          {{ saveSuccess ? '保存成功~' : '保存草稿' }}
        </button>
        <button @click="submit" :disabled="saving || !canSubmit" class="btn-accent text-sm">提交结果</button>
      </div>
    </div>

    <div class="card space-y-4">
      <!-- 预置媒体 -->
      <div v-if="presetMedia">
        <div class="text-sm font-medium mb-2">🎯 参考媒体</div>
        <video v-if="presetMedia.type?.startsWith('video/')" :src="fullUrl(presetMedia.url)" controls class="w-full max-h-64 rounded" />
        <audio v-else-if="presetMedia.type?.startsWith('audio/')" :src="fullUrl(presetMedia.url)" controls class="w-full" />
      </div>

      <DynamicForm v-if="fields.length" :fields="fields" v-model="formData" />
      <p v-else class="text-text-secondary">该任务暂无表单配置</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRoute } from 'vue-router'
import DynamicForm, { type FormFieldConfig } from '@/components/forms/DynamicForm.vue'
import { taskApi, submissionApi } from '@/api'
import type { TestTask, Submission } from '@/types'

const route = useRoute()
const taskId = computed(() => Number(route.params.taskId))

const task = ref<TestTask | null>(null)
const fields = ref<FormFieldConfig[]>([])
const formData = ref<Record<string, any>>({})
const submission = ref<Submission | null>(null)
const saving = ref(false)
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
  const { data } = await taskApi.get(taskId.value)
  task.value = data
  fields.value = (data.template?.schema as FormFieldConfig[]) || []

  try {
    const { data: sub } = await submissionApi.getMine(taskId.value)
    // 可重复任务且已提交过：清空表单，准备新的提交
    if (task.value?.repeatable && sub.status === 'submitted') {
      submission.value = null
      formData.value = {}
    } else {
      submission.value = sub
      formData.value = { ...sub.data }
    }
  } catch {
    // 没有提交记录，从空开始
  }
})

let autoSaveTimer: ReturnType<typeof setTimeout> | null = null
watch(formData, () => {
  autoSaveStatus.value = '待保存...'
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
  autoSaveTimer = setTimeout(() => {
    saveDraft(true)
  }, 2000)
}, { deep: true })

async function saveDraft(silent = false): Promise<boolean> {
  if (!taskId.value) return false
  saving.value = true
  try {
    const payload = {
      task_id: taskId.value,
      data: formData.value,
      status: 'draft' as const,
    }
    if (submission.value) {
      const { data } = await submissionApi.update(submission.value.id, payload)
      submission.value = data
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
    saving.value = false
  }
}

async function submit() {
  if (!confirm('确认提交？')) return
  saving.value = true
  try {
    if (task.value?.repeatable) {
      // 可重复任务：每次提交创建新记录
      const { data } = await submissionApi.create({
        task_id: taskId.value,
        data: formData.value,
        status: 'submitted' as const,
      })
      submission.value = data
    } else {
      // 不可重复任务：更新现有记录
      const ok = await saveDraft(true)
      if (!ok || !submission.value) {
        alert('保存失败，无法提交')
        return
      }
      await submissionApi.update(submission.value.id, {
        status: 'submitted',
        data: formData.value,
      })
    }
    alert('提交成功')
  } catch (e: any) {
    alert(e.response?.data?.detail || '提交失败')
  } finally {
    saving.value = false
  }
}
</script>
