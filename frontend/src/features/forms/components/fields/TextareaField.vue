<template>
  <!-- 多行文本字段：文本域输入 -->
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
    <textarea
      :value="modelValue"
      :placeholder="placeholder"
      :required="required"
      :disabled="disabled"
      rows="4"
      class="dy-textarea dy-textarea-bordered dy-textarea-sm w-full resize-none"
      @input="$emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
    />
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
