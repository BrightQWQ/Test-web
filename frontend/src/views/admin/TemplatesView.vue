<template>
  <div>
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-bold">模板管理</h2>
      <router-link to="/admin/templates/new" class="btn-primary text-sm inline-block">+ 新建模板</router-link>
    </div>

    <div v-if="templates.length" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div v-for="t in templates" :key="t.id" class="card hover:shadow-md transition-shadow">
        <div class="flex items-start justify-between mb-3">
          <h3 class="font-medium text-text-primary">{{ t.name }}</h3>
          <span class="text-xs px-2 py-0.5 rounded bg-primary/10 text-primary">v{{ t.version }}</span>
        </div>
        <p v-if="t.description" class="text-sm text-text-secondary mb-4 line-clamp-2">{{ t.description }}</p>
        <p v-else class="text-sm text-text-secondary mb-4">暂无描述</p>
        <div class="flex items-center justify-between pt-3 border-t border-slate-100">
          <span class="text-xs text-text-secondary">{{ formatDate(t.created_at) }}</span>
          <div class="flex items-center gap-3">
            <router-link :to="`/admin/templates/${t.id}/edit`" class="text-primary hover:underline text-xs">编辑</router-link>
            <button @click="deleteTemplate(t.id)" class="text-red-500 hover:underline text-xs">删除</button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="card text-center py-12">
      <p class="text-text-secondary">暂无模板，点击右上角"新建模板"开始创建</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { TestTemplate } from '@/types'
import { templateApi } from '@/api'
import { formatDate } from '@/utils/format'

const templates = ref<TestTemplate[]>([])

onMounted(async () => {
  await loadTemplates()
})

async function loadTemplates() {
  const { data } = await templateApi.list()
  templates.value = data
}

async function deleteTemplate(id: number) {
  if (!confirm('确认删除该模板？关联任务将不受影响。')) return
  try {
    await templateApi.delete(id)
    await loadTemplates()
  } catch (e: any) {
    alert(e.response?.data?.detail || '删除失败')
  }
}
</script>
