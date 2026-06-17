<template>
  <!-- 下拉选择字段：从预设选项中选择一项 -->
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
    <select
      :value="modelValue"
      :required="required"
      :disabled="disabled"
      class="dy-select dy-select-bordered dy-select-sm w-full"
      @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
    >
      <option
        value=""
        disabled
      >
        {{ placeholder || '请选择' }}
      </option>
      <option
        v-for="opt in options"
        :key="opt"
        :value="opt"
      >
        {{ opt }}
      </option>
    </select>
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
  options?: string[]
}>()

defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>
