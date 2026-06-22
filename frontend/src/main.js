import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'   // 深色主题(console/tech)需要
import './theme/tokens.css'                           // 主题 token，须在 EP 暗色之后
import './style.css'
import App from './App.vue'
import { applyTheme, savedTheme } from './theme'

// 挂载前先应用已存主题，避免首屏闪烁
applyTheme(savedTheme())

createApp(App).use(createPinia()).use(ElementPlus).mount('#app')
