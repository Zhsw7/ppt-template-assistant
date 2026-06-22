<script setup>
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'
import { SAMPLE_ARTICLE } from '../sample'

const store = usePptStore()
const { article, targetPages, wconstraints, busy, hasKey } = storeToRefs(store)
const advanced = ref(false)

const charCount = computed(() => article.value.replace(/\s/g, '').length)
const suggestPages = computed(() => charCount.value ? Math.min(80, Math.max(3, Math.round(charCount.value / 120))) : 0)

function useSample() { article.value = SAMPLE_ARTICLE }
function applySuggest() { targetPages.value = suggestPages.value }
</script>

<template>
  <div class="home">
    <div class="hero">
      <h1>把文章变成一份排好版的 PPT</h1>
      <p class="muted">贴上文章 / 资料，AI 会自动选模板、设计大纲、按版式填好每一页。</p>
    </div>

    <div class="composer glass">
      <el-input v-model="article" type="textarea" :rows="12" resize="none"
        placeholder="把整篇文章 / 资料粘贴到这里…" />

      <div class="composer-foot">
        <div class="left muted">
          {{ charCount }} 字
          <template v-if="suggestPages">
            · 建议约 {{ suggestPages }} 页
            <el-button size="small" text type="primary" @click="applySuggest">采用</el-button>
          </template>
        </div>
        <div class="right">
          <el-button text @click="useSample">✨ 试试示例</el-button>
          <el-button type="primary" size="large" :loading="busy === 'plan'"
            :disabled="!article.trim() || !hasKey" @click="store.runPlan()">
            🧠 规划方案 →
          </el-button>
        </div>
      </div>
    </div>

    <div class="adv">
      <el-button text size="small" @click="advanced = !advanced">
        {{ advanced ? '▾' : '▸' }} 高级设置（页数 / 补充要求）
      </el-button>
      <el-collapse-transition>
        <div v-show="advanced" class="adv-body glass">
          <el-form label-width="92px">
            <el-form-item label="目标页数">
              <el-input-number v-model="targetPages" :min="3" :max="80" :step="1" placeholder="留空=AI决定" />
              <span class="muted" style="margin-left:10px">留空则由 AI 按文章长度决定</span>
            </el-form-item>
            <el-form-item label="补充要求">
              <el-input v-model="wconstraints" type="textarea" :rows="2"
                placeholder="可选：受众、风格、要突出的重点等" />
            </el-form-item>
          </el-form>
        </div>
      </el-collapse-transition>
    </div>

    <p v-if="!hasKey" class="muted nokey">⚠ 请先在左下角「设置」里填 API Key</p>
  </div>
</template>

<style scoped>
.home { max-width: 760px; margin: 0 auto; }
.hero { text-align: center; margin: 16px 0 22px; }
.hero h1 { font-size: 26px; font-weight: 800; margin: 0 0 8px; color: var(--app-text); }
.composer {
  background: var(--app-surface); border: 1px solid var(--app-border);
  border-radius: var(--app-radius); box-shadow: var(--app-shadow); padding: 14px;
}
.composer :deep(.el-textarea__inner) { box-shadow: none; background: transparent; font-size: 15px; line-height: 1.7; }
.composer-foot { display: flex; align-items: center; justify-content: space-between; margin-top: 10px; gap: 12px; }
.composer-foot .right { display: flex; align-items: center; gap: 8px; }
.adv { margin-top: 16px; }
.adv-body {
  margin-top: 10px; padding: 14px 16px 2px;
  background: var(--app-surface); border: 1px solid var(--app-border); border-radius: var(--app-radius);
}
.nokey { text-align: center; margin-top: 18px; }
</style>
