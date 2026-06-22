<script setup>
import { storeToRefs } from 'pinia'
import { usePptStore } from '../stores/ppt'

const store = usePptStore()
const { topic, instructions, formPages, busy, hasKey } = storeToRefs(store)
</script>

<template>
  <div>
    <div class="bar">
      <el-button text @click="store.goView('pick')">← 改选页面</el-button>
      <el-button type="success" :loading="busy === 'export'" @click="store.doExport()">
        生成 PPT →
      </el-button>
    </div>

    <el-card shadow="never" style="margin-bottom: 16px">
      <el-form label-width="72px">
        <el-form-item label="主题">
          <el-input v-model="topic" placeholder="例如：莱茵生命2025年度技术汇报" />
        </el-form-item>
        <el-form-item label="补充要求">
          <el-input v-model="instructions" type="textarea" :rows="2"
            placeholder="可选：风格、重点、受众等" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="busy === 'ai'" :disabled="!topic || !hasKey"
            @click="store.runAI()">
            ✨ AI 一键生成各页文字
          </el-button>
          <span v-if="!hasKey" class="muted" style="margin-left: 10px">请先在「设置」里填 API Key</span>
          <span v-else class="muted" style="margin-left: 10px">生成后可逐字段手动修改</span>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-for="(p, pi) in formPages" :key="p.index" shadow="never" class="page-card">
      <template #header>
        <b>第 {{ pi + 1 }} 张</b>（模板第 {{ p.index }} 页）
        <span class="muted">— {{ p.desc }}</span>
      </template>
      <el-empty v-if="!p.fields.length" :image-size="60" description="此页为纯图片/装饰页，无需填字" />
      <el-form v-else label-position="top">
        <el-form-item v-for="f in p.fields" :key="f.id">
          <template #label>
            <span>{{ f.name }}</span>
            <el-tag v-if="f.is_title" size="small" type="warning" style="margin-left:6px">标题</el-tag>
            <span class="muted" style="margin-left:6px">≤{{ f.budget }}字</span>
          </template>
          <el-input
            v-model="p.values[String(f.id)]"
            :type="f.lines > 1 || f.budget > 24 ? 'textarea' : 'text'"
            :autosize="{ minRows: 1, maxRows: 5 }"
          />
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.page-card { margin-bottom: 14px; }
</style>
