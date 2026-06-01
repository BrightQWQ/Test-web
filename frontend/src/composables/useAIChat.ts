import { ref, nextTick } from 'vue'
import { uploadApi } from '@/api'
import type { AIGenerationRequest, AIGenerationStatus } from '@/types'

export interface ChatAttachment {
  name: string
  url: string
  type: string
  icon: string
}

export interface AIPollResult {
  content?: string
  model?: string
  error?: string
}

export interface AIChatAPI {
  generate: (payload: AIGenerationRequest) => Promise<{ data: { job_id: string } }>
  getStatus: (jobId: string) => Promise<{ data: AIGenerationStatus }>
}

export function useAIChat(api: AIChatAPI) {
  const inputText = ref('')
  const generating = ref(false)
  const errorMsg = ref('')
  const chatArea = ref<HTMLElement>()
  const fileInput = ref<HTMLInputElement | null>(null)
  const manualAttachments = ref<ChatAttachment[]>([])

  function fullUrl(url: string): string {
    if (url.startsWith('http')) return url
    return window.location.origin + url
  }

  function scrollToBottom() {
    nextTick(() => {
      if (chatArea.value) {
        chatArea.value.scrollTop = chatArea.value.scrollHeight
      }
    })
  }

  function autoResize(e: Event) {
    const target = e.target as HTMLTextAreaElement
    target.style.height = 'auto'
    target.style.height = Math.min(target.scrollHeight, 120) + 'px'
  }

  function handleEnter(callback: () => void) {
    return (e: KeyboardEvent) => {
      if (!e.shiftKey) {
        e.preventDefault()
        callback()
      }
    }
  }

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

  function removeManualAttachment(idx: number) {
    manualAttachments.value.splice(idx, 1)
  }

  async function pollStatus(jobId: string, maxAttempts = 60): Promise<AIPollResult> {
    for (let i = 0; i < maxAttempts; i++) {
      await new Promise((r) => setTimeout(r, 1000))
      const { data } = await api.getStatus(jobId)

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

  function resetTextarea() {
    nextTick(() => {
      const textarea = document.querySelector('textarea')
      if (textarea) textarea.style.height = 'auto'
    })
  }

  return {
    inputText,
    generating,
    errorMsg,
    chatArea,
    fileInput,
    manualAttachments,
    fullUrl,
    scrollToBottom,
    autoResize,
    handleEnter,
    handleFileSelect,
    removeManualAttachment,
    pollStatus,
    resetTextarea,
  }
}
