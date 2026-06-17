<template>
  <div
    v-if="shouldShow"
    class="space-y-2"
  >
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

    <div class="bg-slate-50 border border-slate-200 rounded-lg p-4 space-y-3">
      <!-- 时间标记行：时间输入 + 说明输入 + 删除按钮 -->
      <div
        v-for="(mark, idx) in marks"
        :key="idx"
        class="flex items-center gap-3"
      >
        <!-- 时间点输入：格式为 00:00:00 或 MM:SS -->
        <input
          :value="mark.time"
          type="text"
          placeholder="00:00:00"
          :disabled="disabled"
          class="input w-28 text-sm"
          @input="updateMark(idx, 'time', ($event.target as HTMLInputElement).value)"
        >
        <!-- 标记说明输入：描述该时间点的含义 -->
        <input
          :value="mark.label"
          type="text"
          placeholder="标记说明"
          :disabled="disabled"
          class="input flex-1 text-sm"
          @input="updateMark(idx, 'label', ($event.target as HTMLInputElement).value)"
        >
        <!-- 删除该时间标记 -->
        <button
          v-if="!disabled"
          class="text-red-500 text-sm hover:underline"
          @click="removeMark(idx)"
        >
          删除
        </button>
      </div>

      <!-- 添加新的时间标记 -->
      <button
        v-if="!disabled"
        type="button"
        class="text-sm text-primary hover:underline"
        @click="addMark"
      >
        + 添加时间点
      </button>

      <p
        v-if="!marks.length"
        class="text-sm text-text-secondary"
      >
        暂无时间标记
      </p>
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
import { computed } from 'vue'

interface TimelineMark {
  time: string
  label: string
}

const props = defineProps<{
  modelValue?: TimelineMark[]
  label?: string
  required?: boolean
  description?: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: TimelineMark[]]
}>()

const marks = computed({
  get: () => props.modelValue || [],
  set: (val) => emit('update:modelValue', val),
})

// 查看模式下，若所有标记均为空则不显示该字段
const shouldShow = computed(() => {
  if (!props.disabled) return true
  return marks.value.some((m) => m.time?.trim() || m.label?.trim())
})

function addMark() {
  marks.value = [...marks.value, { time: '', label: '' }]
}

function updateMark(idx: number, field: 'time' | 'label', value: string) {
  const next = [...marks.value]
  next[idx] = { ...next[idx], [field]: value }
  marks.value = next
}

function removeMark(idx: number) {
  marks.value = marks.value.filter((_, i) => i !== idx)
}
</script>
