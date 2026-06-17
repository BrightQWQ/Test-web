<template>
  <div
    class="flex flex-col border border-slate-200 rounded-xl bg-white overflow-hidden"
    style="min-height: 320px;"
  >
    <!-- 头部：模型标识 + Prompt 关联选择 -->
    <div class="px-4 py-3 border-b border-slate-100 bg-slate-50/50 space-y-2">
      <div class="flex items-center gap-2">
        <span class="text-lg">✨</span>
        <span class="text-sm font-semibold text-text-primary">Gemini</span>
        <span
          v-if="activePromptLabel"
          class="ml-2 text-xs text-accent bg-accent/10 px-2 py-0.5 rounded-full truncate max-w-[150px]"
          :title="activePromptLabel"
        >
          {{ activePromptLabel }}
        </span>
      </div>

      <!-- Prompt 关联选择：列出同表单所有 prompt 字段，可单选或不关联 -->
      <div
        v-if="allPromptFields.length > 0"
        class="flex flex-wrap items-center gap-1.5"
      >
        <span class="text-xs text-text-secondary mr-1">关联 Prompt：</span>
        <label
          v-for="promptField in allPromptFields"
          :key="promptField.key"
          class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs cursor-pointer transition-colors select-none"
          :class="selectedPromptKey === promptField.key ? 'border-accent bg-accent/10 text-accent' : 'border-slate-200 text-text-secondary hover:border-primary/50'"
        >
          <input
            v-model="selectedPromptKey"
            type="radio"
            :value="promptField.key"
            class="hidden"
          >
          <span class="truncate max-w-[100px]">{{ promptField.label }}</span>
        </label>
        <label
          class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs cursor-pointer transition-colors select-none"
          :class="selectedPromptKey === '' ? 'border-slate-400 bg-slate-100 text-text-primary' : 'border-slate-200 text-text-secondary hover:border-primary/50'"
        >
          <input
            v-model="selectedPromptKey"
            type="radio"
            value=""
            class="hidden"
          >
          <span>不关联</span>
        </label>
      </div>

      <!-- 关联媒体选择：列出同表单所有媒体字段，可多选 -->
      <div
        v-if="allMediaFields.length > 0"
        class="flex flex-wrap items-center gap-1.5 mt-2"
      >
        <span class="text-xs text-text-secondary mr-1">关联媒体：</span>
        <label
          v-for="mediaField in allMediaFields"
          :key="mediaField.key"
          class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs cursor-pointer transition-colors select-none"
          :class="selectedMediaKeys.includes(mediaField.key) ? 'border-primary bg-primary/10 text-primary' : 'border-slate-200 text-text-secondary hover:border-primary/50'"
        >
          <input
            type="checkbox"
            :checked="selectedMediaKeys.includes(mediaField.key)"
            class="hidden"
            @change="toggleMediaKey(mediaField.key)"
          >
          <span class="truncate max-w-[100px]">{{ mediaField.label }}</span>
        </label>
      </div>
    </div>

    <!-- 附件列表：关联媒体 + 手动上传 -->
    <div
      v-if="allAttachments.length > 0"
      class="px-4 py-2 border-b border-slate-100"
    >
      <div class="flex flex-wrap gap-2">
        <!-- 关联媒体 -->
        <div
          v-for="(file, idx) in linkedAttachments"
          :key="'linked-' + idx"
          class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-accent bg-accent/5 text-accent text-xs"
        >
          <span>{{ fileIcon(file.type) }}</span>
          <span class="truncate max-w-[120px]">{{ file.label }}</span>
          <button
            type="button"
            class="hover:text-red-500 ml-0.5"
            @click="toggleMediaKey(file.fieldKey)"
          >
            ×
          </button>
        </div>
        <!-- 手动上传 -->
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

    <!-- 对话区域（多轮对话累积显示） -->
    <div
      ref="chatArea"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-4"
      style="max-height: 400px;"
    >
      <!-- 历史对话列表 -->
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        class="space-y-2"
      >
        <!-- 用户消息（右侧蓝色气泡） -->
        <div class="flex justify-end">
          <div class="max-w-[80%] bg-primary text-white text-sm rounded-2xl rounded-tr-sm px-4 py-2.5 leading-relaxed whitespace-pre-wrap">
            {{ msg.prompt }}
          </div>
        </div>

        <!-- AI 回复（左侧灰色气泡） -->
        <div class="flex justify-start gap-2">
          <div class="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center shrink-0 mt-0.5">
            <span class="text-sm">✨</span>
          </div>
          <div class="max-w-[80%] bg-slate-100 text-text-primary text-sm rounded-2xl rounded-tl-sm px-4 py-2.5 leading-relaxed whitespace-pre-wrap">
            {{ displayMessages[idx]?.response || msg.response }}<span
              v-if="idx === messages.length - 1 && (generating || (displayMessages[idx] && displayMessages[idx].response.length < msg.response.length))"
              class="inline-block w-1.5 h-4 bg-text-secondary ml-0.5 align-middle animate-pulse"
            />
          </div>
        </div>
      </div>

      <!-- 当前生成中 -->
      <div
        v-if="generating"
        class="flex justify-start gap-2"
      >
        <div class="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center shrink-0">
          <span class="text-sm">✨</span>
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
        v-if="messages.length === 0 && !generating"
        class="flex flex-col items-center justify-center h-full text-text-secondary py-8"
      >
        <span class="text-3xl mb-2">✨</span>
        <span class="text-sm">输入内容，开始对话</span>
        <span
          v-if="activePromptLabel"
          class="text-xs mt-1 text-accent"
        >已关联 {{ activePromptLabel }}</span>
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
          placeholder="输入 Prompt，调用 Gemini 进行测试..."
          @keydown.enter.prevent="onEnter"
          @input="chat.autoResize"
        />
        <!-- 发送按钮：调用 Gemini API 生成内容，输入为空且无附件时禁用 -->
        <button
          type="button"
          :disabled="disabled || (!inputText.trim() && allAttachments.length === 0) || generating"
          class="shrink-0 px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-xl hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center gap-1.5"
          @click="callGemini"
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
import { geminiApi } from '@/api'
import { useAIChat } from '@/features/ai/composables/useAIChat'

interface FormFieldConfig {
  id: string
  type: string
  key: string
  label: string
  promptText?: string
}

interface ChatMessage {
  prompt: string
  response: string
  model: string
}

interface FormFieldConfig {
  id: string
  type: string
  key: string
  label: string
  promptText?: string
}

const props = defineProps<{
  modelValue?: ChatMessage[]
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
  formData?: Record<string, any>
  fields?: FormFieldConfig[]
  fieldKey?: string
  linkedPromptKey?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: ChatMessage[]]
}>()

// 通用 AI 聊天逻辑
const chat = useAIChat({ generate: geminiApi.generate, getStatus: geminiApi.getStatus })
const { inputText, generating, errorMsg, fileInput, manualAttachments } = chat

// 对话消息列表
const messages = computed({
  get: () => props.modelValue || [],
  set: (val) => emit('update:modelValue', val),
})

// 打字机显示内容（每条消息独立）
const displayMessages = ref<Array<{ prompt: string; response: string; model: string }>>([])

// 追踪所有正在运行的打字机定时器，组件卸载时统一清理
const typewriterTimers = new Set<ReturnType<typeof setInterval>>()

function clearAllTypewriters() {
  for (const timer of typewriterTimers) {
    clearInterval(timer)
  }
  typewriterTimers.clear()
}

onUnmounted(() => {
  clearAllTypewriters()
})

onMounted(() => {
  // 已有消息直接显示完整内容
  displayMessages.value = messages.value.map((m) => ({ ...m }))

  // 自动应用模板预设的 prompt 关联（仅当用户未做过选择时）
  if (props.linkedPromptKey && props.fieldKey && props.formData) {
    const savedKey = props.formData[props.fieldKey + '_prompt']
    if (savedKey === undefined) {
      props.formData[props.fieldKey + '_prompt'] = props.linkedPromptKey
    }
  }
})

/** 同表单中所有 prompt 类型字段 */
const allPromptFields = computed(() => {
  return (props.fields || []).filter((f) => f.type === 'prompt')
})

/** 当前 Gemini 字段关联的 prompt 字段 key，保存于 formData[fieldKey + '_prompt'] */
const selectedPromptKey = computed({
  get: () => props.formData?.[props.fieldKey + '_prompt'] as string | undefined,
  set: (val) => {
    if (props.formData && props.fieldKey) {
      props.formData[props.fieldKey + '_prompt'] = val
    }
  },
})

/** 根据用户选择或向后兼容逻辑，获取最终生效的 Prompt 内容 */
const promptRule = computed(() => {
  if (!props.fields) return ''

  // 用户已做选择
  if (props.fieldKey && props.formData) {
    const savedKey = props.formData[props.fieldKey + '_prompt']
    if (savedKey !== undefined) {
      if (savedKey === '') return '' // 用户明确选择不关联
      const selectedField = props.fields.find((f) => f.key === savedKey)
      if (selectedField) {
        const val = props.formData[savedKey]
        if (typeof val === 'string') return val
        if (selectedField.promptText) return selectedField.promptText
        return ''
      }
      return ''
    }
  }

  // 向后兼容：未做选择时，自动关联第一个 prompt
  const promptField = props.fields.find((f) => f.type === 'prompt')
  if (!promptField) return ''
  const val = props.formData?.[promptField.key]
  if (typeof val === 'string') return val
  if (promptField.promptText) return promptField.promptText
  return ''
})

/** 当前生效的 prompt 字段标签，用于 UI 展示 */
const activePromptLabel = computed(() => {
  if (!props.fields) return ''

  // 用户已做选择
  if (props.fieldKey && props.formData) {
    const savedKey = props.formData[props.fieldKey + '_prompt']
    if (savedKey !== undefined) {
      if (savedKey === '') return ''
      const selectedField = props.fields.find((f) => f.key === savedKey)
      return selectedField ? selectedField.label : ''
    }
  }

  // 向后兼容：未做选择时，显示第一个 prompt 的标签
  const promptField = props.fields.find((f) => f.type === 'prompt')
  return promptField ? promptField.label : ''
})

/** 同表单中所有媒体类型字段（视频/文件/音频/视频编辑器） */
const allMediaFields = computed(() => {
  return (props.fields || []).filter((f) =>
    ['video', 'file', 'audio', 'video_editor'].includes(f.type)
  )
})

/** 当前选中的媒体字段 keys，保存于 formData[fieldKey + '_media'] */
const selectedMediaKeys = computed({
  get: () => {
    const val = props.formData?.[props.fieldKey + '_media']
    return Array.isArray(val) ? val : []
  },
  set: (val) => {
    if (props.formData && props.fieldKey) {
      props.formData[props.fieldKey + '_media'] = val
    }
  },
})

/** 关联字段提取的附件 */
const linkedAttachments = computed(() => {
  const result: { url: string; type: string; label: string; fieldKey: string }[] = []
  for (const key of selectedMediaKeys.value) {
    const val = props.formData?.[key]
    if (!val) continue
    const field = props.fields?.find((f) => f.key === key)
    const label = field?.label || key
    if (val.url && val.type) {
      result.push({ url: chat.fullUrl(val.url), type: val.type, label, fieldKey: key })
    } else if (val.video?.url && val.video?.type) {
      result.push({ url: chat.fullUrl(val.video.url), type: val.video.type, label, fieldKey: key })
    }
  }
  return result
})

/** 所有附件 = 关联媒体 + 手动上传 */
const allAttachments = computed(() => {
  const linked = linkedAttachments.value.map((f) => ({ url: f.url, type: f.type }))
  const manual = manualAttachments.value.map((f) => ({ url: chat.fullUrl(f.url), type: f.type }))
  return [...linked, ...manual]
})

function toggleMediaKey(key: string) {
  const current = [...selectedMediaKeys.value]
  const idx = current.indexOf(key)
  if (idx >= 0) {
    current.splice(idx, 1)
  } else {
    current.push(key)
  }
  selectedMediaKeys.value = current
}

function fileIcon(type: string): string {
  if (!type) return '📎'
  if (type.startsWith('image/')) return '🖼️'
  if (type.startsWith('video/')) return '🎬'
  if (type.startsWith('audio/')) return '🔊'
  return '📎'
}

const onEnter = chat.handleEnter(callGemini)

async function callGemini() {
  if ((!inputText.value.trim() && allAttachments.value.length === 0) || generating.value) return

  const currentPrompt = inputText.value.trim() || '请分析附件内容'
  inputText.value = ''
  generating.value = true
  errorMsg.value = ''

  chat.resetTextarea()
  chat.scrollToBottom()

  try {
    const payload: any = {
      prompt: currentPrompt,
      attachments: allAttachments.value,
    }
    if (promptRule.value) {
      payload.system_prompt = promptRule.value
    }

    const { data: genRes } = await geminiApi.generate(payload)
    const result = await chat.pollStatus(genRes.job_id)

    if (result.content) {
      const newMsg = {
        prompt: currentPrompt,
        response: result.content,
        model: result.model || '',
      }
      messages.value = [...messages.value, newMsg]

      // 打字机效果（仅最新一条）
      const displayMsg = { prompt: currentPrompt, response: '', model: result.model || '' }
      displayMessages.value.push(displayMsg)
      let i = 0
      const text = result.content
      const timer = setInterval(() => {
        displayMsg.response += text[i]
        i++
        chat.scrollToBottom()
        if (i >= text.length) {
          clearInterval(timer)
          typewriterTimers.delete(timer)
        }
      }, 18)
      typewriterTimers.add(timer)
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
