<template>
  <div class="fixed top-4 right-4 z-50 space-y-2 pointer-events-none">
    <TransitionGroup
      @enter="onEnter"
      @leave="onLeave"
    >
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="pointer-events-auto flex flex-col px-4 py-3 rounded-lg shadow-lg text-sm min-w-[280px] max-w-md overflow-hidden relative"
        :class="{
          'bg-emerald-50 text-emerald-800 border border-emerald-200': toast.type === 'success',
          'bg-sky-50 text-sky-800 border border-sky-200': toast.type === 'info',
          'bg-amber-50 text-amber-800 border border-amber-200': toast.type === 'warning',
        }"
      >
        <div class="flex items-center gap-3">
          <span class="text-lg">
            {{ toast.type === 'success' ? '✅' : toast.type === 'warning' ? '⚠️' : 'ℹ️' }}
          </span>
          <span class="flex-1">{{ toast.message }}</span>
          <button
            class="text-current opacity-50 hover:opacity-100"
            @click="removeToast(toast.id)"
          >
            ✕
          </button>
        </div>
        <div class="toast-progress absolute bottom-0 left-0 h-0.5 bg-current opacity-30 origin-left" />
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup lang="ts">
import { gsap } from 'gsap'
import { useToast } from '@/shared/composables/useToast'

const { toasts, removeToast } = useToast()

function onEnter(el: Element, done: () => void) {
  gsap.fromTo(el,
    { x: 100, opacity: 0 },
    { x: 0, opacity: 1, duration: 0.35, ease: 'back.out(1.2)', onComplete: done }
  )

  const bar = el.querySelector('.toast-progress')
  if (bar) {
    gsap.fromTo(bar, { scaleX: 1 }, { scaleX: 0, duration: 4, ease: 'none' })
  }
}

function onLeave(el: Element, done: () => void) {
  gsap.to(el, { x: 100, opacity: 0, duration: 0.25, ease: 'power2.in', onComplete: done })
}
</script>
