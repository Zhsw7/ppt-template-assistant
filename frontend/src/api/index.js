import { API_BASE } from '../config'

async function _handle(r) {
  if (!r.ok) {
    const err = await r.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${r.status}`)
  }
  return r.json()
}
const _JSON = { 'Content-Type': 'application/json' }

const get = (p) => fetch(`${API_BASE}${p}`).then(_handle)
const post = (p, b) => fetch(`${API_BASE}${p}`, { method: 'POST', headers: _JSON, body: JSON.stringify(b || {}) }).then(_handle)
const put = (p, b) => fetch(`${API_BASE}${p}`, { method: 'PUT', headers: _JSON, body: JSON.stringify(b || {}) }).then(_handle)
const del = (p) => fetch(`${API_BASE}${p}`, { method: 'DELETE' }).then(_handle)

// ── 配置 / Provider ──
export const fetchConfig = () => get('/config')
export const selectProvider = (provider) => post('/providers/select', { provider })
export const updateProvider = (name, body) => put(`/providers/${name}/config`, body)

// ── 模板 ──
export const fetchTemplates = () => get('/templates')
export const fetchTemplate = (id) => get(`/templates/${encodeURIComponent(id)}`)
export const rebuildTemplate = (id) => post(`/templates/${encodeURIComponent(id)}/rebuild`)
export const thumbUrl = (id, page) => `${API_BASE}/templates/${encodeURIComponent(id)}/thumb/${page}`

// ── 向导式：规划 + 合成 ──
export const planDeck = (body) => post('/plan', body)
export const composeDeck = (body) => post('/compose', body)

// ── 生成（专家模式） ──
export const fillDeck = (body) => post('/generate/fill', body)
export const exportDeck = (body) => post('/generate/export', body)
export const previewUrl = (file, page) => `${API_BASE}/generate/preview/${encodeURIComponent(file)}/${page}`
export const downloadUrl = (file) => `${API_BASE}/generate/download/${encodeURIComponent(file)}`

// ── 历史记录 ──
export const listHistory = () => get('/history')
export const getHistory = (file) => get(`/history/${encodeURIComponent(file)}`)
export const deleteHistory = (file) => del(`/history/${encodeURIComponent(file)}`)
export const regeneratePage = (file, seq) => post(`/history/${encodeURIComponent(file)}/regenerate-page`, { seq })
