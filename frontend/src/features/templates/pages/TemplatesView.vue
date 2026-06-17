<template>
  <div ref="containerRef">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">
        模板管理
      </h2>
      <router-link
        to="/admin/templates/new"
        class="btn-primary text-sm inline-block"
      >
        + 新建模板
      </router-link>
    </div>

    <div
      v-if="templateStore.templates.length"
      class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
    >
      <div
        v-for="t in templateStore.templates"
        :key="t.id"
        :data-id="t.id"
        class="card hover:shadow-md transition-shadow flex flex-col"
      >
        <div class="flex items-start justify-between mb-3">
          <h3 class="font-medium text-text-primary">
            {{ t.name }}
          </h3>
          <span class="text-xs font-medium px-2 py-0.5 rounded border border-primary/20 bg-primary/5 text-primary">v{{ t.version }}</span>
        </div>
        <p
          v-if="t.description"
          class="text-sm text-text-secondary mb-4 line-clamp-2"
        >
          {{ t.description }}
        </p>
        <div class="mt-auto flex items-center justify-between pt-3 border-t border-slate-100">
          <span class="text-xs text-text-secondary">{{ formatDate(t.created_at) }}</span>
          <div class="flex items-center gap-1">
            <router-link
              :to="`/admin/templates/${t.id}/edit`"
              class="p-1.5 rounded-lg text-text-secondary hover:text-primary hover:bg-primary/5 transition-colors"
              title="编辑"
            >
              <svg
                class="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              ><path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
              /></svg>
            </router-link>
            <button
              class="p-1.5 rounded-lg text-text-secondary hover:text-accent hover:bg-accent/5 transition-colors"
              title="克隆"
              @click="cloneTemplate(t)"
            >
              <svg
                class="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              ><path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
              /></svg>
            </button>
            <button
              class="p-1.5 rounded-lg text-text-secondary hover:text-red-500 hover:bg-red-50 transition-colors"
              title="删除"
              @click="deleteTemplate(t.id)"
            >
              <svg
                class="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              ><path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              /></svg>
            </button>
          </div>
        </div>
      </div>
    </div>

    <div
      v-else
      class="card text-center py-12"
    >
      <p class="text-text-secondary">
        暂无模板，点击右上角"新建模板"开始创建
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import { useTemplateStore } from '@/features/templates/store'
import { templateApi } from '@/api'
import { formatDate } from '@/shared/utils/format'
import type { TestTemplate } from '@/types'

const templateStore = useTemplateStore()
const containerRef = ref<HTMLElement | null>(null)
let animCtx: gsap.Context | null = null

watch(() => templateStore.templates.length, async (len) => {
  if (len === 0) return
  await nextTick()
  animCtx?.revert()
  animCtx = gsap.context(() => {
    gsap.from('.card', {
      opacity: 0,
      y: 16,
      stagger: 0.06,
      duration: 0.4,
      ease: 'power2.out',
    })
  }, containerRef.value)
})

onUnmounted(() => {
  animCtx?.revert()
})

onMounted(() => {
  templateStore.load()
})

async function deleteTemplate(id: number) {
  if (!confirm('确认删除该模板？关联任务将不受影响。')) return
  const el = containerRef.value?.querySelector(`.card[data-id="${id}"]`)
  if (el) {
    await gsap.to(el, { opacity: 0, scale: 0.92, duration: 0.25, ease: 'power2.in' }).then()
  }
  try {
    await templateApi.delete(id)
    await templateStore.load()
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}

async function cloneTemplate(t: TestTemplate) {
  if (!confirm(`确认克隆模板「${t.name}」？将创建一个配置完全相同的副本。`)) return
  try {
    const payload = {
      name: `${t.name} 副本`,
      description: t.description,
      schema: t.schema,
      ui_schema: t.ui_schema,
      preset_media: t.preset_media,
    }
    await templateApi.create(payload)
    await templateStore.load()
  } catch (e: any) {
    alert(e.response?.data?.detail || '克隆失败')
  }
}
</script>
