<template>
  <div
    class="fixed inset-0 z-50 flex items-center justify-center p-4"
    @click.self="handleBackdropClick"
  >
    <div
      ref="backdropRef"
      class="absolute inset-0 bg-black/50"
    />
    <div
      ref="modalRef"
      class="dy-modal-box w-full mx-4 relative z-10"
      :class="sizeClass"
    >
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-lg font-bold">
          {{ title }}
        </h3>
        <button
          class="text-text-secondary hover:text-text-primary"
          @click="closeModal"
        >
          ✕
        </button>
      </div>
      <slot />
      <div
        v-if="$slots.footer"
        class="mt-4 flex justify-end gap-3"
      >
        <slot name="footer" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { gsap } from 'gsap'

const props = defineProps<{
  title: string
  size?: 'md' | 'lg'
}>()

const emit = defineEmits<{
  close: []
}>()

const backdropRef = ref<HTMLElement | null>(null)
const modalRef = ref<HTMLElement | null>(null)
const isClosing = ref(false)

const sizeClass = computed(() => {
  return props.size === 'lg' ? 'max-w-lg' : 'max-w-md'
})

onMounted(() => {
  gsap.fromTo(backdropRef.value,
    { opacity: 0 },
    { opacity: 1, duration: 0.2 }
  )
  gsap.fromTo(modalRef.value,
    { opacity: 0, scale: 0.95, y: 12 },
    { opacity: 1, scale: 1, y: 0, duration: 0.25, ease: 'power2.out' }
  )
})

function handleBackdropClick() {
  closeModal()
}

function closeModal() {
  if (isClosing.value) return
  isClosing.value = true

  const tl = gsap.timeline({
    onComplete: () => emit('close')
  })

  tl.to(modalRef.value, {
    opacity: 0, scale: 0.95, y: 10, duration: 0.18, ease: 'power2.in'
  })
  tl.to(backdropRef.value, {
    opacity: 0, duration: 0.15
  }, '<0.05')
}
</script>
