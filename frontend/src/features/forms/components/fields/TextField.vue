<template>
  <!-- 单行文本字段：普通文本输入 -->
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
    <input
      :value="modelValue"
      type="text"
      :placeholder="placeholder"
      :required="required"
      :disabled="disabled"
      class="dy-input dy-input-bordered dy-input-sm w-full"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    >
    <p
      v-if="description"
      class="text-xs text-text-secondary"
    >
      {{ description }}
    </p>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  modelValue?: string
  label?: string
  required?: boolean
  placeholder?: string
  description?: string
  disabled?: boolean
}>()

defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>
