<script setup>
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'
import { thumbUrl } from '../api'

const store = usePptStore()
const { catalog, templateId, selected, busy } = storeToRefs(store)

function order(idx) {
  const i = selected.value.indexOf(idx)
  return i >= 0 ? i + 1 : null
}
</script>

<template>
  <div v-loading="busy === 'load'">
    <div class="bar">
      <div>
        <el-button text @click="store.goView('templates')">← 换模板</el-button>
        <span class="muted">点缩略图勾选要用的页面（已选 {{ selected.length }} 页，导出按勾选顺序）</span>
      </div>
      <el-button type="primary" :disabled="!selected.length" @click="store.gotoContent()">
        下一步：填写内容 →
      </el-button>
    </div>

    <div class="grid">
      <div
        v-for="p in catalog?.pages || []"
        :key="p.index"
        class="card"
        :class="{ on: store.isSelected(p.index) }"
        @click="store.togglePage(p.index)"
      >
        <div class="badge" v-if="order(p.index)">{{ order(p.index) }}</div>
        <img class="thumb" :src="thumbUrl(templateId, p.index)" :alt="'第'+p.index+'页'" loading="lazy" />
        <div class="meta">
          <div class="ttl">第 {{ p.index }} 页 · <span class="muted">{{ p.fields.length }} 个可填字段</span></div>
          <div class="desc muted">{{ p.desc }}</div>
          <div v-if="store.isSelected(p.index)" class="reorder" @click.stop>
            <el-button size="small" circle @click="store.movePage(p.index, -1)">↑</el-button>
            <el-button size="small" circle @click="store.movePage(p.index, 1)">↓</el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
.card { position: relative; background: var(--app-surface); border: 2px solid var(--app-border); border-radius: var(--app-radius); overflow: hidden; cursor: pointer; transition: .15s; }
.card.on { border-color: var(--el-color-primary); }
.card:hover { box-shadow: var(--app-shadow-hover); }
.thumb { width: 100%; aspect-ratio: 16/9; object-fit: cover; background: var(--app-surface-2); display: block; }
.badge { position: absolute; top: 8px; left: 8px; z-index: 2; width: 26px; height: 26px; border-radius: 50%;
  background: var(--el-color-primary); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 700; }
.meta { padding: 8px 12px; }
.ttl { font-weight: 600; font-size: 13px; }
.desc { font-size: 12px; margin-top: 4px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.reorder { margin-top: 8px; display: flex; gap: 6px; }
</style>
