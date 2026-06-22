import { ref } from 'vue'

// 四个可切换风格。preview 是小色板 [底, 面, 主色] 供切换器展示。
export const THEMES = [
  { id: 'calm',     label: '冷静极简',   dark: false, preview: ['#f6f7f9', '#ffffff', '#5b5bd6'] },
  { id: 'creative', label: '明亮创意',   dark: false, preview: ['#faf7ff', '#ffffff', '#7c3aed'] },
  { id: 'console',  label: '深色控制台', dark: true,  preview: ['#0f1216', '#1d222a', '#22d3a8'] },
  { id: 'tech',     label: '黑灰科技',   dark: true,  preview: ['#121316', '#202329', '#ffcc33'] },
]

const STORAGE_KEY = 'ppt-theme'
const DEFAULT_ID = 'calm'

function isDark(id) {
  return !!THEMES.find((t) => t.id === id)?.dark
}

// 应用到 <html>：data-theme + element-plus 暗色 class。供挂载前直接调用防闪烁。
export function applyTheme(id) {
  const valid = THEMES.some((t) => t.id === id) ? id : DEFAULT_ID
  const el = document.documentElement
  el.dataset.theme = valid
  el.classList.toggle('dark', isDark(valid))
  try { localStorage.setItem(STORAGE_KEY, valid) } catch (e) { /* 隐私模式忽略 */ }
  return valid
}

export function savedTheme() {
  let id = DEFAULT_ID
  try { id = localStorage.getItem(STORAGE_KEY) || DEFAULT_ID } catch (e) { /* noop */ }
  return THEMES.some((t) => t.id === id) ? id : DEFAULT_ID
}

const current = ref(savedTheme())

export function useTheme() {
  function setTheme(id) { current.value = applyTheme(id) }
  return { current, themes: THEMES, setTheme }
}
