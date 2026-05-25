<template>
  <div class="flex h-[calc(100vh-140px)] bg-surface rounded-xl border border-slate-100 overflow-hidden">
    <!-- 左侧字段库 -->
    <aside class="w-56 border-r border-slate-100 flex flex-col">
      <div class="px-4 py-3 border-b border-slate-100 font-medium text-sm">字段库</div>
      <div class="flex-1 overflow-auto p-3 space-y-2">
        <button
          v-for="item in fieldLibrary"
          :key="item.type"
          @click="addField(item.type)"
          class="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-left hover:bg-slate-50 transition-colors"
        >
          <span class="text-lg">{{ item.icon }}</span>
          <span>{{ item.label }}</span>
        </button>
      </div>
    </aside>

    <!-- 中间画布 -->
    <main class="flex-1 flex flex-col min-w-0">
      <div class="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
        <span class="font-medium text-sm">画布</span>
        <button @click="showPreview = true" class="text-sm text-primary hover:underline">预览</button>
      </div>
      <div class="flex-1 overflow-auto p-6 space-y-3">
        <div
          v-for="(field, idx) in fields"
          :key="field.id"
          @click="selectedId = field.id"
          class="relative rounded-lg border-2 p-4 cursor-pointer transition-all"
          :class="selectedId === field.id ? 'border-primary bg-primary/5' : 'border-slate-100 hover:border-slate-200 bg-white'"
        >
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <span class="text-lg">{{ getFieldIcon(field.type) }}</span>
              <span class="font-medium text-sm">{{ field.label || '未命名字段' }}</span>
              <span class="text-xs text-text-secondary font-mono">{{ field.key }}</span>
              <span v-if="field.required" class="text-xs text-red-500">必填</span>
            </div>
            <div class="flex items-center gap-1">
              <button @click.stop="moveField(idx, -1)" :disabled="idx === 0" class="p-1 text-text-secondary hover:text-text-primary disabled:opacity-30">
                ↑
              </button>
              <button @click.stop="moveField(idx, 1)" :disabled="idx === fields.length - 1" class="p-1 text-text-secondary hover:text-text-primary disabled:opacity-30">
                ↓
              </button>
              <button @click.stop="deleteField(idx)" class="p-1 text-text-secondary hover:text-red-500">
                ✕
              </button>
            </div>
          </div>
          <div class="opacity-50 pointer-events-none">
            <DynamicForm :fields="[field]" v-model="previewData" disabled />
          </div>
        </div>
        <p v-if="!fields.length" class="text-center text-text-secondary text-sm py-12">点击左侧字段添加到画布</p>
      </div>
    </main>

    <!-- 右侧属性面板 -->
    <aside class="w-72 border-l border-slate-100 flex flex-col">
      <div class="px-4 py-3 border-b border-slate-100 font-medium text-sm">属性配置</div>
      <div v-if="selectedField" class="flex-1 overflow-auto p-4 space-y-4">
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">字段类型</label>
          <p class="text-sm">{{ getFieldLabel(selectedField.type) }}</p>
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">标签</label>
          <input v-model="selectedField.label" class="input text-sm" placeholder="字段显示名称" />
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">字段键名</label>
          <input v-model="selectedField.key" class="input text-sm" placeholder="data_key" />
        </div>
        <div class="flex items-center gap-2">
          <input :id="'req-' + selectedField.id" v-model="selectedField.required" type="checkbox" class="rounded border-slate-300" />
          <label :for="'req-' + selectedField.id" class="text-sm">必填</label>
        </div>
        <div v-if="showPlaceholder">
          <label class="block text-xs font-medium text-text-secondary mb-1">占位提示</label>
          <input v-model="selectedField.placeholder" class="input text-sm" placeholder="请输入..." />
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">描述说明</label>
          <textarea v-model="selectedField.description" rows="2" class="input text-sm resize-none" placeholder="字段补充说明" />
        </div>
        <div v-if="selectedField.type === 'rating'">
          <label class="block text-xs font-medium text-text-secondary mb-1">评分范围</label>
          <div class="flex items-center gap-2">
            <input v-model.number="selectedField.min" type="number" class="input text-sm w-16" min="0" />
            <span class="text-text-secondary">-</span>
            <input v-model.number="selectedField.max" type="number" class="input text-sm w-16" min="1" />
          </div>
        </div>
        <div v-if="selectedField.type === 'select'">
          <label class="block text-xs font-medium text-text-secondary mb-1">选项列表</label>
          <textarea
            :value="selectedField.options?.join('\n')"
            @input="updateOptions(($event.target as HTMLTextAreaElement).value)"
            rows="4"
            class="input text-sm resize-none"
            placeholder="每行一个选项"
          />
        </div>
      </div>
      <p v-else class="p-4 text-sm text-text-secondary">点击画布中的字段进行配置</p>
    </aside>
  </div>

  <!-- 预览弹窗 -->
  <div v-if="showPreview" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50" @click.self="showPreview = false">
    <div class="bg-surface rounded-xl shadow-lg w-full max-w-lg max-h-[80vh] overflow-auto mx-4">
      <div class="p-4 border-b border-slate-100 flex items-center justify-between">
        <h3 class="font-medium">表单预览</h3>
        <button @click="showPreview = false" class="text-text-secondary hover:text-text-primary">✕</button>
      </div>
      <div class="p-6">
        <DynamicForm :fields="fields" v-model="previewData" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import DynamicForm, { type FormFieldConfig } from './DynamicForm.vue'

const props = defineProps<{
  modelValue: FormFieldConfig[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: FormFieldConfig[]]
}>()

const fields = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const selectedId = ref<string | null>(null)
const showPreview = ref(false)
const previewData = ref<Record<string, any>>({})

const selectedField = computed(() =>
  fields.value.find((f) => f.id === selectedId.value) || null
)

const showPlaceholder = computed(() => {
  const t = selectedField.value?.type
  return t === 'text' || t === 'textarea' || t === 'select'
})

const fieldLibrary = [
  { type: 'text', label: '单行文本', icon: '📝' },
  { type: 'textarea', label: '多行文本', icon: '📄' },
  { type: 'rating', label: '数字评分', icon: '⭐' },
  { type: 'select', label: '下拉选择', icon: '📋' },
  { type: 'audio', label: '音频上传', icon: '🎵' },
  { type: 'video', label: '视频上传', icon: '🎬' },
  { type: 'timeline', label: '时间轴标记', icon: '⏱️' },
  { type: 'qwen', label: 'Qwen Prompt 测试', icon: '🤖' },
  { type: 'prompt', label: 'AI Prompt 预览', icon: '✨' },
]

function getFieldLabel(type: string) {
  return fieldLibrary.find((f) => f.type === type)?.label || type
}

function getFieldIcon(type: string) {
  return fieldLibrary.find((f) => f.type === type)?.icon || '📦'
}

let idCounter = 0
function generateId() {
  idCounter++
  return `field_${Date.now()}_${idCounter}`
}

function addField(type: string) {
  const field: FormFieldConfig = {
    id: generateId(),
    type,
    key: `field_${fields.value.length + 1}`,
    label: getFieldLabel(type),
    required: false,
    min: 1,
    max: 5,
    options: type === 'select' ? ['选项A', '选项B', '选项C'] : undefined,
  }
  fields.value = [...fields.value, field]
  selectedId.value = field.id
}

function deleteField(idx: number) {
  const next = [...fields.value]
  const removed = next.splice(idx, 1)[0]
  fields.value = next
  if (selectedId.value === removed.id) {
    selectedId.value = null
  }
}

function moveField(idx: number, dir: number) {
  const next = [...fields.value]
  const target = idx + dir
  if (target < 0 || target >= next.length) return
  ;[next[idx], next[target]] = [next[target], next[idx]]
  fields.value = next
}

function updateOptions(text: string) {
  if (!selectedField.value) return
  const opts = text.split(/\n|,/).map((s) => s.trim()).filter(Boolean)
  selectedField.value.options = opts
}
</script>
