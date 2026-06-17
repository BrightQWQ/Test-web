<template>
  <div
    class="flex flex-col border border-slate-200 rounded-xl bg-white overflow-hidden"
    style="min-height: 320px;"
  >
    <!-- 头部：模型标识 -->
    <div class="flex items-center gap-2 px-4 py-3 border-b border-slate-100 bg-slate-50/50">
      <span class="text-lg">🤖</span>
      <span class="text-sm font-semibold text-text-primary">Qwen</span>
      <span
        v-if="modelName"
        class="ml-auto text-xs text-text-secondary bg-slate-100 px-2 py-0.5 rounded-full"
      >{{ modelName }}</span>
    </div>

    <!-- 引用文件区域：同表单中的视频/图片/预置媒体 -->
    <div
      v-if="referencableFiles.length > 0"
      class="px-4 py-2 border-b border-slate-100 bg-slate-50/30"
    >
      <div class="text-xs text-text-secondary mb-1.5">
        引用表单中的文件
      </div>
      <div class="flex flex-wrap gap-2">
        <label
          v-for="file in referencableFiles"
          :key="file.key"
          class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border cursor-pointer transition-colors select-none"
          :class="selectedRefs.has(file.key) ? 'border-primary bg-primary/5 text-primary' : 'border-slate-200 hover:border-slate-300 text-text-secondary'"
        >
          <input
            type="checkbox"
            class="hidden"
            :checked="selectedRefs.has(file.key)"
            @change="toggleRef(file.key)"
          >
          <span class="text-sm">{{ file.icon }}</span>
          <span class="text-xs truncate max-w-[120px]">{{ file.name }}</span>
        </label>
      </div>
    </div>

    <!-- 手动上传附件列表：显示已上传的附件，点击 × 删除单个附件 -->
    <div
      v-if="manualAttachments.length > 0"
      class="px-4 py-2 border-b border-slate-100"
    >
      <div class="flex flex-wrap gap-2">
        <div
          v-for="(file, idx) in manualAttachments"
          :key="idx"
          class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-primary bg-primary/5 text-primary text-xs"
        >
          <span>{{ file.icon }}</span>
          <span class="truncate max-w-[120px]">{{ file.name }}</span>
          <button
            type="button"
            class="hover:text-red-500 ml-0.5"
            @click="chat.removeManualAttachment(idx)"
          >
            ×
          </button>
        </div>
      </div>
    </div>

    <!-- 对话区域 -->
    <div
      ref="chatArea"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-4"
      style="max-height: 400px;"
    >
      <!-- 用户消息（右侧蓝色气泡） -->
      <div
        v-if="prompt"
        class="flex justify-end"
      >
        <div class="max-w-[80%] bg-primary text-white text-sm rounded-2xl rounded-tr-sm px-4 py-2.5 leading-relaxed whitespace-pre-wrap">
          {{ prompt }}
        </div>
      </div>

      <!-- AI 回复（左侧灰色气泡） -->
      <div
        v-if="resultContent"
        class="flex justify-start gap-2"
      >
        <div class="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center shrink-0 mt-0.5">
          <span class="text-sm">🤖</span>
        </div>
        <div class="max-w-[80%] bg-slate-100 text-text-primary text-sm rounded-2xl rounded-tl-sm px-4 py-2.5 leading-relaxed whitespace-pre-wrap">
          {{ displayResponse }}<span
            v-if="generating || displayResponse.length < resultContent.length"
            class="inline-block w-1.5 h-4 bg-text-secondary ml-0.5 align-middle animate-pulse"
          />
        </div>
      </div>

      <!-- 生成中加载动画 -->
      <div
        v-if="generating"
        class="flex justify-start gap-2"
      >
        <div class="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center shrink-0">
          <span class="text-sm">🤖</span>
        </div>
        <div class="bg-slate-100 rounded-2xl rounded-tl-sm px-4 py-2.5">
          <div class="flex items-center gap-1.5">
            <span
              class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce"
              style="animation-delay: 0ms"
            />
            <span
              class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce"
              style="animation-delay: 150ms"
            />
            <span
              class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce"
              style="animation-delay: 300ms"
            />
          </div>
        </div>
      </div>

      <!-- 错误提示 -->
      <div
        v-if="errorMsg"
        class="flex justify-center"
      >
        <div class="text-xs text-red-500 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
          {{ errorMsg }}
        </div>
      </div>

      <!-- 空状态 -->
      <div
        v-if="!prompt && !resultContent && !generating"
        class="flex flex-col items-center justify-center h-full text-text-secondary py-8"
      >
        <span class="text-3xl mb-2">🤖</span>
        <span class="text-sm">输入内容，开始对话</span>
        <span
          v-if="referencableFiles.length > 0"
          class="text-xs mt-1"
        >可引用上方勾选框中的文件一起提问</span>
      </div>
    </div>

    <!-- 底部输入区 -->
    <div class="border-t border-slate-100 px-4 py-3 bg-white">
      <div class="flex items-end gap-2">
        <!-- 附件上传按钮：点击打开文件选择器，支持图片/视频附件 -->
        <button
          type="button"
          :disabled="disabled || generating"
          class="shrink-0 p-2.5 text-text-secondary hover:text-primary hover:bg-slate-50 rounded-xl transition-colors disabled:opacity-40"
          title="上传图片/视频"
          @click="fileInput?.click()"
        >
          <svg
            class="w-5 h-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
            />
          </svg>
        </button>
        <input
          ref="fileInput"
          type="file"
          accept="image/*,video/*"
          class="hidden"
          @change="chat.handleFileSelect"
        >

        <textarea
          v-model="inputText"
          :disabled="disabled || generating"
          rows="1"
          class="flex-1 resize-none text-sm bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
          placeholder="输入 Prompt，调用 Qwen 进行测试..."
          @keydown.enter.prevent="onEnter"
          @input="chat.autoResize"
        />
        <!-- 发送按钮：调用 Qwen API 生成内容，输入为空且无附件时禁用 -->
        <button
          type="button"
          :disabled="disabled || (!inputText.trim() && allAttachments.length === 0) || generating"
          class="shrink-0 px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-xl hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center gap-1.5"
          @click="callQwen"
        >
          <svg
            v-if="generating"
            class="w-4 h-4 animate-spin"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              class="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              stroke-width="4"
            />
            <path
              class="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
            />
          </svg>
          <svg
            v-else
            class="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
            />
          </svg>
          {{ generating ? '生成中' : '发送' }}
        </button>
      </div>
      <p
        v-if="description"
        class="text-xs text-text-secondary mt-2"
      >
        {{ description }}
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { aiApi } from '@/api'
import { useAIChat } from '@/features/ai/composables/useAIChat'

/** 同表单字段配置（用于提取可引用文件） */
interface FormFieldConfig {
  id: string
  type: string
  key: string
  label: string
}

/** 可引用的文件信息 */
interface ReferencableFile {
  key: string
  name: string
  url: string
  type: string
  icon: string
}

const props = defineProps<{
  modelValue?: { prompt?: string; response?: string; model?: string }
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
  formData?: Record<string, any>
  fields?: FormFieldConfig[]
  fieldKey?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: { prompt?: string; response?: string; model?: string }]
}>()

// 通用 AI 聊天逻辑
const chat = useAIChat({ generate: aiApi.generate, getStatus: aiApi.getStatus })
const { inputText, generating, errorMsg, fileInput, manualAttachments, chatArea } = chat

// Qwen 特有状态
const prompt = ref(props.modelValue?.prompt || '')
const resultContent = ref(props.modelValue?.response || '')
const displayResponse = ref(props.modelValue?.response || '')
const modelName = ref(props.modelValue?.model || '')

onMounted(() => {
  // 已有内容直接显示，不重新打字
  displayResponse.value = resultContent.value
})

// 打字机定时器：组件卸载时必须清理，否则会持续修改已销毁组件的状态
let typewriterTimer: ReturnType<typeof setInterval> | null = null

function stopTypewriter() {
  if (typewriterTimer !== null) {
    clearInterval(typewriterTimer)
    typewriterTimer = null
  }
}

onUnmounted(() => {
  stopTypewriter()
})

// 从同表单其他字段中提取可引用的媒体
const referencableFiles = computed((): ReferencableFile[] => {
  const files: ReferencableFile[] = []
  if (!props.formData || !props.fields) return files

  for (const field of props.fields) {
    if (field.type === 'qwen') continue
    const value = props.formData[field.key]
    if (!value) continue

    if ((field.type === 'audio' || field.type === 'video' || field.type === 'file') && value.url) {
      files.push({
        key: field.key,
        name: value.filename || field.label,
        url: value.url,
        type: value.type || field.type,
        icon: value.type?.startsWith('audio') ? '🔊' : value.type?.startsWith('video') ? '🎬' : value.type?.startsWith('image') ? '🖼️' : '📎',
      })
    }

    if (field.type === 'video_editor' && value.video?.url) {
      files.push({
        key: field.key,
        name: value.video.filename || field.label,
        url: value.video.url,
        type: value.video.type || 'video/mp4',
        icon: '🎬',
      })
    }

    if (field.type === 'preset_media' && value.url) {
      files.push({
        key: field.key,
        name: value.filename || field.label,
        url: value.url,
        type: value.type || 'video',
        icon: value.type?.startsWith('audio') ? '🔊' : value.type?.startsWith('video') ? '🎬' : '🖼️',
      })
    }
  }
  return files
})

/** 当前选中的引用字段 keys，保存于 formData[fieldKey + '_refs'] */
const selectedRefs = computed({
  get: () => {
    const val = props.formData?.[props.fieldKey + '_refs']
    return new Set(Array.isArray(val) ? val : [])
  },
  set: (val: Set<string>) => {
    if (props.formData && props.fieldKey) {
      props.formData[props.fieldKey + '_refs'] = Array.from(val)
    }
  },
})

// 所有附件 = 手动上传 + 引用的表单文件
const allAttachments = computed(() => {
  const attachments: { url: string; type: string }[] = []
  for (const f of manualAttachments.value) {
    attachments.push({ url: chat.fullUrl(f.url), type: f.type })
  }
  for (const key of selectedRefs.value) {
    const file = referencableFiles.value.find((f) => f.key === key)
    if (file) attachments.push({ url: chat.fullUrl(file.url), type: file.type })
  }
  return attachments
})

function toggleRef(key: string) {
  const next = new Set(selectedRefs.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  selectedRefs.value = next
}

const onEnter = chat.handleEnter(callQwen)

async function callQwen() {
  if ((!inputText.value.trim() && allAttachments.value.length === 0) || generating.value) return

  prompt.value = inputText.value.trim() || '请分析附件内容'
  inputText.value = ''
  generating.value = true
  errorMsg.value = ''
  resultContent.value = ''
  modelName.value = ''

  chat.resetTextarea()
  chat.scrollToBottom()

  try {
    const { data: genRes } = await aiApi.generate({
      prompt: prompt.value,
      attachments: allAttachments.value,
    })
    const result = await chat.pollStatus(genRes.job_id)

    if (result.content) {
      resultContent.value = result.content
      modelName.value = result.model || ''
      emit('update:modelValue', {
        prompt: prompt.value,
        response: result.content,
        model: result.model,
      })
      // 打字机效果
      stopTypewriter()
      displayResponse.value = ''
      let i = 0
      const text = result.content
      typewriterTimer = setInterval(() => {
        displayResponse.value += text[i]
        i++
        chat.scrollToBottom()
        if (i >= text.length) stopTypewriter()
      }, 18)
    } else if (result.error) {
      errorMsg.value = result.error
    }
  } catch (e: any) {
    errorMsg.value = e.response?.data?.detail || '调用失败'
  } finally {
    generating.value = false
    chat.scrollToBottom()
  }
}
</script>
