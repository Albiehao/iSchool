<template>
  <div class="study-timer" :class="{ 'is-fullscreen': isFullscreen, 'is-light': isLightMode }">

    <button v-if="isFullscreen" class="exit-btn" @click="exitFullscreen">
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none"><path d="M3 3h5v5H3V3zM10 3h5v5h-5V3zM3 10h5v5H3v-5zM10 10h5v5h-5v-5z" stroke="currentColor" stroke-width="1.4"/></svg>
      退出全屏
    </button>

    <div class="timer-container">
      <!-- 页内工具栏 -->
      <div class="toolbar">
        <button class="tool-btn" @click="isLightMode = !isLightMode">
          <svg v-if="!isLightMode" width="16" height="16" viewBox="0 0 16 16" fill="none">
            <circle cx="8" cy="8" r="4" fill="currentColor"/>
            <path d="M8 1v2M8 13v2M15 8h-2M3 8H1M13 3l-1.5 1.5M4.5 11.5L3 13M13 13l-1.5-1.5M4.5 4.5L3 3" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>
          </svg>
          <svg v-else width="16" height="16" viewBox="0 0 16 16" fill="none">
            <path d="M8 2a6 6 0 000 12c.7 0 1.4-.1 2-.3a5 5 0 01-2-9.7c-.6-.2-1.3-.3-2-.3z" fill="currentColor"/>
          </svg>
        </button>
        <button class="tool-btn" @click="toggleFullscreen">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 6V3h3M13 6V3h-3M3 10v3h3M13 10v3h-3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M3 3l5 5M13 3l-5 5M3 13l5-5M13 13l-5-5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>
        </button>
      </div>

      <!-- 科目选择 -->
      <div class="subject-area">
        <div class="custom-select" @click="showSubjectMenu = !showSubjectMenu">
          <span class="select-label">{{ selectedSubject ? getSubjectName(selectedSubject) : '选择学习科目' }}</span>
          <svg class="select-arrow" :class="{ open: showSubjectMenu }" width="10" height="6" viewBox="0 0 10 6" fill="none"><path d="M1 1l4 4 4-4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
          <div v-if="showSubjectMenu" class="select-dropdown">
            <div v-for="s in subjects" :key="s.id" class="select-option" :class="{ picked: selectedSubject === s.id }" @click.stop="selectSubject(s.id)">{{ s.name }}</div>
            <div v-if="subjects.length === 0" class="select-option disabled">暂无可选科目</div>
          </div>
        </div>
      </div>

      <!-- 模式切换：正计时 / 倒计时 -->
      <div class="mode-tabs">
        <button class="mode-tab" :class="{ active: timerMode === 'countup' }" @click="switchMode('countup')">正计时</button>
        <button class="mode-tab" :class="{ active: timerMode === 'countdown' }" @click="switchMode('countdown')">倒计时</button>
      </div>

      <!-- 倒计时预设时长 -->
      <div v-if="timerMode === 'countdown' && !isRunning && !isPaused" class="preset-row">
        <button v-for="p in presets" :key="p.value" class="preset-btn" :class="{ selected: targetMinutes === p.value }" @click="setPreset(p.value)">{{ p.label }}</button>
      </div>
      <!-- 自定义分钟输入（倒计时） -->
      <div v-if="timerMode === 'countdown' && !isRunning && !isPaused && targetMinutes === 0" class="custom-input-row">
        <input v-model.number="customMinutes" type="number" min="1" max="480" class="custom-input" placeholder="自定义分钟" @keyup.enter="setCustom" />
        <button class="btn-confirm" @click="setCustom">确认</button>
      </div>

      <!-- 倒计时：圆环 + 数字 -->
      <div v-if="timerMode === 'countdown'" class="timer-ring-wrap" @click="toggleTimer">
        <svg class="timer-ring" width="340" height="340" viewBox="0 0 340 340">
          <circle cx="170" cy="170" r="148" fill="none" :stroke="ringBgColor" stroke-width="10" />
          <circle cx="170" cy="170" r="148" fill="none" :stroke="isRunning ? progressColor : isPaused ? '#eab308' : ringBgColor" stroke-width="10" stroke-linecap="round" :stroke-dasharray="progressDasharray" :stroke-dashoffset="progressDashoffset" class="progress-ring" :style="{ filter: isRunning ? `drop-shadow(0 0 16px ${progressColor}50)` : 'none' }" />
        </svg>
        <div class="timer-display">
          <div class="timer-time">{{ displayTime }}</div>
          <div class="timer-sub">{{ stateLabel }}</div>
        </div>
      </div>

      <!-- 正计时：纯数字（无圆环） -->
      <div v-else class="countup-wrap" @click="toggleTimer">
        <div class="countup-time">{{ displayTime }}</div>
        <div class="timer-sub">{{ stateLabel }}</div>
      </div>

      <!-- 控制区 -->
      <div class="controls">
        <button v-if="!isRunning && !isPaused" class="btn-start" @click="startTimer">
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none"><path d="M8 5v12l10-6-10-6z" fill="currentColor"/></svg>
          开始
        </button>
        <template v-else>
          <button class="btn-pause" @click="pauseTimer" v-if="isRunning">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><rect x="6" y="3" width="3" height="14" rx="1.2" fill="currentColor"/><rect x="12" y="3" width="3" height="14" rx="1.2" fill="currentColor"/></svg>
            暂停
          </button>
          <button class="btn-resume" @click="resumeTimer" v-else>
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M7 4.5v11l10-5.5-10-5.5z" fill="currentColor"/></svg>
            继续
          </button>
          <button class="btn-ghost" @click="resetTimer">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 8a5 5 0 019-3M13 8a5 5 0 01-9 3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M13 2v3.5H9.5M3 14v-3.5h3.5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
            重置
          </button>
        </template>
        <div class="ctrl-divider" />
        <button class="btn-ghost" :disabled="!selectedSubject || actualMinutes < 1" @click="saveRecord">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="6" stroke="currentColor" stroke-width="1.4"/><path d="M5.5 8l2 2 3-3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>
          保存记录
        </button>
      </div>

      <!-- 统计 -->
      <div v-if="actualMinutes > 0" class="timer-stats">
        <span>本次 <strong>{{ actualMinutes }} 分钟</strong></span>
        <span v-if="lastSavedMinutes > 0" class="saved-badge">已累计记录 {{ lastSavedMinutes }} 分钟</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getStudySubjects, submitStudyMinutes } from '@/api/study'
import type { Subject } from '@/types'

const subjects = ref<Subject[]>([])
const selectedSubject = ref('')
const isRunning = ref(false)
const isPaused = ref(false)
const isFullscreen = ref(false)
const isLightMode = ref(false)
const lastSavedMinutes = ref(0)
const showSubjectMenu = ref(false)
const menuRef = ref<HTMLElement | null>(null)

function getSubjectName(id: string): string { return subjects.value.find(s => s.id === id)?.name || '' }
function selectSubject(id: string) { selectedSubject.value = id; showSubjectMenu.value = false }

// 正计时: 已过秒数; 倒计时: 剩余秒数
const elapsed = ref(0)
const timerMode = ref<'countup' | 'countdown'>('countup')
const targetMinutes = ref(25)
const customMinutes = ref(25)
let intervalId: ReturnType<typeof setInterval> | null = null

const presets = [
  { label: '25 分钟', value: 25 },
  { label: '45 分钟', value: 45 },
  { label: '60 分钟', value: 60 },
  { label: '90 分钟', value: 90 },
  { label: '自定义', value: 0 },
]

function setPreset(v: number) {
  targetMinutes.value = v
  if (v > 0) customMinutes.value = v
}

function setCustom() {
  if (customMinutes.value > 0 && customMinutes.value <= 480) {
    targetMinutes.value = customMinutes.value
  }
}

function switchMode(mode: 'countup' | 'countdown') {
  if (isRunning.value || isPaused.value) return
  timerMode.value = mode
  elapsed.value = 0
}

// ── 显示时间 ──
const totalSeconds = computed(() => {
  if (timerMode.value === 'countdown') return targetMinutes.value * 60
  return Infinity
})

const displaySeconds = computed(() => {
  if (timerMode.value === 'countdown') {
    const remaining = Math.max(0, targetMinutes.value * 60 - elapsed.value)
    return remaining
  }
  return elapsed.value
})

const displayTime = computed(() => {
  const s = displaySeconds.value
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
  return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
})

const actualMinutes = computed(() => {
  if (timerMode.value === 'countdown') return targetMinutes.value
  return Math.ceil(elapsed.value / 60)
})

const isComplete = computed(() => timerMode.value === 'countdown' && elapsed.value >= targetMinutes.value * 60)

watch(isComplete, (done) => {
  if (done && isRunning.value) {
    pauseTimer()
    ElMessage.success('倒计时完成！')
  }
})

const stateLabel = computed(() => {
  if (isComplete.value) return '已完成'
  if (isRunning.value) return timerMode.value === 'countdown' ? '学习中' : '专注中'
  if (isPaused.value) return '已暂停'
  return timerMode.value === 'countdown' ? '设定时长开始' : '点击开始'
})

// ── 圆环进度 ──
const CIRCUMFERENCE = 2 * Math.PI * 148
const progressDasharray = `${CIRCUMFERENCE}`

const progressPct = computed(() => {
  if (timerMode.value === 'countup') {
    return Math.min(elapsed.value / 600, 1)
  }
  const total = targetMinutes.value * 60
  if (total <= 0) return 0
  return Math.min(elapsed.value / total, 1)
})

const progressDashoffset = computed(() => CIRCUMFERENCE * (1 - progressPct.value))

const ringBgColor = computed(() =>
  isLightMode.value ? 'rgba(201,100,66,0.12)' : 'rgba(255,255,255,0.06)'
)

const progressColor = computed(() =>
  isLightMode.value ? '#c96442' : '#c96442'
)

// ── 控制 ──
function startTimer() {
  if (!selectedSubject.value) { ElMessage.warning('请先选择学习科目'); return }
  if (timerMode.value === 'countdown' && targetMinutes.value === 0) {
    ElMessage.warning('请设定倒计时长'); return
  }
  elapsed.value = 0; isRunning.value = true; isPaused.value = false
  intervalId = setInterval(() => { elapsed.value++ }, 1000)
}

function pauseTimer() { isRunning.value = false; isPaused.value = true; clearInterval(intervalId!); intervalId = null }
function resumeTimer() { isRunning.value = true; isPaused.value = false; intervalId = setInterval(() => elapsed.value++, 1000) }
function resetTimer() { isRunning.value = false; isPaused.value = false; elapsed.value = 0; clearInterval(intervalId!); intervalId = null }

function toggleTimer() {
  if (!isRunning && !isPaused && elapsed.value === 0) startTimer()
  else if (isRunning) pauseTimer()
  else if (isPaused) resumeTimer()
}

async function toggleFullscreen() {
  if (isFullscreen.value) await exitFullscreen()
  else await enterFullscreen()
}

async function enterFullscreen() {
  try { await document.documentElement.requestFullscreen(); isFullscreen.value = true }
  catch { ElMessage.warning('全屏切换失败') }
}

async function exitFullscreen() {
  try { if (document.fullscreenElement) await document.exitFullscreen(); isFullscreen.value = false } catch {}
}

function onFullscreenChange() { isFullscreen.value = !!document.fullscreenElement }

async function saveRecord() {
  if (!selectedSubject.value) { ElMessage.warning('请先选择学习科目'); return }
  const minutes = timerMode.value === 'countdown' ? targetMinutes.value : Math.ceil(elapsed.value / 60)
  if (minutes < 1) { ElMessage.info('计时不足 1 分钟'); return }
  try {
    await submitStudyMinutes(selectedSubject.value, minutes)
    lastSavedMinutes.value += minutes
    ElMessage.success(`已记录 ${minutes} 分钟学习时长`)
    resetTimer()
  } catch { ElMessage.error('保存失败') }
}

function onDocumentClick(e: MouseEvent) {
  const el = document.querySelector('.custom-select')
  if (el && !el.contains(e.target as Node)) showSubjectMenu.value = false
}

onMounted(async () => {
  document.addEventListener('fullscreenchange', onFullscreenChange)
  document.addEventListener('click', onDocumentClick)
  try { subjects.value = await getStudySubjects() } catch {}
})

onUnmounted(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  if (intervalId) clearInterval(intervalId)
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

// ── 深色模式 ──
.study-timer {
  min-height: 100vh;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(160deg, #141413 0%, #1e1e1c 50%, #141413 100%);
  position: relative; overflow: hidden;

  &::before {
    content: ''; position: absolute; inset: 0;
    background:
      radial-gradient(900px 400px at 30% 15%, rgba(201,100,66,0.07), transparent 60%),
      radial-gradient(500px 300px at 70% 10%, rgba(201,100,66,0.04), transparent 50%);
    pointer-events: none;
  }
}

// ── 浅色模式 ──
.is-light {
  background: #faf9f5;  // 暖白底色
  &::before {
    background:
      radial-gradient(900px 400px at 30% 15%, rgba(201,100,66,0.04), transparent 60%),
      radial-gradient(500px 300px at 70% 10%, rgba(201,100,66,0.025), transparent 50%);
  }

  .tool-btn { border-color: rgba(201,100,66,0.15); color: $text-secondary; background: rgba(255,255,255,0.7);
    &:hover { border-color: rgba(201,100,66,0.3); color: $primary-color; }
  }
  .exit-btn { border-color: rgba(201,100,66,0.15); color: $text-secondary; background: rgba(255,255,255,0.7);
    &:hover { border-color: rgba(201,100,66,0.3); color: $primary-color; }
  }

  .custom-select {
    background: #fff; border-color: $border-color;
    &:hover { border-color: $primary-color; }
  }
  .select-label { color: $text-primary; }
  .select-arrow { color: $text-placeholder; }
  .select-dropdown { background: #fff; border-color: $border-color; box-shadow: $shadow-lg; }
  .select-option { color: $text-secondary;
    &:hover { background: $primary-soft; color: $text-primary; }
    &.picked { color: $primary-color; background: $primary-soft; }
  }

  .mode-tab { color: $text-placeholder; &:hover { color: $text-regular; }
    &.active { color: $primary-color; background: $primary-soft; }
  }

  .preset-btn {
    border-color: $border-color; color: $text-secondary; background: #fff;
    &:hover { border-color: $primary-color; color: $primary-color; }
    &.selected { background: $primary-color; color: #fff; border-color: $primary-color; }
  }

  .custom-input { border-color: $border-color; color: $text-primary; background: #fff;
    &:focus { border-color: $primary-color; }
  }
  .btn-confirm { background: $primary-color; color: #fff;
    &:hover { background: $primary-light; }
  }

  .timer-time { color: $text-primary; text-shadow: none; }
  .timer-sub { color: $text-placeholder; }

  .btn-start { background: $primary-color; color: #fff;
    &:hover { background: $primary-light; box-shadow: $shadow-primary; }
  }
  .btn-pause, .btn-resume { background: $primary-color; color: #fff;
    &:hover { background: $primary-light; box-shadow: $shadow-primary; }
  }
  .btn-ghost { border-color: $border-color; color: $text-secondary; background: #fff;
    &:hover { border-color: $primary-color; color: $primary-color; }
  }

  .ctrl-divider { background: $border-color; }

  .timer-stats { color: $text-placeholder; strong { color: $text-secondary; } }

  .saved-badge { background: rgba(22,163,74,0.1); color: $success-color; }
}

// ── 工具栏 ──
.toolbar {
  display: flex; gap: 8px; align-self: flex-end;
}

.tool-btn {
  width: 38px; height: 38px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  border: 1px solid rgba(255,255,255,0.1); background: rgba(255,255,255,0.05);
  backdrop-filter: blur(12px); color: rgba(255,255,255,0.55);
  cursor: pointer; transition: all $duration-base $ease-spring;
  &:hover { border-color: rgba(255,255,255,0.25); color: rgba(255,255,255,0.9); background: rgba(255,255,255,0.1); }
}

.exit-btn {
  position: fixed; top: 20px; left: 20px; z-index: 1000;
  display: inline-flex; align-items: center; gap: 6px;
  padding: 8px 16px; border-radius: $border-radius-pill;
  border: 1px solid rgba(255,255,255,0.1); background: rgba(255,255,255,0.05);
  backdrop-filter: blur(12px); color: rgba(255,255,255,0.6);
  font-size: 13px; font-family: inherit; cursor: pointer;
  transition: all $duration-base $ease-spring;
  &:hover { background: rgba(255,255,255,0.1); color: #fff; }
}

// ── 主体 ──
.timer-container {
  position: relative; z-index: 1;
  display: flex; flex-direction: column; align-items: center; gap: 20px;
}

// ── 自定义科目下拉 ──
.custom-select {
  position: relative; cursor: pointer; user-select: none;
  display: flex; align-items: center; gap: 6px;
  background: rgba(255,255,255,0.06); backdrop-filter: blur(16px);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: $border-radius-base;
  padding: 9px 14px;
  min-width: 170px;
  transition: all $duration-base $ease-spring;
  &:hover { border-color: rgba(255,255,255,0.2); background: rgba(255,255,255,0.1); }
}

.select-label {
  flex: 1; font-size: 14px; color: rgba(255,255,255,0.75); text-align: center;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}

.select-arrow {
  flex-shrink: 0; color: rgba(255,255,255,0.35);
  transition: transform $duration-fast $ease-spring;
  &.open { transform: rotate(180deg); }
}

.select-dropdown {
  position: absolute; top: calc(100% + 6px); left: 0; right: 0;
  background: #1e1e1c; border: 1px solid rgba(255,255,255,0.08);
  border-radius: $border-radius-sm;
  overflow: hidden; z-index: 50;
  box-shadow: 0 8px 24px rgba(0,0,0,0.3);
}

.select-option {
  padding: 10px 14px; font-size: 14px; color: rgba(255,255,255,0.7);
  transition: all $duration-fast $ease-spring;
  &:hover { background: rgba(255,255,255,0.06); color: #fff; }
  &.picked { color: $primary-color; background: rgba(201,100,66,0.1); }
  &.disabled { color: rgba(255,255,255,0.25); cursor: default; }
}

// ── 模式切换 ──
.mode-tabs {
  display: flex; gap: 4px;
  background: rgba(255,255,255,0.04);
  border-radius: $border-radius-base; padding: 3px;
}

.mode-tab {
  padding: 6px 20px; border-radius: $border-radius-sm;
  border: none; background: transparent;
  color: rgba(255,255,255,0.35); font-size: 13px; font-weight: 500;
  font-family: inherit; cursor: pointer;
  transition: all $duration-base $ease-spring;
  &:hover { color: rgba(255,255,255,0.6); }
  &.active { color: rgba(255,255,255,0.9); background: rgba(255,255,255,0.08); }
}

// ── 预设时长 ──
.preset-row { display: flex; gap: 8px; }

.preset-btn {
  padding: 6px 16px; border-radius: $border-radius-pill;
  border: 1px solid rgba(255,255,255,0.1); background: rgba(255,255,255,0.04);
  color: rgba(255,255,255,0.55); font-size: 13px; font-family: inherit;
  cursor: pointer; transition: all $duration-base $ease-spring;
  &:hover { border-color: rgba(255,255,255,0.2); color: rgba(255,255,255,0.8); }
  &.selected { background: $primary-color; color: #fff; border-color: $primary-color; }
}

.custom-input-row {
  display: flex; align-items: center; gap: 8px;
}

.custom-input {
  width: 100px; padding: 6px 12px; border-radius: $border-radius-sm;
  border: 1px solid rgba(255,255,255,0.1); background: rgba(255,255,255,0.06);
  color: rgba(255,255,255,0.8); font-size: 13px; font-family: inherit; text-align: center;
  transition: all $duration-base $ease-spring;
  &:focus { outline: none; border-color: $primary-color; }
  &::placeholder { color: rgba(255,255,255,0.3); }
}
.btn-confirm {
  padding: 6px 14px; border-radius: $border-radius-sm; border: none;
  background: $primary-color; color: #fff; font-size: 13px; font-family: inherit;
  cursor: pointer; transition: all $duration-base $ease-spring;
  &:hover { background: $primary-light; }
}

// ── 计时器圆环 ──
.timer-ring-wrap {
  position: relative; cursor: pointer;
  transition: transform $duration-base $ease-spring;
  &:hover { transform: scale(1.015); }
  &:active { transform: scale(0.985); }
}

.timer-ring { display: block; }

.progress-ring {
  transition: stroke-dashoffset 0.5s $ease-smooth, stroke 0.3s ease;
  transform: rotate(-90deg); transform-origin: center;
}

.timer-display {
  position: absolute; top: 50%; left: 50%;
  transform: translate(-50%, -50%); text-align: center; user-select: none;
}

.timer-time {
  font-size: 76px; font-weight: 700; color: #fff;
  letter-spacing: 4px; font-variant-numeric: tabular-nums; line-height: 1;
  text-shadow: 0 2px 16px rgba(0,0,0,0.25);
}

.timer-sub {
  margin-top: 8px; font-size: 13px;
  color: rgba(255,255,255,0.35); letter-spacing: 2px;
}

// ── 正计时：纯数字大屏 ──
.countup-wrap {
  cursor: pointer; user-select: none; text-align: center;
  padding: 40px 0; transition: transform $duration-base $ease-spring;
  &:hover { transform: scale(1.015); }
  &:active { transform: scale(0.985); }
  .timer-sub { margin-top: 16px; font-size: 14px; letter-spacing: 3px; }
}

.countup-time {
  font-size: 128px; font-weight: 700; color: #fff;
  letter-spacing: 6px; font-variant-numeric: tabular-nums; line-height: 1;
  text-shadow: 0 2px 24px rgba(0,0,0,0.2);
}

.is-light {
  .countup-time { color: $text-primary; text-shadow: none; }
  .countup-wrap .timer-sub { color: $text-placeholder; }
}

// ── 控制按钮 ──
.controls { display: flex; align-items: center; gap: 10px; }

.btn-start {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 12px 36px; border-radius: $border-radius-pill; border: none;
  background: $primary-color; color: #fff;
  font-size: 15px; font-weight: 600; font-family: inherit; cursor: pointer;
  transition: all $duration-base $ease-spring;
  &:hover { background: $primary-light; transform: translateY(-1px); box-shadow: $shadow-primary; }
  &:active { transform: translateY(0); }
}

.btn-pause, .btn-resume {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 24px; border-radius: $border-radius-pill; border: none;
  background: $primary-color; color: #fff;
  font-size: 14px; font-weight: 600; font-family: inherit; cursor: pointer;
  transition: all $duration-base $ease-spring;
  &:hover { background: $primary-light; box-shadow: $shadow-primary; }
}

.btn-ghost {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 18px; border-radius: $border-radius-pill;
  border: 1px solid rgba(255,255,255,0.1);
  background: rgba(255,255,255,0.04);
  color: rgba(255,255,255,0.55);
  font-size: 13px; font-family: inherit; cursor: pointer;
  transition: all $duration-base $ease-spring;
  &:hover { border-color: rgba(255,255,255,0.2); color: rgba(255,255,255,0.85); background: rgba(255,255,255,0.08); }
  &:disabled { opacity: 0.3; cursor: not-allowed;
    &:hover { border-color: rgba(255,255,255,0.1); color: rgba(255,255,255,0.55); background: transparent; }
  }
}

.ctrl-divider { width: 1px; height: 26px; background: rgba(255,255,255,0.08); }

.timer-stats {
  display: flex; align-items: center; gap: 12px;
  color: rgba(255,255,255,0.35); font-size: 13px;
  strong { color: rgba(255,255,255,0.6); font-weight: 500; }
}

.saved-badge {
  background: rgba(22,163,74,0.12); color: #17a34a;
  padding: 3px 10px; border-radius: $border-radius-pill; font-size: 12px;
}

.is-fullscreen { position: fixed; inset: 0; z-index: 9999; }
</style>
