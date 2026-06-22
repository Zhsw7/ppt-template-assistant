<script setup>
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { ElMessage } from 'element-plus'
import { usePptStore } from '../stores/ppt'
import { previewUrl, downloadUrl } from '../api'

const store = usePptStore()
const { exportResult } = storeToRefs(store)

const pages = computed(() => {
  const n = exportResult.value?.pages || 0
  return Array.from({ length: n }, (_, i) => i + 1)
})
const file = computed(() => exportResult.value?.file || '')

// 每页一个 cache-bust 版本号，单页重生后只刷新该页
const bust = ref({})
const regenning = ref(0)   // 正在重生的页号(1基)，0=无

function imgSrc(p) {
  const base = previewUrl(file.value, p)
  return bust.value[p] ? `${base}?t=${bust.value[p]}` : base
}

async function regen(p) {
  if (regenning.value) return
  regenning.value = p
  try {
    const res = await store.regeneratePage(p)
    if (res?.ok) {
      bust.value = { ...bust.value, [p]: Date.now() }
      ElMessage.success(`第 ${p} 页已重写`)
    } else if (res) {
      ElMessage.warning('本页重写未产出内容，请重试')
    }
  } catch (e) {
    ElMessage.error(e.message || '重写失败')
  } finally {
    regenning.value = 0
  }
}
</script>

<template>
  <div v-if="exportResult">
    <div class="bar">
      <el-button text @click="store.goView(store.mode === 'wizard' ? 'review' : 'fill')">← 继续修改</el-button>
      <div>
        <a :href="downloadUrl(file)" :download="file">
          <el-button type="primary">⬇ 下载 PPTX</el-button>
        </a>
      </div>
    </div>

    <el-alert v-if="!exportResult.preview_ok" type="warning" show-icon :closable="false" style="margin-bottom:16px"
      title="预览不可用（本机未检测到 WPS/PowerPoint），但 PPTX 已生成，可直接下载。"
      :description="exportResult.preview_err" />

    <div v-else class="preview-grid">
      <div v-for="p in pages" :key="p" class="slide">
        <div class="img-wrap">
          <img :src="imgSrc(p)" :alt="'第'+p+'页'" loading="lazy" />
          <div v-if="regenning === p" class="overlay">重写中…</div>
        </div>
        <div class="cap">
          <span class="muted">第 {{ p }} 张</span>
          <el-button size="small" text type="primary" :loading="regenning === p"
            :disabled="regenning && regenning !== p" @click="regen(p)">↻ 重写本页</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.preview-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 18px; }
.slide { background: var(--app-surface); border: 1px solid var(--app-border); border-radius: var(--app-radius); overflow: hidden; }
.img-wrap { position: relative; }
.slide img { width: 100%; aspect-ratio: 16/9; object-fit: contain; background: var(--app-surface); display: block; }
.overlay {
  position: absolute; inset: 0; background: rgba(0,0,0,.45);
  display: flex; align-items: center; justify-content: center; font-weight: 600; color: #fff;
}
.cap { padding: 4px 10px; font-size: 12px; display: flex; align-items: center; justify-content: space-between; }
</style>
