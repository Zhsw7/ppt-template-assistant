import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import * as api from '../api'

const DRAFT_KEY = 'ppt-draft-v1'

export const usePptStore = defineStore('ppt', () => {
  const mode = ref('wizard')          // 'wizard' 向导 | 'expert' 专家（底层链路区分，顶层不再暴露）
  const view = ref('home')            // 视图路由: home|review|result|templates|pick|fill
  const step = ref(1)                 // 专家模式: 1选模板 2勾页 3填内容 4预览
  const config = ref(null)
  const templates = ref([])

  // ── 向导式状态 ──
  const wstep = ref(1)                // 1贴文章 2方案评审 3预览
  const article = ref('')
  const targetPages = ref(null)
  const wconstraints = ref('')
  const plan = ref(null)             // {template_id,reason,target_pages,outline:[{src,title,brief}],questions:[]}
  const answers = ref({})            // q -> a
  const reviewCatalog = ref(null)    // 选中模板的 catalog（取缩略图/字段）
  const templateId = ref('')
  const catalog = ref(null)           // {pages:[...]}
  const selected = ref([])            // 有序的原始页号
  const topic = ref('')
  const instructions = ref('')
  const formPages = ref([])           // [{index,desc,fields,values}]
  const exportResult = ref(null)      // {file,pages,preview_ok,preview_err}
  const busy = ref('')                // '', 'ai', 'export', 'load'
  const error = ref('')

  // ── 历史记录 / 草稿 ──
  const history = ref([])             // [{file,mode,template_name,title,created_at,pages,preview_ready,legacy}]
  const draftRestored = ref(false)    // 本次会话是否恢复过草稿（用于提示）
  let draftReady = false              // 初始恢复完成前不写草稿，避免覆盖
  let draftTimer = null

  const renderAvailable = computed(() => !!config.value?.render_available)
  const hasKey = computed(() => {
    const ap = config.value?.active_provider
    return !!config.value?.providers?.[ap]?.has_key
  })
  const pageMap = computed(() => {
    const m = {}
    for (const p of catalog.value?.pages || []) m[p.index] = p
    return m
  })

  async function loadInitial() {
    busy.value = 'load'; error.value = ''
    try {
      config.value = await api.fetchConfig()
      templates.value = (await api.fetchTemplates()).templates || []
      await loadHistory()
      await restoreDraft()
    } catch (e) { error.value = e.message } finally {
      busy.value = ''
      draftReady = true   // 恢复完成后才开始记录草稿
    }
  }

  // ── 草稿（localStorage 自动保存/恢复）──
  function snapshotDraft() {
    return {
      mode: mode.value, view: view.value, wstep: wstep.value, step: step.value,
      article: article.value, targetPages: targetPages.value, wconstraints: wconstraints.value,
      plan: plan.value, answers: answers.value,
      templateId: templateId.value, selected: selected.value, topic: topic.value,
      instructions: instructions.value, formPages: formPages.value,
    }
  }
  function saveDraft() {
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify(snapshotDraft())) } catch (e) { /* 忽略配额/隐私模式 */ }
  }
  function clearDraft() {
    try { localStorage.removeItem(DRAFT_KEY) } catch (e) { /* noop */ }
  }
  async function restoreDraft() {
    let d = null
    try { d = JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null') } catch (e) { d = null }
    if (!d) return
    const hasContent = (d.article && d.article.trim()) || d.plan ||
      (d.formPages && d.formPages.length) || (d.topic && d.topic.trim())
    if (!hasContent) return
    mode.value = d.mode || 'wizard'
    article.value = d.article || ''
    targetPages.value = d.targetPages ?? null
    wconstraints.value = d.wconstraints || ''
    plan.value = d.plan || null
    answers.value = d.answers || {}
    templateId.value = d.templateId || ''
    selected.value = d.selected || []
    topic.value = d.topic || ''
    instructions.value = d.instructions || ''
    formPages.value = d.formPages || []
    try {
      if (mode.value === 'wizard' && plan.value && (d.wstep || 1) >= 2) {
        reviewCatalog.value = await api.fetchTemplate(plan.value.template_id)
        wstep.value = d.wstep
        view.value = (d.view && d.view !== 'home') ? d.view : 'review'
      } else if (mode.value === 'expert' && templateId.value && (d.step || 1) >= 2) {
        catalog.value = await api.fetchTemplate(templateId.value)
        step.value = d.step
        view.value = (d.view && d.view !== 'home') ? d.view : 'fill'
      } else {
        view.value = 'home'
      }
    } catch (e) { view.value = 'home' /* catalog 没了就回首页，文本仍在 */ }
    draftRestored.value = true
  }

  // ── 历史记录 actions ──
  async function loadHistory() {
    try { history.value = (await api.listHistory()).records || [] } catch (e) { /* 历史不可用不影响主流程 */ }
  }
  async function removeHistory(file) {
    try { await api.deleteHistory(file); await loadHistory() }
    catch (e) { error.value = e.message }
  }
  async function loadFromHistory(file) {
    busy.value = 'load'; error.value = ''
    try {
      const rec = await api.getHistory(file)
      reset()  // 清掉当前状态（含草稿），随后用历史覆盖
      if (rec.mode === 'expert') {
        mode.value = 'expert'
        templateId.value = rec.template_id
        catalog.value = await api.fetchTemplate(rec.template_id)
        const asm = rec.assembly || []
        selected.value = asm.map((a) => Number(a.index ?? a.src))
        formPages.value = asm.map((a) => {
          const idx = Number(a.index ?? a.src)
          const p = pageMap.value[idx] || {}
          return { index: idx, desc: p.desc, fields: p.fields || [], values: { ...(a.values || {}) } }
        })
        step.value = 3
        view.value = 'fill'
      } else {
        mode.value = 'wizard'
        const inp = rec.inputs || {}
        article.value = inp.article || ''
        wconstraints.value = inp.constraints || ''
        answers.value = {}
        for (const qa of (inp.answers || [])) answers.value[qa.q] = qa.a
        plan.value = {
          template_id: rec.template_id,
          reason: '（载自历史记录，可继续修改后重新生成）',
          target_pages: rec.pages,
          outline: (inp.outline || []).map((o) => ({ src: o.src, title: o.title || '', brief: o.brief || '' })),
          questions: (inp.answers || []).map((qa) => qa.q),
        }
        reviewCatalog.value = await api.fetchTemplate(rec.template_id)
        wstep.value = 2
        view.value = 'review'
      }
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }
  async function regeneratePage(pageNo) {
    // pageNo：预览里的 1 基页号 → assembly 下标 = pageNo-1
    if (!exportResult.value?.file) return null
    return api.regeneratePage(exportResult.value.file, pageNo - 1)
  }

  async function chooseTemplate(id) {
    busy.value = 'load'; error.value = ''
    try {
      mode.value = 'expert'
      templateId.value = id
      catalog.value = await api.fetchTemplate(id)
      selected.value = []
      formPages.value = []
      exportResult.value = null
      step.value = 2
      view.value = 'pick'
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  function isSelected(idx) { return selected.value.includes(idx) }
  function togglePage(idx) {
    const i = selected.value.indexOf(idx)
    if (i >= 0) selected.value.splice(i, 1)
    else selected.value.push(idx)
  }
  function movePage(idx, dir) {
    const i = selected.value.indexOf(idx)
    const j = i + dir
    if (i < 0 || j < 0 || j >= selected.value.length) return
    const a = selected.value
    ;[a[i], a[j]] = [a[j], a[i]]
  }

  function buildForm() {
    // 按 selected 顺序，用模板原示例预填（AI 之前/手动模式）
    formPages.value = selected.value.map((idx) => {
      const p = pageMap.value[idx]
      const values = {}
      for (const f of p.fields) values[String(f.id)] = f.sample || ''
      return { index: idx, desc: p.desc, fields: p.fields, values }
    })
  }

  function gotoContent() {
    if (!selected.value.length) return
    buildForm()
    step.value = 3
    view.value = 'fill'
  }
  function goView(v) { view.value = v }

  async function runAI() {
    busy.value = 'ai'; error.value = ''
    try {
      const res = await api.fillDeck({
        template_id: templateId.value,
        topic: topic.value,
        pages: selected.value,
        instructions: instructions.value,
      })
      // 按 selected 顺序对齐
      const byIdx = {}
      for (const pg of res.pages) byIdx[pg.index] = pg
      formPages.value = selected.value.map((idx) => byIdx[idx]).filter(Boolean)
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  async function doExport() {
    busy.value = 'export'; error.value = ''
    try {
      const selections = formPages.value.map((p) => ({ index: p.index, values: p.values }))
      exportResult.value = await api.exportDeck({ template_id: templateId.value, selections })
      step.value = 4
      view.value = 'result'
      loadHistory()
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  function reset() {
    mode.value = 'wizard'; view.value = 'home'
    step.value = 1; templateId.value = ''; catalog.value = null
    selected.value = []; formPages.value = []; exportResult.value = null
    topic.value = ''; instructions.value = ''
    wstep.value = 1; article.value = ''; targetPages.value = null
    wconstraints.value = ''; plan.value = null; answers.value = {}
    reviewCatalog.value = null
    draftRestored.value = false
    clearDraft()
  }

  // ── 向导式 actions ──
  const reviewPageMap = computed(() => {
    const m = {}
    for (const p of reviewCatalog.value?.pages || []) m[p.index] = p
    return m
  })

  async function runPlan() {
    busy.value = 'plan'; error.value = ''
    try {
      plan.value = await api.planDeck({
        article: article.value,
        target_pages: targetPages.value || null,
        constraints: wconstraints.value,
      })
      reviewCatalog.value = await api.fetchTemplate(plan.value.template_id)
      answers.value = {}
      wstep.value = 2
      view.value = 'review'
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  async function switchReviewTemplate(id) {
    busy.value = 'load'; error.value = ''
    try {
      plan.value.template_id = id
      reviewCatalog.value = await api.fetchTemplate(id)
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  function addOutlineItem(src) { plan.value.outline.push({ src, title: '', brief: '' }) }
  function removeOutlineItem(i) { plan.value.outline.splice(i, 1) }
  function moveOutline(i, dir) {
    const j = i + dir, a = plan.value.outline
    if (j < 0 || j >= a.length) return
    ;[a[i], a[j]] = [a[j], a[i]]
  }

  async function runCompose() {
    busy.value = 'export'; error.value = ''
    try {
      const ans = (plan.value.questions || []).map((q) => ({ q, a: answers.value[q] || '' }))
      exportResult.value = await api.composeDeck({
        template_id: plan.value.template_id,
        article: article.value,
        outline: plan.value.outline,
        answers: ans,
        constraints: wconstraints.value,
      })
      wstep.value = 3
      view.value = 'result'
      loadHistory()
    } catch (e) { error.value = e.message } finally { busy.value = '' }
  }

  // ── 草稿自动保存：监听可编辑状态，debounce 写入 ──
  watch(
    [mode, view, wstep, step, article, targetPages, wconstraints, plan, answers,
      templateId, selected, topic, instructions, formPages],
    () => {
      if (!draftReady) return
      clearTimeout(draftTimer)
      draftTimer = setTimeout(saveDraft, 500)
    },
    { deep: true },
  )

  return {
    mode, view, step, config, templates, templateId, catalog, selected, topic, instructions,
    formPages, exportResult, busy, error,
    renderAvailable, hasKey, pageMap,
    loadInitial, chooseTemplate, isSelected, togglePage, movePage,
    gotoContent, goView, runAI, doExport, reset,
    // wizard
    wstep, article, targetPages, wconstraints, plan, answers, reviewCatalog, reviewPageMap,
    runPlan, switchReviewTemplate, addOutlineItem, removeOutlineItem, moveOutline, runCompose,
    // 历史 / 草稿
    history, draftRestored, loadHistory, removeHistory, loadFromHistory, regeneratePage, clearDraft,
  }
})
