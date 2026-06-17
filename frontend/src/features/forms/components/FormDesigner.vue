<template>
  <div class="flex h-[calc(100vh-140px)] bg-surface rounded-xl border border-slate-100 overflow-hidden">
    <!-- 左侧字段库 -->
    <aside class="w-56 border-r border-slate-100 flex flex-col">
      <div class="px-4 py-3 border-b border-slate-100 font-medium text-sm">
        字段库
      </div>
      <div class="flex-1 overflow-auto p-3 space-y-2">
        <button
          v-for="item in fieldLibrary"
          :key="item.type"
          class="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-left hover:bg-slate-50 transition-colors"
          @click="handleLibraryClick(item)"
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
        <button
          class="text-sm text-primary hover:underline"
          @click="showPreview = true"
        >
          预览
        </button>
      </div>
      <div class="flex-1 overflow-auto p-6 space-y-3">
        <div
          v-for="(field, idx) in fields"
          :key="field.id"
          class="relative rounded-lg border-2 p-4 cursor-pointer transition-all"
          :class="selectedId === field.id ? 'border-primary bg-primary/5' : 'border-slate-100 hover:border-slate-200 bg-white'"
          @click="selectedId = field.id"
        >
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <span class="text-lg">{{ getFieldIcon(field.type) }}</span>
              <span class="font-medium text-sm">{{ field.label || '未命名字段' }}</span>
              <span class="text-xs text-text-secondary font-mono">{{ field.key }}</span>
              <span
                v-if="field.required"
                class="text-xs text-red-500"
              >必填</span>
            </div>
            <div class="flex items-center gap-1">
              <button
                :disabled="idx === 0"
                class="p-1 text-text-secondary hover:text-text-primary disabled:opacity-30"
                @click.stop="moveField(idx, -1)"
              >
                ↑
              </button>
              <button
                :disabled="idx === fields.length - 1"
                class="p-1 text-text-secondary hover:text-text-primary disabled:opacity-30"
                @click.stop="moveField(idx, 1)"
              >
                ↓
              </button>
              <button
                class="p-1 text-text-secondary hover:text-red-500"
                @click.stop="deleteField(idx)"
              >
                ✕
              </button>
            </div>
          </div>

          <!-- 预置媒体字段的上传/预览 -->
          <div
            v-if="field.type === 'preset_media'"
            class="bg-slate-50 rounded p-3 space-y-2"
            @click.stop
          >
            <div v-if="!field.presetFile">
              <input
                :ref="(el) => setPresetInputRef(field.id, el as HTMLInputElement)"
                type="file"
                accept="audio/*,video/*"
                class="hidden"
                @change="handlePresetUpload(field.id, $event)"
              >
              <div class="text-center py-3">
                <p class="text-xs text-text-secondary mb-2">
                  上传音频或视频，测试员将直接播放
                </p>
                <button
                  :disabled="uploadingPresetId === field.id"
                  class="btn-primary text-sm"
                  @click="presetInputRefs[field.id]?.click()"
                >
                  {{ uploadingPresetId === field.id ? '上传中...' : '选择文件' }}
                </button>
              </div>
            </div>
            <div
              v-else
              class="space-y-2"
            >
              <video
                v-if="field.presetFile.type?.startsWith('video/')"
                :src="fullUrl(field.presetFile.url)"
                controls
                class="w-full max-h-48 rounded"
              />
              <audio
                v-else-if="field.presetFile.type?.startsWith('audio/')"
                :src="fullUrl(field.presetFile.url)"
                controls
                class="w-full"
              />
              <div class="flex items-center justify-between">
                <span class="text-xs text-text-secondary">{{ field.presetFile.filename }}</span>
                <button
                  class="text-xs text-red-500 hover:underline"
                  @click="removePresetFile(field.id)"
                >
                  移除
                </button>
              </div>
            </div>
          </div>

          <div
            v-else
            class="opacity-50 pointer-events-none"
          >
            <DynamicForm
              v-model="previewData"
              :fields="[field]"
              disabled
            />
          </div>
        </div>
        <p
          v-if="!fields.length"
          class="text-center text-text-secondary text-sm py-12"
        >
          点击左侧字段添加到画布
        </p>
      </div>
    </main>

    <!-- 右侧属性面板 -->
    <aside class="w-72 border-l border-slate-100 flex flex-col">
      <div class="px-4 py-3 border-b border-slate-100 font-medium text-sm">
        属性配置
      </div>
      <div
        v-if="selectedField"
        class="flex-1 overflow-auto p-4 space-y-4"
      >
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">字段类型</label>
          <p class="text-sm">
            {{ getFieldLabel(selectedField.type) }}
          </p>
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">标签</label>
          <input
            v-model="selectedField.label"
            class="input text-sm"
            placeholder="字段显示名称"
          >
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">字段键名</label>
          <input
            v-model="selectedField.key"
            class="input text-sm"
            placeholder="data_key"
          >
        </div>
        <div class="flex items-center gap-2">
          <input
            :id="'req-' + selectedField.id"
            v-model="selectedField.required"
            type="checkbox"
            class="rounded border-slate-300"
          >
          <label
            :for="'req-' + selectedField.id"
            class="text-sm"
          >必填</label>
        </div>
        <div v-if="showPlaceholder">
          <label class="block text-xs font-medium text-text-secondary mb-1">占位提示</label>
          <input
            v-model="selectedField.placeholder"
            class="input text-sm"
            placeholder="请输入..."
          >
        </div>
        <div>
          <label class="block text-xs font-medium text-text-secondary mb-1">描述说明</label>
          <textarea
            v-model="selectedField.description"
            rows="2"
            class="input text-sm resize-none"
            placeholder="字段补充说明"
          />
        </div>
        <div v-if="selectedField.type === 'rating'">
          <label class="block text-xs font-medium text-text-secondary mb-1">评分范围</label>
          <div class="flex items-center gap-2">
            <input
              v-model.number="selectedField.min"
              type="number"
              class="input text-sm w-16"
              min="0"
            >
            <span class="text-text-secondary">-</span>
            <input
              v-model.number="selectedField.max"
              type="number"
              class="input text-sm w-16"
              min="1"
            >
          </div>
        </div>
        <div v-if="selectedField.type === 'select'">
          <label class="block text-xs font-medium text-text-secondary mb-1">选项列表</label>
          <textarea
            :value="selectedField.options?.join('\n')"
            rows="4"
            class="input text-sm resize-none"
            placeholder="每行一个选项"
            @input="updateOptions(($event.target as HTMLTextAreaElement).value)"
          />
        </div>

        <!-- Prompt 固定文本配置 -->
        <div v-if="selectedField.type === 'prompt'">
          <label class="block text-xs font-medium text-text-secondary mb-1">固定 Prompt 内容</label>
          <textarea
            v-model="selectedField.promptText"
            rows="6"
            class="input text-sm resize-none"
            placeholder="输入管理员固定的 Prompt，测试员只能查看和复制..."
          />
        </div>

        <!-- Gemini 关联 Prompt 配置 -->
        <div v-if="selectedField.type === 'gemini'">
          <label class="block text-xs font-medium text-text-secondary mb-1">关联 Prompt</label>
          <select
            v-model="selectedField.linkedPromptKey"
            class="input text-sm"
          >
            <option value="">
              不关联
            </option>
            <option
              v-for="p in promptFields"
              :key="p.key"
              :value="p.key"
            >
              {{ p.label }}
            </option>
          </select>
          <p class="text-xs text-text-secondary mt-1">
            测试端将默认关联此 Prompt
          </p>
        </div>

        <!-- 预置媒体属性面板 -->
        <div v-if="selectedField.type === 'preset_media'">
          <label class="block text-xs font-medium text-text-secondary mb-1">预置媒体文件</label>
          <div v-if="selectedField.presetFile">
            <video
              v-if="selectedField.presetFile.type?.startsWith('video/')"
              :src="fullUrl(selectedField.presetFile.url)"
              controls
              class="w-full max-h-32 rounded mb-2"
            />
            <audio
              v-else-if="selectedField.presetFile.type?.startsWith('audio/')"
              :src="fullUrl(selectedField.presetFile.url)"
              controls
              class="w-full mb-2"
            />
            <div class="flex items-center justify-between">
              <span class="text-xs text-text-secondary truncate">{{ selectedField.presetFile.filename }}</span>
              <button
                class="text-xs text-red-500 hover:underline"
                @click="removePresetFile(selectedField.id)"
              >
                移除
              </button>
            </div>
          </div>
          <div
            v-else
            class="text-center py-3"
          >
            <input
              :ref="(el) => setPresetInputRef(selectedField.id, el as HTMLInputElement)"
              type="file"
              accept="audio/*,video/*"
              class="hidden"
              @change="handlePresetUpload(selectedField.id, $event)"
            >
            <button
              :disabled="uploadingPresetId === selectedField.id"
              class="btn-primary text-sm"
              @click="presetInputRefs[selectedField.id]?.click()"
            >
              {{ uploadingPresetId === selectedField.id ? '上传中...' : '上传媒体' }}
            </button>
          </div>
        </div>
      </div>
      <p
        v-else
        class="p-4 text-sm text-text-secondary"
      >
        点击画布中的字段进行配置
      </p>
    </aside>
  </div>

  <!-- 预览弹窗 -->
  <div
    v-if="showPreview"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
    @click.self="showPreview = false"
  >
    <div class="bg-surface rounded-xl shadow-lg w-full max-w-lg max-h-[80vh] overflow-auto mx-4">
      <div class="p-4 border-b border-slate-100 flex items-center justify-between">
        <h3 class="font-medium">
          表单预览
        </h3>
        <button
          class="text-text-secondary hover:text-text-primary"
          @click="showPreview = false"
        >
          ✕
        </button>
      </div>
      <div class="p-6">
        <DynamicForm
          v-model="previewData"
          :fields="fields"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import DynamicForm, { type FormFieldConfig } from './DynamicForm.vue'
import { uploadApi } from '@/api'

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

const presetInputRefs = ref<Record<string, HTMLInputElement | null>>({})
const uploadingPresetId = ref<string | null>(null)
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

const promptFields = computed(() =>
  fields.value.filter((f) => f.type === 'prompt')
)

const fieldLibrary = [
  { type: 'text', label: '单行文本', icon: '📝' },
  { type: 'textarea', label: '多行文本', icon: '📄' },
  { type: 'rating', label: '数字评分', icon: '⭐' },
  { type: 'select', label: '下拉选择', icon: '📋' },
  { type: 'audio', label: '音频上传', icon: '🎵' },
  { type: 'video', label: '视频上传', icon: '🎬' },
  { type: 'video_editor', label: '视频剪辑', icon: '✂️' },
  { type: 'timeline', label: '时间轴标记', icon: '⏱️' },
  { type: 'gemini', label: 'Gemini', icon: '✨' },
  { type: 'prompt', label: 'Prompt 规则', icon: '📝' },
  { type: 'preset_media', label: '预置媒体', icon: '🎯' },
  { type: 'chat', label: '对话', icon: '💬' },
  { type: 'lyria', label: 'Lyria 生成歌曲', icon: '🎵' },
]

function getFieldLabel(type: string) {
  return fieldLibrary.find((f) => f.type === type)?.label || type
}

function getFieldIcon(type: string) {
  return fieldLibrary.find((f) => f.type === type)?.icon || '📦'
}

function fullUrl(url: string): string {
  if (!url) return ''
  return url.startsWith('http') ? url : window.location.origin + url
}

function setPresetInputRef(fieldId: string, el: HTMLInputElement | null) {
  presetInputRefs.value[fieldId] = el
}

async function handlePresetUpload(fieldId: string, e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploadingPresetId.value = fieldId
  try {
    const { data } = await uploadApi.upload(file)
    const field = fields.value.find((f) => f.id === fieldId)
    if (field) {
      field.presetFile = data
    }
  } catch {
    alert('上传失败')
  } finally {
    uploadingPresetId.value = null
    const input = presetInputRefs.value[fieldId]
    if (input) input.value = ''
  }
}

function removePresetFile(fieldId: string) {
  const field = fields.value.find((f) => f.id === fieldId)
  if (field) {
    field.presetFile = undefined
  }
}

let idCounter = 0
function generateId() {
  idCounter++
  return `field_${Date.now()}_${idCounter}`
}

/** 计算下一个不冲突的 field_N key。
 *  用 max(已有数字 suffix) + 1，而不是 length + 1，
 *  避免"删字段再加字段"导致 key 撞车。
 */
function nextFieldKey(): string {
  let maxNum = 0
  for (const f of fields.value) {
    const m = /^field_(\d+)$/.exec(f.key || '')
    if (m) {
      maxNum = Math.max(maxNum, parseInt(m[1], 10))
    }
  }
  return `field_${maxNum + 1}`
}

function handleLibraryClick(item: (typeof fieldLibrary)[0]) {
  if (item.type === 'lyria') {
    addLyriaFields()
  } else {
    addField(item.type)
  }
}

function addField(type: string) {
  const field: FormFieldConfig = {
    id: generateId(),
    type,
    key: nextFieldKey(),
    label: getFieldLabel(type),
    required: false,
    min: 1,
    max: 5,
    options: type === 'select' ? ['选项A', '选项B', '选项C'] : undefined,
    promptText: type === 'prompt' ? '' : undefined,
  }
  fields.value = [...fields.value, field]
  selectedId.value = field.id
}

function addLyriaFields() {
  const field: FormFieldConfig = {
    id: generateId(),
    type: 'lyria',
    key: 'lyria',
    label: 'Lyria 生成歌曲',
    required: false,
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
  delete presetInputRefs.value[removed.id]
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
  const opts = text.split(/\n|,/)
    .map((s) => s.trim())
    .filter(Boolean)
  selectedField.value.options = opts
}
</script>
