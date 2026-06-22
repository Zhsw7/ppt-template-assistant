<script setup>
import { useTheme } from '../theme'

const { current, themes, setTheme } = useTheme()
</script>

<template>
  <el-dropdown trigger="click" @command="setTheme">
    <el-button size="small" text class="trigger">
      🎨 风格<span class="cur">·{{ themes.find(t => t.id === current)?.label }}</span>
    </el-button>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item v-for="t in themes" :key="t.id" :command="t.id" :class="{ on: t.id === current }">
          <span class="swatch">
            <i v-for="(c, i) in t.preview" :key="i" :style="{ background: c }" />
          </span>
          {{ t.label }}
          <span v-if="t.id === current" class="tick">✓</span>
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<style scoped>
.trigger { color: var(--app-text); }
.cur { color: var(--app-text-dim); margin-left: 2px; }
.swatch { display: inline-flex; gap: 2px; margin-right: 8px; vertical-align: middle; }
.swatch i { width: 10px; height: 14px; border-radius: 2px; display: inline-block; border: 1px solid rgba(127,127,127,.3); }
.tick { margin-left: auto; padding-left: 12px; color: var(--app-accent); }
.on { font-weight: 700; }
</style>
