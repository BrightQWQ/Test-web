<template>
  <router-view v-slot="{ Component }">
    <Transition
      mode="out-in"
      @enter="onEnter"
      @leave="onLeave"
    >
      <component :is="Component" />
    </Transition>
  </router-view>
</template>

<script setup lang="ts">
import { gsap } from 'gsap'

function onEnter(el: Element, done: () => void) {
  gsap.fromTo(el,
    { opacity: 0, y: 16 },
    { opacity: 1, y: 0, duration: 0.3, ease: 'power2.out', onComplete: done }
  )
}

function onLeave(el: Element, done: () => void) {
  gsap.to(el, { opacity: 0, y: -10, duration: 0.2, onComplete: done })
}
</script>
