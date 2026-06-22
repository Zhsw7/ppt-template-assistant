<script setup>
import { onMounted, ref, computed } from 'vue'
import { storeToRefs } from 'pinia'
import { usePptStore } from './stores/ppt'
import AppRail from './components/AppRail.vue'
import ThemeSwitcher from './components/ThemeSwitcher.vue'
import HomeCreate from './components/HomeCreate.vue'
import WizardReview from './components/WizardReview.vue'
import TemplatePicker from './components/TemplatePicker.vue'
import PagePicker from './components/PagePicker.vue'
import ContentForm from './components/ContentForm.vue'
import PreviewPane from './components/PreviewPane.vue'
import SettingsDialog from './components/SettingsDialog.vue'

const store = usePptStore()
const { view, config, error, hasKey, renderAvailable, draftRestored } = storeToRefs(store)
const settingsOpen = ref(false)

onMounted(() => store.loadInitial())

const VIEW_TITLE = {
  home: '新建演示', review: '方案评审', result: '预览与下载',
  templates: '模板库', pick: '勾选页面', fill: '填写内容',
}
const title = computed(() => VIEW_TITLE[view.value] || '')
const VIEW_COMP = { home: HomeCreate, review: WizardReview, result: PreviewPane, templates: TemplatePicker, pick: PagePicker, fill: ContentForm }
const current = computed(() => VIEW_COMP[view.value] || HomeCreate)
</script>

<template>
  <div class="shell">
    <AppRail @settings="settingsOpen = true" />

    <div class="main">
      <header class="topbar">
        <div class="crumb">{{ title }}</div>
        <div class="actions">
          <el-tag v-if="config" size="small" type="info" effect="plain">{{ config.active_provider }}</el-tag>
          <el-tag v-if="config && !hasKey" size="small" type="danger" effect="plain">未配置 Key</el-tag>
          <el-tag v-if="config && !renderAvailable" size="small" type="warning" effect="plain">预览不可用</el-tag>
          <ThemeSwitcher />
          <el-button size="small" @click="settingsOpen = true">⚙ 设置</el-button>
        </div>
      </header>

      <main class="content">
        <div class="page-wrap">
          <el-alert v-if="draftRestored" type="success" :closable="true" show-icon
            title="已自动恢复上次未完成的草稿" style="margin: 0 0 16px" @close="draftRestored = false" />
          <el-alert v-if="error" :title="error" type="error" show-icon closable
            @close="error = ''" style="margin-bottom: 16px" />
          <component :is="current" />
        </div>
      </main>
    </div>

    <SettingsDialog v-model="settingsOpen" />
  </div>
</template>

<style scoped>
.shell { display: flex; min-height: 100vh; background: var(--app-bg); }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar {
  position: sticky; top: 0; z-index: 10;
  display: flex; align-items: center; justify-content: space-between;
  height: 56px; padding: 0 20px;
  background: var(--app-surface); border-bottom: 1px solid var(--app-border);
}
.crumb { font-size: 15px; font-weight: 700; color: var(--app-text); }
.actions { display: flex; align-items: center; gap: 8px; }
.content { flex: 1; }
.content .page-wrap { padding: 24px 24px 60px; }
</style>
