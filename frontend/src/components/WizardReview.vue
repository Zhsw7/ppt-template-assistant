<script setup>
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'
import { thumbUrl } from '../api'

const store = usePptStore()
const { plan, templates, reviewCatalog, reviewPageMap, answers, busy } = storeToRefs(store)

const tplId = computed(() => plan.value?.template_id)
const pageOptions = computed(() =>
  (reviewCatalog.value?.pages || []).map((p) => ({
    value: p.index,
    label: `第${p.index}页 [${p.role}] ${p.desc?.slice(0, 16) || ''}`,
  }))
)
</script>

<template>
  <div v-if="plan">
    <div class="bar">
      <el-button text @click="store.goView('home')">← 改文章</el-button>
      <el-button type="success" size="large" :loading="busy === 'export'" @click="store.runCompose()">
        ✅ 按此方案生成 PPT（{{ plan.outline.length }} 页）→
      </el-button>
    </div>

    <!-- 模板选择 + 理由 -->
    <el-card shadow="never" style="margin-bottom:16px">
      <div class="row">
        <b>选用模板：</b>
        <el-select :model-value="tplId" style="width:220px"
          @update:model-value="store.switchReviewTemplate($event)">
          <el-option v-for="t in templates" :key="t.id" :label="t.name" :value="t.id" />
        </el-select>
      </div>
      <p class="muted" style="margin:8px 0 0">AI 选择理由：{{ plan.reason }}</p>
    </el-card>

    <!-- 反问 -->
    <el-card v-if="plan.questions.length" shadow="never" style="margin-bottom:16px">
      <template #header><b>🙋 AI 想跟你确认（可不答）</b></template>
      <div v-for="(q, i) in plan.questions" :key="i" class="qa">
        <div class="q">{{ i + 1 }}. {{ q }}</div>
        <el-input v-model="answers[q]" type="textarea" :rows="1" :autosize="{minRows:1,maxRows:3}"
          placeholder="你的答复（可留空）" />
      </div>
    </el-card>

    <!-- 大纲 -->
    <el-card shadow="never">
      <template #header>
        <b>📑 大纲（{{ plan.outline.length }} 页）</b>
        <span class="muted">— 可改标题/要点、换版式、增删、调顺序</span>
      </template>
      <div v-for="(item, i) in plan.outline" :key="i" class="slide-row">
        <div class="seq">{{ i + 1 }}</div>
        <img class="thumb" :src="thumbUrl(tplId, item.src)" loading="lazy" />
        <div class="fields">
          <div class="line">
            <el-select v-model="item.src" size="small" style="width:230px" :teleported="true">
              <el-option v-for="o in pageOptions" :key="o.value" :label="o.label" :value="o.value" />
            </el-select>
            <span class="muted" style="margin-left:8px">
              {{ (reviewPageMap[item.src]?.fields?.length) || 0 }} 字段
            </span>
          </div>
          <el-input v-model="item.title" size="small" placeholder="本页标题" style="margin:6px 0" />
          <el-input v-model="item.brief" size="small" type="textarea" :autosize="{minRows:1,maxRows:3}"
            placeholder="本页要点（给 AI 写内容的提示）" />
        </div>
        <div class="ops">
          <el-button size="small" circle @click="store.moveOutline(i, -1)">↑</el-button>
          <el-button size="small" circle @click="store.moveOutline(i, 1)">↓</el-button>
          <el-button size="small" circle type="danger" plain @click="store.removeOutlineItem(i)">✕</el-button>
        </div>
      </div>
      <el-button style="margin-top:10px" @click="store.addOutlineItem((reviewCatalog?.pages?.[0]?.index) || 1)">
        + 加一页
      </el-button>
    </el-card>
  </div>
</template>

<style scoped>
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.row { display: flex; align-items: center; gap: 8px; }
.qa { margin-bottom: 12px; }
.qa .q { font-size: 14px; margin-bottom: 4px; }
.slide-row { display: flex; gap: 12px; align-items: flex-start; padding: 10px 0; border-bottom: 1px dashed var(--app-border); }
.seq { width: 24px; height: 24px; flex: none; border-radius: 50%; background: var(--el-color-primary); color: #fff;
  display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 13px; margin-top: 30px; }
.thumb { width: 160px; aspect-ratio: 16/9; object-fit: cover; border: 1px solid var(--app-border); border-radius: 4px; flex: none; background: var(--app-surface-2); }
.fields { flex: 1; }
.ops { display: flex; flex-direction: column; gap: 6px; }
</style>
