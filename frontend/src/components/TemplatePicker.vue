<script setup>
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'
import { thumbUrl } from '../api'

const store = usePptStore()
const { templates, busy } = storeToRefs(store)
</script>

<template>
  <div v-loading="busy === 'load'">
    <p class="muted">选择一个模板开始。模板由你提供，可后续增加。</p>
    <div class="grid">
      <div v-for="t in templates" :key="t.id" class="card" @click="store.chooseTemplate(t.id)">
        <img class="thumb" :src="thumbUrl(t.id, 1)" :alt="t.name" loading="lazy" />
        <div class="meta">
          <div class="name">{{ t.name }}</div>
          <div class="muted">{{ t.page_count }} 页</div>
        </div>
      </div>
      <el-empty v-if="!templates.length && busy !== 'load'" description="模板库为空" />
    </div>
  </div>
</template>

<style scoped>
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
.card { background: var(--app-surface); border: 1px solid var(--app-border); border-radius: var(--app-radius); overflow: hidden; cursor: pointer; transition: .2s; }
.card:hover { box-shadow: var(--app-shadow-hover); transform: translateY(-2px); }
.thumb { width: 100%; aspect-ratio: 16/9; object-fit: cover; background: var(--app-surface-2); display: block; }
.meta { padding: 10px 12px; }
.name { font-weight: 600; }
</style>
