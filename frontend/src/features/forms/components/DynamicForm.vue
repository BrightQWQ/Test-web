<template>
  <div
    ref="containerRef"
    class="space-y-6"
  >
    <!-- 遍历字段配置，根据 type 动态渲染对应组件 -->
    <div
      v-for="field in fields"
      :key="field.id"
      class="form-field space-y-1"
    >
      <component
        :is="getComponent(field.type)"
        v-model="formData[field.key]"
        :label="field.label"
        :required="field.required"
        :placeholder="field.placeholder"
        :description="field.description"
        :options="field.options"
        :min="field.min"
        :max="field.max"
        :file-type="field.type === 'audio' ? 'audio' : field.type === 'video' ? 'video' : undefined"
        :preset-file="field.type === 'preset_media' ? field.presetFile : undefined"
        :prompt-text="field.promptText"
        :linked-prompt-key="field.linkedPromptKey"
        :disabled="disabled"
        :form-data="formData"
        :fields="fields"
        :field-key="field.key"
      />
    </div>
    <slot />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import TextField from './fields/TextField.vue'
import TextareaField from './fields/TextareaField.vue'
import RatingField from './fields/RatingField.vue'
import SelectField from './fields/SelectField.vue'
import FileUploadField from './fields/FileUploadField.vue'
import TimelineField from './fields/TimelineField.vue'
import QwenField from './fields/QwenField.vue'
import GeminiField from './fields/GeminiField.vue'
import PromptPreviewField from './fields/PromptPreviewField.vue'
import PresetMediaField from './fields/PresetMediaField.vue'
import LyriaField from './fields/LyriaField.vue'
import ChatField from './fields/ChatField.vue'
import VideoEditorField from './fields/VideoEditorField.vue'
import type { Component } from 'vue'

/** 表单字段配置接口 */
export interface FormFieldConfig {
  id: string
  type: string
  key: string
  label: string
  required?: boolean
  placeholder?: string
  description?: string
  options?: string[]
  min?: number
  max?: number
  presetFile?: { url: string; type: string; filename: string }
  promptText?: string
  linkedPromptKey?: string
}

const props = defineProps<{
  fields: FormFieldConfig[]
  modelValue: Record<string, any>
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: Record<string, any>]
}>()

const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

watch(() => props.fields.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('.form-field', {
      opacity: 0,
      y: 20,
      stagger: 0.08,
      duration: 0.4,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})

/** 双向绑定的表单数据对象 */
const formData = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

/** 字段类型到组件的映射表 */
const componentMap: Record<string, Component> = {
  text: TextField,
  textarea: TextareaField,
  rating: RatingField,
  select: SelectField,
  audio: FileUploadField,
  video: FileUploadField,
  timeline: TimelineField,
  qwen: QwenField,
  gemini: GeminiField,
  prompt: PromptPreviewField,
  preset_media: PresetMediaField,
  lyria: LyriaField,
  chat: ChatField,
  video_editor: VideoEditorField,
}

/** 根据字段类型返回对应的 Vue 组件 */
function getComponent(type: string) {
  return componentMap[type] || TextField
}
</script>
