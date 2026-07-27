<template>
  <div class="vocab-study page-container">
    <div class="page-header">
      <h1 class="page-title">单词背诵</h1>
      <p class="page-desc">记录每日英语单词背诵，学习时长自动计入英语学科统计</p>
    </div>

    <!-- 统计概览 -->
    <section class="stats-row">
      <div class="stat-card">
        <div class="stat-value">{{ stats.total_minutes }}</div>
        <div class="stat-label">总学习分钟</div>
      </div>
      <div class="stat-card">
        <div class="stat-value accent">{{ stats.total_new_words }}</div>
        <div class="stat-label">新学单词</div>
      </div>
      <div class="stat-card">
        <div class="stat-value accent2">{{ stats.total_review_words }}</div>
        <div class="stat-label">复习单词</div>
      </div>
    </section>

    <!-- 添加/编辑记录 -->
    <section class="form-section">
      <h3 class="section-title">{{ editingId ? '编辑记录' : '添加今日记录' }}</h3>
      <div class="form-row">
        <div class="form-field">
          <label class="form-label">日期</label>
          <input v-model="formDate" type="date" class="form-input" />
        </div>
        <div class="form-field">
          <label class="form-label">学习分钟</label>
          <input v-model.number="formMinutes" type="number" min="1" class="form-input" placeholder="30" />
        </div>
        <div class="form-field">
          <label class="form-label">新词数</label>
          <input v-model.number="formNewWords" type="number" min="0" class="form-input" placeholder="20" />
        </div>
        <div class="form-field">
          <label class="form-label">复习词数</label>
          <input v-model.number="formReviewWords" type="number" min="0" class="form-input" placeholder="15" />
        </div>
        <div class="form-action">
          <button class="btn-save" :disabled="saving" @click="handleSave">
            {{ saving ? '保存中...' : (editingId ? '更新' : '记录') }}
          </button>
          <button v-if="editingId" class="btn-cancel" @click="cancelEdit">取消</button>
        </div>
      </div>
    </section>

    <!-- 历史记录 -->
    <section class="history-section">
      <div class="section-header">
        <h3 class="section-title">历史记录</h3>
        <div class="date-filter">
          <input v-model="filterStart" type="date" class="form-input filter-input" @change="loadHistory" />
          <span class="filter-sep">~</span>
          <input v-model="filterEnd" type="date" class="form-input filter-input" @change="loadHistory" />
        </div>
      </div>

      <div v-if="loading" class="loading-tip">加载中...</div>
      <div v-else-if="stats.records.length === 0" class="empty-tip">还没有记录，开始记录今天的单词背诵吧</div>
      <div v-else class="record-list">
        <div v-for="r in stats.records" :key="r.id" class="record-item">
          <div class="rec-date">{{ r.date }}</div>
          <div class="rec-stats">
            <span class="rec-stat"><em>{{ r.minutes }}</em> 分钟</span>
            <span class="rec-stat"><em>{{ r.new_words }}</em> 新词</span>
            <span class="rec-stat"><em>{{ r.review_words }}</em> 复习</span>
          </div>
          <div class="rec-actions">
            <button class="rec-btn edit" @click="startEdit(r)" title="编辑">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><path d="M11.5 2.5l2 2L7 11H5V9l6.5-6.5z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/><path d="M2 12v2h2l8-8-2-2-8 8z" stroke="currentColor" stroke-width="1.3"/></svg>
            </button>
            <button class="rec-btn delete" @click="handleDelete(r.id)" title="删除">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none"><path d="M3 4h10M6 4V2.5A.5.5 0 016.5 2h3a.5.5 0 01.5.5V4M5 4v9a1 1 0 001 1h4a1 1 0 001-1V4" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>
            </button>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getVocabRecords, saveVocabRecord, deleteVocabRecord } from '@/api/vocab'
import type { VocabRecord } from '@/api/vocab'

const todayStr = computed(() => {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
})

const stats = ref({ total_minutes: 0, total_new_words: 0, total_review_words: 0, records_count: 0, records: [] as VocabRecord[] })
const loading = ref(false)
const saving = ref(false)
const editingId = ref<string | null>(null)

// 表单
const formDate = ref(todayStr.value)
const formMinutes = ref(30)
const formNewWords = ref(20)
const formReviewWords = ref(15)

// 查询范围（默认最近 30 天）
const filterStart = ref((() => {
  const d = new Date()
  d.setDate(d.getDate() - 30)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
})())
const filterEnd = ref(todayStr.value)

function today() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

async function loadData() {
  // 加载概览（全部历史）
  const allStats = await getVocabRecords({ start_date: '2000-01-01', end_date: '2099-12-31' })
  stats.value.total_minutes = allStats.total_minutes
  stats.value.total_new_words = allStats.total_new_words
  stats.value.total_review_words = allStats.total_review_words
}

async function loadHistory() {
  loading.value = true
  try {
    const result = await getVocabRecords({
      start_date: filterStart.value,
      end_date: filterEnd.value,
    })
    stats.value.records = result.records
    stats.value.records_count = result.records_count
  } catch { /* silent */ }
  finally { loading.value = false }
}

async function handleSave() {
  if (!formMinutes.value || formMinutes.value < 1) {
    ElMessage.warning('请输入学习分钟数')
    return
  }
  saving.value = true
  try {
    await saveVocabRecord({
      date: formDate.value,
      minutes: formMinutes.value,
      new_words: formNewWords.value || 0,
      review_words: formReviewWords.value || 0,
    })
    ElMessage.success(editingId.value ? '已更新' : '已记录')
    cancelEdit()
    await loadData()
    await loadHistory()
  } catch {
    ElMessage.error('保存失败')
  }
  finally { saving.value = false }
}

function startEdit(r: VocabRecord) {
  editingId.value = r.id
  formDate.value = r.date
  formMinutes.value = r.minutes
  formNewWords.value = r.new_words
  formReviewWords.value = r.review_words
}

function cancelEdit() {
  editingId.value = null
  formDate.value = today()
  formMinutes.value = 30
  formNewWords.value = 20
  formReviewWords.value = 15
}

async function handleDelete(id: string) {
  try {
    await ElMessageBox.confirm('确定删除这条记录？学习时长也会相应扣除。', '确认删除')
  } catch { return }
  try {
    await deleteVocabRecord(id)
    ElMessage.success('已删除')
    await loadData()
    await loadHistory()
  } catch {
    ElMessage.error('删除失败')
  }
}

onMounted(() => {
  loadData()
  loadHistory()
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.vocab-study {
  max-width: 800px;
  margin: 0 auto;
  padding: 32px 24px 80px;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-family: $font-display;
  font-size: $font-size-xxl;
  font-weight: $font-weight-medium;
  color: $text-primary;
  margin: 0 0 6px;
  letter-spacing: -0.01em;
}

.page-desc {
  font-size: $font-size-sm;
  color: $text-secondary;
  margin: 0;
}

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 28px;
}

.stat-card {
  padding: 22px 20px;
  @include glass(0.72, 16px);
  border-radius: $border-radius-lg;
  text-align: center;
  transition: box-shadow $duration-base $ease-spring, transform $duration-base $ease-spring;
  &:hover {
    box-shadow: $ring-warm;
    transform: translateY(-1px);
  }
}

.stat-value {
  font-size: 30px;
  font-weight: $font-weight-heavy;
  color: $primary-color;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
  &.accent { color: #17a34a; }
  &.accent2 { color: #2563eb; }
}

.stat-label {
  font-size: 12px;
  color: $text-secondary;
  margin-top: 4px;
}

/* 表单区域 */
.form-section {
  @include glass(0.72, 16px);
  border-radius: $border-radius-lg;
  padding: 24px;
  margin-bottom: 28px;
}

.section-title {
  font-family: $font-display;
  font-size: $font-size-lg;
  font-weight: $font-weight-medium;
  color: $text-primary;
  margin: 0 0 16px;
  letter-spacing: -0.01em;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr auto;
  gap: 12px;
  align-items: end;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.form-label {
  font-size: 12px;
  color: $text-secondary;
  font-weight: $font-weight-medium;
}

.form-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid $border-color;
  border-radius: $border-radius-sm;
  font-size: $font-size-sm;
  font-family: inherit;
  background: $bg-elevated;
  color: $text-primary;
  outline: none;
  transition: border-color $duration-fast $ease-spring, box-shadow $duration-fast $ease-spring;
  box-sizing: border-box;
  &:focus {
    border-color: $primary-color;
    box-shadow: 0 0 0 2px $primary-soft;
  }
  &::placeholder { color: $text-placeholder; }
}

.form-action {
  display: flex;
  gap: 8px;
  align-items: center;
}

.btn-save {
  padding: 8px 20px;
  border: none;
  border-radius: $border-radius-sm;
  background: $primary-color;
  color: #fff;
  font-size: $font-size-sm;
  font-weight: $font-weight-medium;
  font-family: inherit;
  cursor: pointer;
  white-space: nowrap;
  transition: background $duration-fast $ease-spring, transform $duration-fast $ease-spring;
  &:hover { background: $primary-light; transform: translateY(-1px); }
  &:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
}

.btn-cancel {
  padding: 8px 14px;
  border: 1px solid $border-color;
  border-radius: $border-radius-sm;
  background: transparent;
  color: $text-secondary;
  font-size: $font-size-sm;
  font-family: inherit;
  cursor: pointer;
  white-space: nowrap;
  transition: all $duration-fast $ease-spring;
  &:hover { color: $text-primary; border-color: $ring-warm; }
}

/* 历史记录 */
.history-section {
  @include glass(0.72, 16px);
  border-radius: $border-radius-lg;
  padding: 24px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
  .section-title { margin-bottom: 0; }
}

.date-filter {
  display: flex;
  align-items: center;
  gap: 6px;
}

.filter-input {
  width: 140px;
}

.filter-sep {
  color: $text-placeholder;
  font-size: $font-size-sm;
}

.loading-tip,
.empty-tip {
  text-align: center;
  color: $text-secondary;
  padding: 40px 0;
  font-size: $font-size-sm;
}

.record-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.record-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: $border-radius-base;
  background: $bg-elevated;
  transition: background $duration-fast $ease-spring;
  &:hover { background: $bg-muted; }
}

.rec-date {
  font-size: $font-size-sm;
  font-weight: $font-weight-medium;
  color: $text-primary;
  min-width: 90px;
  font-variant-numeric: tabular-nums;
}

.rec-stats {
  display: flex;
  gap: 16px;
  flex: 1;
  margin: 0 16px;
}

.rec-stat {
  font-size: $font-size-sm;
  color: $text-secondary;
  em {
    font-style: normal;
    font-weight: $font-weight-bold;
    color: $text-primary;
    font-variant-numeric: tabular-nums;
  }
}

.rec-actions {
  display: flex;
  gap: 4px;
}

.rec-btn {
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: $border-radius-sm;
  background: transparent;
  color: $text-placeholder;
  cursor: pointer;
  transition: all $duration-fast $ease-spring;
  &:hover { background: $bg-muted; }
  &.edit:hover { color: $primary-color; }
  &.delete:hover { color: $danger-color; }
}

@media (max-width: 640px) {
  .form-row {
    grid-template-columns: 1fr 1fr;
  }
  .record-item {
    flex-wrap: wrap;
    gap: 8px;
  }
  .rec-stats {
    margin: 0;
  }
}
</style>
