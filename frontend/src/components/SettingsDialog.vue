<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { usePptStore } from '../stores/ppt'
import { updateProvider, selectProvider } from '../api'

const props = defineProps({ modelValue: Boolean })
const emit = defineEmits(['update:modelValue'])
const store = usePptStore()

const provider = ref('deepseek')
const apiKey = ref('')
const model = ref('')
const saving = ref(false)

watch(() => props.modelValue, (open) => {
  if (open && store.config) {
    provider.value = store.config.active_provider || 'deepseek'
    const pc = store.config.providers?.[provider.value] || {}
    model.value = pc.model || ''
    apiKey.value = ''
  }
})

async function save() {
  saving.value = true
  try {
    await selectProvider(provider.value)
    const body = { model: model.value }
    if (apiKey.value.trim()) body.api_key = apiKey.value.trim()
    await updateProvider(provider.value, body)
    await store.loadInitial()
    ElMessage.success('已保存')
    emit('update:modelValue', false)
  } catch (e) {
    ElMessage.error(e.message)
  } finally { saving.value = false }
}
</script>

<template>
  <el-dialog :model-value="modelValue" @update:model-value="emit('update:modelValue', $event)"
    title="AI 模型设置" width="460px">
    <el-form label-width="90px">
      <el-form-item label="提供商">
        <el-select v-model="provider" style="width: 100%">
          <el-option label="DeepSeek" value="deepseek" />
          <el-option label="OpenAI 兼容" value="openai" />
        </el-select>
      </el-form-item>
      <el-form-item label="模型">
        <el-select v-model="model" filterable allow-create default-first-option
          placeholder="deepseek-v4-flash" style="width:100%">
          <el-option label="deepseek-v4-flash（便宜/快，推荐）" value="deepseek-v4-flash" />
          <el-option label="deepseek-v4-pro（质量优先，更贵）" value="deepseek-v4-pro" />
        </el-select>
      </el-form-item>
      <el-form-item label="API Key">
        <el-input v-model="apiKey" type="password" show-password
          :placeholder="store.config?.providers?.[provider]?.has_key ? '已配置（留空则不改）' : '请输入 API Key'" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="save">保存</el-button>
    </template>
  </el-dialog>
</template>
