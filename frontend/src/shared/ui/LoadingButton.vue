<template>
  <button
    :type="type"
    :disabled="loading || disabled"
    class="dy-btn dy-btn-primary relative overflow-hidden"
    v-bind="$attrs"
  >
    <span
      ref="textRef"
      class="inline-flex items-center justify-center gap-2"
    >
      <slot />
    </span>
    <span
      ref="spinnerRef"
      class="absolute inset-0 flex items-center justify-center opacity-0 pointer-events-none"
    >
      <svg
        class="h-4 w-4 animate-spin"
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
      >
        <circle
          class="opacity-25"
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          stroke-width="4"
        />
        <path
          class="opacity-75"
          fill="currentColor"
          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
        />
      </svg>
    </span>
  </button>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { gsap } from 'gsap'

defineOptions({
  inheritAttrs: false,
})

const props = defineProps<{
  loading?: boolean
  disabled?: boolean
  type?: 'button' | 'submit' | 'reset'
}>()

const textRef = ref<HTMLElement | null>(null)
const spinnerRef = ref<HTMLElement | null>(null)

function animateLoading(isLoading: boolean) {
  if (!textRef.value || !spinnerRef.value) return

  if (isLoading) {
    gsap.to(textRef.value, { opacity: 0, y: -6, duration: 0.18, ease: 'power2.in' })
    gsap.to(spinnerRef.value, { opacity: 1, duration: 0.18, delay: 0.08 })
  } else {
    gsap.to(spinnerRef.value, { opacity: 0, duration: 0.12 })
    gsap.to(textRef.value, { opacity: 1, y: 0, duration: 0.22, ease: 'power2.out', delay: 0.08 })
  }
}

watch(() => props.loading, animateLoading)

onMounted(() => {
  animateLoading(props.loading)
})
</script>
