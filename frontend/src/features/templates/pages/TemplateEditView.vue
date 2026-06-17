<template>
  <div class="h-full flex flex-col">
    <div class="flex items-center justify-between mb-4">
      <div class="flex items-center gap-3">
        <router-link
          to="/admin/templates"
          class="text-sm text-text-secondary hover:text-text-primary"
        >
          ← 返回列表
        </router-link>
        <h2 class="text-xl font-bold">
          {{ isEdit ? '编辑模板' : '新建模板' }}
        </h2>
      </div>
      <div class="flex items-center gap-3">
        <input
          v-model="templateName"
          class="input w-56"
          placeholder="模板名称"
        >
        <LoadingButton
          :loading="saving"
          class="btn-primary"
          @click="handleSave"
        >
          保存
        </LoadingButton>
      </div>
    </div>

    <FormDesigner v-model="fields" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import FormDesigner from '@/features/forms/components/FormDesigner.vue'
import LoadingButton from '@/shared/ui/LoadingButton.vue'
import { templateApi } from '@/api'
import type { FormFieldConfig } from '@/features/forms/components/DynamicForm.vue'

const route = useRoute()
const router = useRouter()

const isEdit = ref(false)
const templateId = ref<number | null>(null)
const templateName = ref('')
const fields = ref<FormFieldConfig[]>([])
const saving = ref(false)

onMounted(async () => {
  const id = route.params.id
  if (id) {
    isEdit.value = true
    templateId.value = Number(id)
    const { data } = await templateApi.get(templateId.value)
    templateName.value = data.name
    fields.value = data.schema as FormFieldConfig[] || []
  }
})

async function handleSave() {
  if (!templateName.value.trim()) {
    alert('请输入模板名称')
    return
  }

  // 校验 key 唯一性：重复 key 会导致 formData 字段互相覆盖
  // （历史上 addField 用 length+1 生成 key，删字段再加会撞车）
  const seen = new Map<string, number>()
  for (const f of fields.value) {
    seen.set(f.key, (seen.get(f.key) || 0) + 1)
  }
  const dupes = [...seen.entries()].filter(([, c]) => c > 1).map(([k]) => k)
  if (dupes.length > 0) {
    const detail = dupes
      .map((k) => {
        const labels = fields.value
          .filter((f) => f.key === k)
          .map((f) => `"${f.label}" (${f.type})`)
          .join('、')
        return `${k}：${labels}`
      })
      .join('\n')
    alert(`存在重复的字段 key，会导致表单数据互相覆盖：\n\n${detail}\n\n请改掉重复的 key 后再保存。`)
    return
  }

  saving.value = true
  try {
    const payload = {
      name: templateName.value,
      description: '',
      schema: fields.value,
      ui_schema: {},
    }
    if (isEdit.value && templateId.value) {
      await templateApi.update(templateId.value, payload)
    } else {
      await templateApi.create(payload)
    }
    router.push('/admin/templates')
  } catch (e: any) {
    alert(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}
</script>
