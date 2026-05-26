import { ref, watch } from 'vue'

export type ThemeName = 'blue' | 'green' | 'purple' | 'orange'

export interface ThemeOption {
  name: ThemeName
  label: string
  color: string
}

const themes: ThemeOption[] = [
  { name: 'blue', label: '天蓝', color: '#0EA5E9' },
  { name: 'green', label: '翠绿', color: '#10B981' },
  { name: 'purple', label: '紫罗兰', color: '#8B5CF6' },
  { name: 'orange', label: '暖橙', color: '#F97316' },
]

const STORAGE_KEY = 'app-theme'

const currentTheme = ref<ThemeName>(
  (localStorage.getItem(STORAGE_KEY) as ThemeName) || 'blue'
)

function applyTheme(name: ThemeName) {
  document.documentElement.setAttribute('data-theme', name)
}

applyTheme(currentTheme.value)

watch(currentTheme, (name) => {
  applyTheme(name)
  localStorage.setItem(STORAGE_KEY, name)
})

export function useTheme() {
  return {
    themes,
    currentTheme,
    applyTheme,
  }
}
