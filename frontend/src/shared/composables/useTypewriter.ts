import { ref, watch } from 'vue'
import type { Ref } from 'vue'

export function useTypewriter(source: Ref<string>, speed = 20) {
  const display = ref('')
  let timer: ReturnType<typeof setInterval> | null = null
  let cancelled = false

  function start(text: string) {
    if (timer) clearInterval(timer)
    display.value = ''
    cancelled = false
    let i = 0
    timer = setInterval(() => {
      if (cancelled) {
        clearInterval(timer!)
        timer = null
        return
      }
      display.value += text[i]
      i++
      if (i >= text.length) {
        clearInterval(timer!)
        timer = null
      }
    }, speed)
  }

  function cancel() {
    cancelled = true
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  watch(source, (val) => {
    if (val) start(val)
  }, { immediate: false })

  return { display, start, cancel }
}
