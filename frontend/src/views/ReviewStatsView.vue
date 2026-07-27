<template>
  <div class="analytics-page" v-loading="loading">
    <section class="analytics-hero">
      <div>
        <span class="eyebrow">LEARNING SIGNALS</span>
        <h1>学习数据，不只是一串累计时长。</h1>
        <p>{{ insight }}</p>
      </div>
      <div class="range-control">
        <button v-for="days in [7, 14, 30]" :key="days" :class="{ active: rangeDays === days }" @click="setRange(days)">{{ days }} 天</button>
      </div>
    </section>

    <section class="date-strip">
      <el-date-picker v-model="fromDate" type="date" value-format="YYYY-MM-DD" format="YYYY-MM-DD" :clearable="false" @change="load" />
      <span>到</span>
      <el-date-picker v-model="toDate" type="date" value-format="YYYY-MM-DD" format="YYYY-MM-DD" :clearable="false" @change="load" />
      <span class="source-note">自动汇总视频心跳、专注计时、任务与课程进度</span>
    </section>

    <template v-if="analytics">
      <section class="metric-grid">
        <article class="metric-card featured">
          <span>有效学习时长</span>
          <strong>{{ formatMinutes(analytics.summary.study_minutes) }}</strong>
          <small>{{ analytics.summary.active_days }} 个活跃日 · 连续 {{ analytics.summary.streak_days }} 天</small>
        </article>
        <article class="metric-card">
          <span>任务完成率</span>
          <strong>{{ analytics.summary.completion_rate }}%</strong>
          <small>{{ analytics.summary.tasks_completed }} / {{ analytics.summary.tasks_total }} 项完成</small>
        </article>
        <article class="metric-card">
          <span>按时完成率</span>
          <strong>{{ valueOrDash(analytics.summary.on_time_rate, '%') }}</strong>
          <small>仅统计设置预计完成时间的任务</small>
        </article>
        <article class="metric-card">
          <span>章节进度</span>
          <strong>{{ analytics.summary.completed_chapters }}<i>/{{ analytics.summary.total_chapters }}</i></strong>
          <small>当前已选课程的视频完成情况</small>
        </article>
      </section>

      <section class="analytics-grid">
        <article class="panel trend-panel">
          <header><div><span class="panel-kicker">RHYTHM</span><h2>每日学习节奏</h2></div><strong>{{ formatMinutes(averageMinutes) }} / 日</strong></header>
          <div class="trend-chart">
            <div v-for="day in analytics.daily" :key="day.date" class="trend-column">
              <div class="bar-track"><i :style="{ height: barHeight(day.study_minutes) }"><em>{{ day.study_minutes || '' }}</em></i></div>
              <span>{{ shortDate(day.date) }}</span>
            </div>
          </div>
          <div class="legend"><span><i class="dot study" />有效分钟</span><span>视频与专注重叠时取较大值，避免重复计算</span></div>
        </article>

        <article class="panel subject-panel">
          <header><div><span class="panel-kicker">DISTRIBUTION</span><h2>学科投入</h2></div></header>
          <div v-if="analytics.subjects.length" class="subject-chart">
            <div
              class="subject-pie"
              :style="{ background: subjectPieGradient }"
              role="img"
              :aria-label="subjectPieLabel"
            />
            <div class="subject-legend">
              <div v-for="(subject, index) in analytics.subjects" :key="subject.subject_id" class="subject-legend-row">
                <i :style="{ backgroundColor: subjectColors[index % subjectColors.length] }" />
                <div>
                  <strong>{{ subject.subject_name }}</strong>
                  <span>{{ formatMinutes(subject.minutes) }}</span>
                </div>
                <small>{{ subject.percentage }}%</small>
              </div>
            </div>
          </div>
          <div v-else class="panel-empty">这段时间还没有可归属到学科的学习记录。</div>
        </article>
      </section>

      <section class="health-grid">
        <article class="health-card">
          <span>时间预估准确度</span>
          <strong>{{ valueOrDash(analytics.summary.estimate_accuracy, '%') }}</strong>
          <p>越接近 100%，说明任务拆分和时长判断越稳定。</p>
        </article>
        <article class="health-card">
          <span>计划 / 实际</span>
          <strong>{{ analytics.summary.planned_minutes }} <i>/ {{ analytics.summary.reported_task_minutes }} 分钟</i></strong>
          <p>实际值来自完成任务时记录，不与心跳时长重复相加。</p>
        </article>
      </section>
    </template>

    <section v-else-if="!loading" class="empty-state">
      <span>NO SIGNAL YET</span><h2>还没有足够的数据</h2><p>开始一项任务或观看课程后，这里会自动形成趋势。</p>
      <el-button type="primary" @click="$router.push('/tasks')">去布置任务</el-button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchLearningAnalytics } from '@/api/tasks'
import type { LearningAnalytics } from '@/api/tasks'

function localDateString(date = new Date()) {
  const offset = date.getTimezoneOffset() * 60_000
  return new Date(date.getTime() - offset).toISOString().slice(0, 10)
}

const loading = ref(false)
const analytics = ref<LearningAnalytics | null>(null)
const rangeDays = ref(14)
const toDate = ref(localDateString())
const fromDate = ref('')

const maxMinutes = computed(() => Math.max(1, ...(analytics.value?.daily.map(day => day.study_minutes) || [1])))
const averageMinutes = computed(() => {
  if (!analytics.value?.daily.length) return 0
  return Math.round(analytics.value.summary.study_minutes / analytics.value.daily.length)
})
const subjectColors = ['#355548', '#bd714f', '#d9a35f', '#76937f', '#8b6f62', '#b7a58c']
const subjectPieGradient = computed(() => {
  const subjects = analytics.value?.subjects || []
  if (!subjects.length) return '#eee9df'
  let cursor = 0
  const stops = subjects.map((subject, index) => {
    const start = cursor
    cursor += Math.max(0, subject.percentage)
    return `${subjectColors[index % subjectColors.length]} ${start}% ${cursor}%`
  })
  if (cursor < 100) stops.push(`#eee9df ${cursor}% 100%`)
  return `conic-gradient(from -90deg, ${stops.join(', ')})`
})
const subjectPieLabel = computed(() =>
  (analytics.value?.subjects || [])
    .map(subject => `${subject.subject_name} ${subject.percentage}%`)
    .join('，')
)
const insight = computed(() => {
  const summary = analytics.value?.summary
  if (!summary) return '把真实的学习行为整理成可行动的反馈。'
  if (!summary.tasks_total && !summary.study_minutes) return '完成一次学习或任务后，我们会从这里开始建立你的节奏。'
  if (summary.completion_rate >= 80) return `这段时间完成率 ${summary.completion_rate}%，执行稳定。下一步关注预估是否准确。`
  if (summary.tasks_total) return `已完成 ${summary.tasks_completed} 项任务。与其继续加量，不如先收拢未完成项。`
  return `累计有效学习 ${formatMinutes(summary.study_minutes)}，继续保持连续性。`
})

function setRange(days: number) {
  rangeDays.value = days
  const end = new Date(`${toDate.value}T12:00:00`)
  const start = new Date(end)
  start.setDate(start.getDate() - days + 1)
  fromDate.value = localDateString(start)
  load()
}

async function load() {
  loading.value = true
  try {
    analytics.value = await fetchLearningAnalytics(fromDate.value, toDate.value)
  } catch (error: any) {
    analytics.value = null
    ElMessage.error(error?.response?.data?.detail || '学习数据加载失败')
  } finally {
    loading.value = false
  }
}

function formatMinutes(minutes: number) {
  if (minutes < 60) return `${minutes} 分钟`
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return rest ? `${hours} 小时 ${rest} 分` : `${hours} 小时`
}

function valueOrDash(value: number | null, suffix = '') {
  return value == null ? '--' : `${value}${suffix}`
}

function shortDate(date: string) {
  return `${Number(date.slice(5, 7))}/${Number(date.slice(8, 10))}`
}

function barHeight(minutes: number) {
  if (!minutes) return '3px'
  return `${Math.max(8, Math.round(minutes / maxMinutes.value * 100))}%`
}

onMounted(() => setRange(14))
</script>

<style scoped>
.analytics-page { max-width: 1180px; margin: 0 auto; padding: 28px 24px 72px; color: #262824; }
.analytics-hero { display: flex; align-items: flex-end; justify-content: space-between; gap: 30px; padding: 34px 36px; border: 1px solid #ded8cb; border-radius: 24px; background: radial-gradient(circle at 82% 20%, rgba(210,143,74,.16), transparent 28%), linear-gradient(140deg, #f8f5ed, #ebe7db); }
.eyebrow,.panel-kicker { font: 600 11px ui-monospace, monospace; letter-spacing: .16em; color: #a75d3e; }
.analytics-hero h1 { max-width: 720px; margin: 10px 0; font: 500 clamp(28px, 3.2vw, 43px)/1.16 Georgia, 'Songti SC', serif; }
.analytics-hero p { margin: 0; color: #6f6d66; line-height: 1.7; }
.range-control { display: flex; flex-shrink: 0; padding: 4px; border: 1px solid #d7d0c3; border-radius: 999px; background: rgba(255,255,255,.65); }
.range-control button { padding: 8px 13px; border: 0; border-radius: 999px; color: #6a675f; background: transparent; cursor: pointer; }
.range-control button.active { color: #fff; background: #344d42; }
.date-strip { display: flex; align-items: center; gap: 10px; margin: 18px 0; padding: 10px 14px; border: 1px solid #e4ded3; border-radius: 14px; background: rgba(255,255,255,.65); }
.source-note { margin-left: auto; color: #8b857b; font-size: 12px; }
.metric-grid { display: grid; grid-template-columns: 1.25fr repeat(3, 1fr); gap: 12px; }
.metric-card { display: flex; min-height: 128px; flex-direction: column; justify-content: center; padding: 22px; border: 1px solid #e4ded3; border-radius: 18px; background: rgba(255,255,255,.8); }
.metric-card.featured { color: #f8f5ed; border-color: #344d42; background: linear-gradient(145deg, #263e35, #466050); }
.metric-card span { color: #827c72; font-size: 12px; }
.metric-card.featured span,.metric-card.featured small { color: rgba(255,255,255,.62); }
.metric-card strong { margin: 8px 0 5px; font-size: 29px; font-weight: 600; }
.metric-card strong i { color: #9a958d; font-size: 16px; font-style: normal; font-weight: 500; }
.metric-card small { color: #99938a; line-height: 1.45; }
.analytics-grid { display: grid; grid-template-columns: 1.65fr 1fr; gap: 12px; margin-top: 12px; }
.panel { min-height: 330px; padding: 24px; border: 1px solid #e4ded3; border-radius: 18px; background: rgba(255,255,255,.8); }
.panel header { display: flex; align-items: flex-start; justify-content: space-between; }
.panel h2 { margin: 5px 0 0; font: 500 22px Georgia, 'Songti SC', serif; }
.panel header > strong { color: #a75d3e; font-size: 13px; }
.trend-chart { display: flex; height: 205px; align-items: stretch; gap: 7px; margin-top: 20px; }
.trend-column { display: flex; min-width: 0; flex: 1; flex-direction: column; align-items: center; gap: 8px; }
.bar-track { display: flex; width: 100%; height: 172px; align-items: flex-end; justify-content: center; border-radius: 7px; background: linear-gradient(to top, rgba(59,82,70,.045), transparent); }
.bar-track i { position: relative; display: block; width: min(24px, 72%); min-height: 3px; border-radius: 8px 8px 3px 3px; background: linear-gradient(to top, #355548, #78a085); transition: height .35s ease; }
.bar-track em { position: absolute; top: -18px; left: 50%; color: #777168; font-size: 9px; font-style: normal; transform: translateX(-50%); }
.trend-column > span { color: #928c82; font-size: 10px; }
.legend { display: flex; justify-content: space-between; gap: 20px; margin-top: 14px; color: #979188; font-size: 11px; }
.dot { display: inline-block; width: 7px; height: 7px; margin-right: 5px; border-radius: 50%; background: #557966; }
.subject-chart { display: grid; grid-template-columns: minmax(130px, 170px) minmax(0, 1fr); align-items: center; gap: 24px; margin-top: 28px; }
.subject-pie { width: 100%; aspect-ratio: 1; border-radius: 50%; box-shadow: inset 0 0 0 1px rgba(38,40,36,.06), 0 10px 30px rgba(52,77,66,.09); }
.subject-legend { display: flex; min-width: 0; flex-direction: column; gap: 12px; }
.subject-legend-row { display: grid; grid-template-columns: 9px minmax(0, 1fr) auto; align-items: center; gap: 9px; }
.subject-legend-row > i { width: 9px; height: 9px; border-radius: 50%; }
.subject-legend-row > div { display: flex; min-width: 0; flex-direction: column; gap: 2px; }
.subject-legend-row strong { overflow: hidden; font-size: 13px; text-overflow: ellipsis; white-space: nowrap; }
.subject-legend-row span,.subject-legend-row small { color: #8a847a; font-size: 11px; }
.subject-legend-row small { font-variant-numeric: tabular-nums; }
.panel-empty { display: grid; min-height: 230px; place-items: center; color: #999187; text-align: center; }
.health-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-top: 12px; }
.health-card { padding: 22px; border: 1px solid #e4ded3; border-radius: 18px; background: #f6f2e9; }
.health-card > span { color: #837d73; font-size: 12px; }
.health-card > strong { display: block; margin: 10px 0; font-size: 25px; }
.health-card > strong i { color: #777168; font-size: 14px; font-style: normal; }
.health-card p { margin: 0; color: #8a847a; font-size: 12px; line-height: 1.6; }
.empty-state { padding: 80px 20px; border: 1px dashed #d5cdbf; border-radius: 20px; text-align: center; }
.empty-state > span { font: 600 11px ui-monospace, monospace; letter-spacing: .16em; color: #a75d3e; }
.empty-state h2 { margin: 9px 0 5px; font-family: Georgia, 'Songti SC', serif; }
.empty-state p { margin: 0 0 18px; color: #8a847a; }
@media (max-width: 800px) {
  .analytics-page { padding: 16px 12px 88px; }
  .analytics-hero { align-items: stretch; flex-direction: column; padding: 25px 20px; }
  .range-control { align-self: flex-start; }
  .date-strip { align-items: stretch; flex-direction: column; }
  .date-strip > span:not(.source-note) { display: none; }
  .source-note { margin-left: 0; }
  .metric-grid,.analytics-grid,.health-grid { grid-template-columns: 1fr; }
  .trend-chart { gap: 3px; overflow-x: auto; }
  .trend-column { min-width: 24px; }
  .subject-chart { grid-template-columns: minmax(120px, 160px) minmax(0, 1fr); }
}
@media (max-width: 480px) {
  .subject-chart { grid-template-columns: 1fr; justify-items: center; }
  .subject-pie { width: min(210px, 74vw); }
  .subject-legend { width: 100%; }
}
</style>
