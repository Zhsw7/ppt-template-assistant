<script setup>
import { ref, computed } from 'vue'
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'
import { previewUrl, downloadUrl } from '../api'

const emit = defineEmits(['settings'])
const store = usePptStore()
const { history, view, busy } = storeToRefs(store)

const open = ref(localStorage.getItem('ppt-rail') !== '0')
function toggle() {
  open.value = !open.value
  localStorage.setItem('ppt-rail', open.value ? '1' : '0')
}

const createActive = computed(() => ['home', 'review', 'result'].includes(view.value))
const tmplActive = computed(() => ['templates', 'pick', 'fill'].includes(view.value))

function todayStr() {
  const d = new Date(); const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}
const groups = computed(() => {
  const today = todayStr(); const t = [], e = []
  for (const r of history.value) ((r.created_at || '').slice(0, 10) === today ? t : e).push(r)
  return [{ label: '今天', items: t }, { label: '更早', items: e }].filter((g) => g.items.length)
})
function clock(s) { return (s || '').slice(11, 16) }
</script>

<template>
  <aside class="rail" :class="{ collapsed: !open }">
    <div class="brand">
      <span v-if="open" class="logo">📑 PPT 助手</span>
      <el-button text class="toggle" @click="toggle">{{ open ? '«' : '»' }}</el-button>
    </div>

    <nav class="nav">
      <button class="nav-item" :class="{ on: createActive }" :title="!open ? '新建' : ''" @click="store.reset()">
        <span class="ic">＋</span><span v-if="open" class="lb">新建</span>
      </button>
      <button class="nav-item" :class="{ on: tmplActive }" :title="!open ? '模板库' : ''" @click="store.goView('templates')">
        <span class="ic">📐</span><span v-if="open" class="lb">模板库</span>
      </button>
    </nav>

    <div v-if="open" class="hist">
      <div class="hist-head">
        <span>🗂 历史</span>
        <el-button size="small" text :loading="busy === 'load'" @click="store.loadHistory()">↻</el-button>
      </div>
      <div v-if="!history.length" class="empty muted">还没有生成记录</div>
      <el-scrollbar v-else class="hist-scroll">
        <template v-for="g in groups" :key="g.label">
          <div class="grp muted">{{ g.label }}</div>
          <div v-for="r in g.items" :key="r.file" class="card" :class="{ clickable: !r.legacy }"
            @click="!r.legacy && store.loadFromHistory(r.file)">
            <div class="thumb">
              <img v-if="r.preview_ready" :src="previewUrl(r.file, 1)" loading="lazy" alt="" />
              <span v-else class="ph">{{ (r.template_name || '?').slice(0, 1) }}</span>
            </div>
            <div class="meta">
              <div class="title" :title="r.title">{{ r.title }}</div>
              <div class="sub muted">
                {{ r.template_name }} · {{ r.pages || '?' }}页 · {{ clock(r.created_at) }}
                <el-tag v-if="r.legacy" size="small" type="info" effect="plain" class="lg">旧</el-tag>
              </div>
              <div class="ops" @click.stop>
                <a :href="downloadUrl(r.file)" :download="r.file"><el-button size="small" text>⬇</el-button></a>
                <el-popconfirm title="删除这份成品？" confirm-button-text="删" cancel-button-text="取消"
                  @confirm="store.removeHistory(r.file)">
                  <template #reference><el-button size="small" text type="danger">🗑</el-button></template>
                </el-popconfirm>
              </div>
            </div>
          </div>
        </template>
      </el-scrollbar>
    </div>
    <div v-else class="spacer" />

    <div class="foot">
      <button class="nav-item" :title="!open ? '设置' : ''" @click="emit('settings')">
        <span class="ic">⚙</span><span v-if="open" class="lb">设置</span>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.rail {
  width: 248px; flex: none; display: flex; flex-direction: column;
  height: 100vh; position: sticky; top: 0;
  background: var(--app-rail); border-right: 1px solid var(--app-border);
  transition: width .15s ease;
}
.rail.collapsed { width: 64px; }
.brand {
  display: flex; align-items: center; justify-content: space-between;
  height: 56px; padding: 0 10px 0 14px; border-bottom: 1px solid var(--app-border);
}
.logo { font-weight: 800; color: var(--app-text); white-space: nowrap; }
.toggle { color: var(--app-text-dim); font-size: 16px; }

.nav { padding: 10px 8px; display: flex; flex-direction: column; gap: 4px; }
.nav-item {
  display: flex; align-items: center; gap: 10px; width: 100%;
  border: 0; background: transparent; cursor: pointer;
  padding: 9px 10px; border-radius: var(--app-radius); color: var(--app-text);
  font-size: 14px; text-align: left;
}
.nav-item:hover { background: var(--app-surface-2); }
.nav-item.on { background: var(--app-accent-weak); color: var(--app-accent); font-weight: 700; }
.collapsed .nav-item { justify-content: center; padding: 9px 0; }
.ic { font-size: 16px; width: 18px; text-align: center; flex: none; }
.lb { white-space: nowrap; }

.hist { flex: 1; min-height: 0; display: flex; flex-direction: column; border-top: 1px solid var(--app-border); }
.hist-head { display: flex; align-items: center; justify-content: space-between; padding: 10px 14px 4px; font-weight: 700; color: var(--app-text); }
.empty { padding: 18px 14px; font-size: 13px; text-align: center; }
.hist-scroll { flex: 1; }
.grp { padding: 8px 14px 2px; font-size: 12px; }
.card { display: flex; gap: 9px; padding: 7px 12px; }
.card.clickable { cursor: pointer; }
.card.clickable:hover { background: var(--app-surface-2); }
.thumb { width: 64px; height: 36px; flex: none; border-radius: 4px; overflow: hidden; background: var(--app-surface-2); display: flex; align-items: center; justify-content: center; }
.thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.thumb .ph { font-size: 16px; font-weight: 700; color: var(--app-text-dim); }
.meta { flex: 1; min-width: 0; }
.title { font-size: 13px; font-weight: 600; color: var(--app-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sub { font-size: 11px; margin-top: 2px; }
.sub .lg { margin-left: 4px; transform: scale(.85); }
.ops { margin-top: 2px; display: flex; align-items: center; gap: 2px; }
.ops a { line-height: 1; }

.spacer { flex: 1; }
.foot { padding: 8px; border-top: 1px solid var(--app-border); }
</style>
