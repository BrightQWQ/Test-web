<template>
  <div class="space-y-2">
    <label
      v-if="label"
      class="block text-sm font-medium text-text-primary"
    >
      {{ label }}
      <span
        v-if="required"
        class="text-red-500"
      >*</span>
    </label>

    <!-- 对话列表：每组包含用户提问和 AI 回复 -->
    <div class="space-y-3">
      <div
        v-for="(item, idx) in messages"
        :key="idx"
        class="chat-group space-y-2 p-3 bg-slate-50 rounded-lg border border-slate-100"
      >
        <div class="flex items-center justify-between">
          <span class="text-xs font-medium text-text-secondary">对话 {{ idx + 1 }}</span>
          <!-- 删除该组对话（至少保留一组） -->
          <button
            v-if="messages.length > 1 && !disabled"
            type="button"
            class="text-xs text-red-500 hover:underline"
            @click="removeGroup(idx)"
          >
            删除
          </button>
        </div>
        <!-- 用户提问输入 -->
        <div>
          <label class="block text-xs text-text-secondary mb-1">用户</label>
          <input
            v-model="item.user"
            :disabled="disabled"
            class="input text-sm"
            placeholder="输入问题..."
          >
        </div>
        <!-- AI 回复输入 -->
        <div>
          <label class="block text-xs text-text-secondary mb-1">AI</label>
          <textarea
            v-model="item.ai"
            :disabled="disabled"
            rows="2"
            class="input text-sm resize-none"
            placeholder="AI 回复..."
          />
        </div>
      </div>

      <!-- 添加一组新的对话 -->
      <button
        v-if="!disabled"
        type="button"
        class="btn-primary text-sm w-full"
        @click="addGroup"
      >
        + 添加对话
      </button>
    </div>

    <p
      v-if="description"
      class="text-xs text-text-secondary"
    >
      {{ description }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue'
import { gsap } from 'gsap'

interface ChatMessage {
  user: string
  ai: string
}

const props = defineProps<{
  modelValue?: ChatMessage[]
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: ChatMessage[]]
}>()

const messages = computed({
  get: () => props.modelValue || [{ user: '', ai: '' }],
  set: (val) => emit('update:modelValue', val),
})

watch(() => messages.value.length, async (newLen, oldLen) => {
  if (typeof oldLen === 'undefined') return
  if (newLen > oldLen) {
    await nextTick()
    const items = document.querySelectorAll('.chat-group')
    const last = items[items.length - 1]
    if (last) {
      gsap.from(last, { opacity: 0, y: 16, duration: 0.35, ease: 'power2.out' })
    }
  }
})

function addGroup() {
  messages.value = [...messages.value, { user: '', ai: '' }]
}

function removeGroup(idx: number) {
  const items = document.querySelectorAll('.chat-group')
  const el = items[idx] as HTMLElement | undefined
  if (el) {
    gsap.to(el, {
      opacity: 0,
      x: -20,
      height: 0,
      marginBottom: 0,
      paddingTop: 0,
      paddingBottom: 0,
      duration: 0.25,
      ease: 'power2.in',
      onComplete: () => {
        const next = [...messages.value]
        next.splice(idx, 1)
        messages.value = next
      }
    })
  } else {
    const next = [...messages.value]
    next.splice(idx, 1)
    messages.value = next
  }
}
</script>
