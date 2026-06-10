<template>
  <img
    src="/logo.png"
    :alt="alt"
    class="logo-img"
    :class="[sizeClass, props.class]"
    @mouseenter="handleMouseEnter"
    @mouseleave="handleMouseLeave"
    ref="imgRef"
  />
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps<{
  size?: 'sm' | 'md' | 'lg' | 'xl'
  alt?: string
  class?: string
}>()

const imgRef = ref<HTMLImageElement>()

const alt = computed(() => props.alt ?? 'Shawfee')

const sizeClass = computed(() => {
  switch (props.size) {
    case 'sm':
      return 'h-10'
    case 'md':
      return 'h-12'
    case 'lg':
      return 'h-16'
    case 'xl':
      return 'h-24'
    default:
      return 'h-16'
  }
})

function handleMouseEnter() {
  if (!imgRef.value) return
  imgRef.value.style.transform = 'translateY(-4px) scale(1.03)'
}

function handleMouseLeave() {
  if (!imgRef.value) return
  imgRef.value.style.transform = 'translateY(0) scale(1)'
}
</script>

<style scoped>
.logo-img {
  transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
  cursor: pointer;
}
</style>
