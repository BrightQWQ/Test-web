<template>
  <div class="flex flex-col border border-slate-200 rounded-xl bg-white overflow-hidden" style="min-height: 320px;">
    <!-- 头部：模型标识 -->
    <div class="flex items-center gap-2 px-4 py-3 border-b border-slate-100 bg-slate-50/50">
      <span class="text-lg">✨</span>
      <span class="text-sm font-semibold text-text-primary">Gemini</span>
      <span v-if="promptRule" class="ml-2 text-xs text-accent bg-accent/10 px-2 py-0.5 rounded-full truncate max-w-[150px]" :title="promptRule">
        已关联 Prompt 规则
      </span>
    </div>

    <!-- 手动上传附件列表 -->
    <div v-if="manualAttachments.length > 0" class="px-4 py-2 border-b border-slate-100">
      <div class="flex flex-wrap gap-2">
        <div
          v-for="(file, idx) in manualAttachments"
          :key="idx"
          class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-primary bg-primary/5 text-primary text-xs"
        >
          <span>{{ file.icon }}</span>
          <span class="truncate max-w-[120px]">{{ file.name }}</span>
          <button type="button" class="hover:text-red-500 ml-0.5" @click="removeManualAttachment(idx)">×</button>
        </div>
      </div>
    </div>

    <!-- 对话区域（多轮对话累积显示） -->
    <div ref="chatArea" class="flex-1 overflow-y-auto px-4 py-4 space-y-4" style="max-height: 400px;">
      <!-- 历史对话列表 -->
      <div v-for="(msg, idx) in messages" :key="idx" class="space-y-2">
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
            {{ msg.response }}
          </div>
        </div>
      </div>

      <!-- 当前生成中 -->
      <div v-if="generating" class="flex justify-start gap-2">
        <div class="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center shrink-0">
          <span class="text-sm">✨</span>
        </div>
        <div class="bg-slate-100 rounded-2xl rounded-tl-sm px-4 py-2.5">
          <div class="flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce" style="animation-delay: 0ms"></span>
            <span class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce" style="animation-delay: 150ms"></span>
            <span class="w-1.5 h-1.5 bg-text-secondary rounded-full animate-bounce" style="animation-delay: 300ms"></span>
          </div>
        </div>
      </div>

      <!-- 错误提示 -->
      <div v-if="errorMsg" class="flex justify-center">
        <div class="text-xs text-red-500 bg-red-50 border border-red-100 rounded-lg px-3 py-2">{{ errorMsg }}</div>
      </div>

      <!-- 空状态 -->
      <div v-if="messages.length === 0 && !generating" class="flex flex-col items-center justify-center h-full text-text-secondary py-8">
        <span class="text-3xl mb-2">✨</span>
        <span class="text-sm">输入内容，开始对话</span>
        <span v-if="promptRule" class="text-xs mt-1 text-accent">已自动关联 Prompt 规则</span>
      </div>
    </div>

    <!-- 底部输入区 -->
    <div class="border-t border-slate-100 px-4 py-3 bg-white">
      <div class="flex items-end gap-2">
        <!-- 附件上传按钮 -->
        <button
          type="button"
          @click="fileInput?.click()"
          :disabled="disabled || generating"
          class="shrink-0 p-2.5 text-text-secondary hover:text-primary hover:bg-slate-50 rounded-xl transition-colors disabled:opacity-40"
          title="上传图片/视频"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"></path>
          </svg>
        </button>
        <input type="file" accept="image/*,video/*" class="hidden" ref="fileInput" @change="handleFileSelect" />

        <textarea
          v-model="inputText"
          :disabled="disabled || generating"
          rows="1"
          class="flex-1 resize-none text-sm bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary transition-all"
          placeholder="输入 Prompt，调用 Gemini 进行测试..."
          @keydown.enter.prevent="handleEnter"
          @input="autoResize"
        />
        <button
          type="button"
          @click="callGemini"
          :disabled="disabled || (!inputText.trim() && allAttachments.length === 0) || generating"
          class="shrink-0 px-4 py-2.5 bg-primary text-white text-sm font-medium rounded-xl hover:bg-primary/90 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center gap-1.5"
        >
          <svg v-if="generating" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
          </svg>
          <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"></path>
          </svg>
          {{ generating ? '生成中' : '发送' }}
        </button>
      </div>
      <p v-if="description" class="text-xs text-text-secondary mt-2">{{ description }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick } from 'vue'
import { geminiApi, uploadApi } from '@/api'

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
}>()

const emit = defineEmits<{
  'update:modelValue': [value: ChatMessage[]]
}>()

// ========== 状态 ==========
const inputText = ref('')
const generating = ref(false)
const errorMsg = ref('')
const chatArea = ref<HTMLElement>()
const fileInput = ref<HTMLInputElement | null>(null)
const manualAttachments = ref<{ name: string; url: string; type: string; icon: string }[]>([])

// ========== 计算属性 ==========

/** 从同表单字段中读取 Prompt 规则内容 */
const promptRule = computed(() => {
  if (!props.fields) return ''
  const promptField = props.fields.find((f) => f.type === 'prompt')
  if (!promptField) return ''
  // 优先从字段配置中读取 promptText
  if (promptField.promptText) return promptField.promptText
  // 其次从 formData 中读取
  const val = props.formData?.[promptField.key]
  if (typeof val === 'string') return val
  return ''
})

/** 对话消息列表 */
const messages = computed({
  get: () => props.modelValue || [],
  set: (val) => emit('update:modelValue', val),
})

/** 将相对 URL 转为完整 URL */
function fullUrl(url: string): string {
  if (url.startsWith('http')) return url
  return window.location.origin + url
}

/** 所有附件 = 手动上传 */
const allAttachments = computed(() => {
  return manualAttachments.value.map((f) => ({ url: fullUrl(f.url), type: f.type }))
})

// ========== 交互方法 ==========

/** 自动滚动对话区域到底部 */
function scrollToBottom() {
  nextTick(() => {
    if (chatArea.value) {
      chatArea.value.scrollTop = chatArea.value.scrollHeight
    }
  })
}

/** 自动调整输入框高度 */
function autoResize(e: Event) {
  const target = e.target as HTMLTextAreaElement
  target.style.height = 'auto'
  target.style.height = Math.min(target.scrollHeight, 120) + 'px'
}

/** Enter 发送，Shift+Enter 换行 */
function handleEnter(e: KeyboardEvent) {
  if (!e.shiftKey) {
    callGemini()
  }
}

/** 手动选择文件上传 */
async function handleFileSelect(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return

  try {
    const { data } = await uploadApi.upload(file)
    const icon = data.type.startsWith('image') ? '🖼️' : data.type.startsWith('video') ? '🎬' : '📎'
    manualAttachments.value.push({
      name: data.filename,
      url: data.url,
      type: data.type,
      icon,
    })
  } catch {
    errorMsg.value = '附件上传失败'
    setTimeout(() => { errorMsg.value = '' }, 3000)
  }

  if (fileInput.value) fileInput.value.value = ''
}

/** 移除手动上传的附件 */
function removeManualAttachment(idx: number) {
  manualAttachments.value.splice(idx, 1)
}

/** 调用 Gemini API */
async function callGemini() {
  if ((!inputText.value.trim() && allAttachments.value.length === 0) || generating.value) return

  const currentPrompt = inputText.value.trim() || '请分析附件内容'
  inputText.value = ''
  generating.value = true
  errorMsg.value = ''

  nextTick(() => {
    const textarea = document.querySelector('textarea')
    if (textarea) textarea.style.height = 'auto'
  })

  scrollToBottom()

  try {
    const payload: any = {
      prompt: currentPrompt,
      attachments: allAttachments.value,
    }

    // 如果同表单有 Prompt 规则，作为 system_prompt 传入
    if (promptRule.value) {
      payload.system_prompt = promptRule.value
    }

    const { data: genRes } = await geminiApi.generate(payload)
    const jobId = genRes.job_id

    // 轮询查询生成结果
    const result = await pollStatus(jobId)

    if (result.content) {
      // 追加新对话到列表
      messages.value = [
        ...messages.value,
        {
          prompt: currentPrompt,
          response: result.content,
          model: result.model || '',
        },
      ]
    } else if (result.error) {
      errorMsg.value = result.error
    }
  } catch (e: any) {
    errorMsg.value = e.response?.data?.detail || '调用失败'
  } finally {
    generating.value = false
    scrollToBottom()
  }
}

/** 轮询查询 AI 生成任务状态 */
async function pollStatus(jobId: string, maxAttempts = 60): Promise<{ content?: string; model?: string; error?: string }> {
  for (let i = 0; i < maxAttempts; i++) {
    await new Promise((r) => setTimeout(r, 1000))
    const { data } = await geminiApi.getStatus(jobId)

    if (data.status === 'completed' && data.result) {
      return {
        content: data.result.content,
        model: data.result.model,
      }
    }
    if (data.status === 'failed') {
      return { error: data.error || '生成失败' }
    }

    scrollToBottom()
  }
  return { error: '生成超时，请稍后查询' }
}
</script>
