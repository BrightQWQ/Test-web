<template>
  <div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" @click.self="$emit('close')">
    <div class="card w-full mx-4" :class="sizeClass">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-lg font-bold">{{ title }}</h3>
        <button @click="$emit('close')" class="text-text-secondary hover:text-text-primary">✕</button>
      </div>
      <slot />
      <div v-if="$slots.footer" class="mt-4 flex justify-end gap-3">
        <slot name="footer" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  title: string
  size?: 'md' | 'lg'
}>()

defineEmits<{
  close: []
}>()

const sizeClass = computed(() => {
  return props.size === 'lg' ? 'max-w-lg' : 'max-w-md'
})
</script>
