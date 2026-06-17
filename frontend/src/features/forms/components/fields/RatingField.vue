<template>
  <!-- 数字评分字段：点击星星设置评分，再次点击可取消 -->
  <div class="space-y-1">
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
    <div class="flex items-center gap-1">
      <!-- 星星按钮：点击设置评分，hover 预览高亮 -->
      <button
        v-for="n in max"
        :key="n"
        type="button"
        :disabled="disabled"
        class="text-2xl transition-colors disabled:cursor-not-allowed"
        :class="(hoverRating ? n <= hoverRating : n <= (modelValue || 0)) ? 'text-warm' : 'text-slate-200'"
        @click="setRating(n)"
        @mouseenter="hoverRating = n"
        @mouseleave="hoverRating = 0"
      >
        ★
      </button>
      <span
        v-if="modelValue"
        class="ml-2 text-sm text-text-secondary"
      >{{ modelValue }} / {{ max }}</span>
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
import { ref } from 'vue'

const props = withDefaults(defineProps<{
  modelValue?: number
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
  min?: number
  max?: number
}>(), {
  min: 1,
  max: 5,
})

const emit = defineEmits<{
  'update:modelValue': [value: number]
}>()

const hoverRating = ref(0)

function setRating(n: number) {
  if (props.disabled) return
  emit('update:modelValue', n === props.modelValue ? 0 : n)
}
</script>
