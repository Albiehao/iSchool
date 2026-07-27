<template>
  <div v-loading="loading" class="course-view">
    <template v-if="playerData">
      <!-- 顶部导航栏 -->
      <div class="top-bar">
        <div class="top-bar-left">
          <el-button text @click="goBack" class="back-btn">
            <el-icon :size="20"><ArrowLeft /></el-icon>
          </el-button>
          <h1 class="course-title">{{ playerData.course.name }}</h1>
        </div>
        <div class="top-bar-right">
          <el-button
            v-if="!isEnrolled && !isAdmin"
            type="primary"
            size="small"
            :loading="enrolling"
            @click="handleEnroll"
          >
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>选课
          </el-button>
          <el-button
            v-if="isEnrolled && activeChapterId && !currentChapterProgress?.is_completed"
            type="success"
            size="small"
            @click="handleMarkCompleted"
          >
            <el-icon><CircleCheckFilled /></el-icon>
            标记完成
          </el-button>
          <el-button
            v-else-if="currentChapterProgress?.is_completed"
            type="warning"
            size="small"
            plain
            @click="handleCancelCompleted(activeChapterId!)"
          >
            <el-icon><Plus /></el-icon>
            取消完成
          </el-button>
        </div>
      </div>

      <!-- 未选课引导页 -->
      <div v-if="!isEnrolled && !isAdmin" class="enroll-prompt">
        <div class="enroll-card">
          <div v-if="playerData?.course?.cover_image" class="enroll-cover" :style="{ backgroundImage: `url(${playerData.course.cover_image})` }" />
          <div class="enroll-info">
            <h2 class="enroll-title">{{ playerData?.course?.name }}</h2>
            <p class="enroll-desc">{{ playerData?.course?.description || '选课后即可开始学习' }}</p>
            <p class="enroll-hint">本课程需要选课后才能观看全部内容</p>
            <el-button
              type="primary"
              size="large"
              :loading="enrolling"
              @click="handleEnroll"
              class="enroll-btn"
            >
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" style="margin-right:6px"><path d="M8 3v10M3 8h10" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
              立即选课
            </el-button>
          </div>
        </div>
      </div>

      <!-- 主内容区：两栏布局 -->
      <div v-if="isEnrolled || isAdmin" class="main-content">
        <!-- 左栏：视频播放器 -->
        <div class="left-panel">
          <VideoPlayer
            ref="playerRef"
            :course-id="courseId"
            :chapter-id="activeChapterId || undefined"
            :initial-position="currentChapterProgress?.last_position || 0"
            :total-duration="activeChapter?.duration || 0"
            :use-hls-source="isHlsChapter"
            @progress-update="handleProgressUpdate"
            @loaded="onVideoLoaded"
            @time-update="onTimeUpdate"
          />
          <div v-if="activeChapter" class="video-info">
            <div class="video-title">{{ activeChapter.file_name }}</div>
            <div class="video-controls">
              <span class="time-display">
                {{ formatDuration(currentTime) }} / {{ formatDuration(activeChapter.duration) }}
              </span>
              <span class="gaze-status" :class="gazeStatus">
                <span class="gaze-dot" />
                {{ gazeStatus === 'watching' ? '认真听课中' : gazeStatus === 'noface' ? '未检测到人脸' : gazeStatus === 'away' ? '目光已离开' : '监督未开启' }}
                <template v-if="gazeStatus !== 'off'">
                  <span class="gaze-mode-tag" :class="{ changing: modeChanging }" @click.stop="cycleCalibrationMode" title="点击手动切换距离模式">{{ activeCalModeLabel }}</span>
                  <span class="gaze-calibrate" @click.stop="openCalibration" title="目光校准">校准</span>
                </template>
              </span>
            </div>
          </div>
        </div>

        <!-- 右栏：侧边栏 -->
        <div class="right-panel">
          <div class="sidebar-tabs">
            <button
              v-for="tab in tabs"
              :key="tab.key"
              :class="['tab-btn', { active: activeTab === tab.key }]"
              @click="activeTab = tab.key"
            >
              {{ tab.label }}
            </button>
          </div>

          <!-- 目录 Tab -->
          <div v-if="activeTab === 'catalog'" class="catalog-tab">
            <div class="catalog-actions">
              <el-button text size="small" @click="expandAll">展开全部</el-button>
              <el-button text size="small" @click="collapseAll">收缩全部</el-button>
            </div>
            <div class="folder-list">
              <div
                v-for="folder in playerData.folders"
                :key="folder.id"
                class="folder-item"
              >
                <div class="folder-header" @click="toggleFolder(folder.id)">
                  <el-icon class="folder-arrow" :class="{ expanded: expandedFolders.has(folder.id) }">
                    <CaretRight />
                  </el-icon>
                  <span class="folder-label">{{ folder.label }}</span>
                  <span class="folder-count">({{ folder.chapters.length }})</span>
                </div>
                <div v-if="expandedFolders.has(folder.id)" class="chapter-grid">
                  <div
                    v-for="ch in folder.chapters"
                    :key="ch.id"
                    :class="['chapter-card', { active: activeChapterId === ch.id }]"
                    @click="switchChapter(ch)"
                  >
                    <div class="card-thumb">
                      <img
                        v-if="ch.thumbnail_url"
                        :src="ch.thumbnail_url"
                        alt=""
                        class="thumb-img"
                        loading="lazy"
                        decoding="async"
                        fetchpriority="low"
                      />
                      <div v-else class="thumb-placeholder">
                        <el-icon :size="24"><VideoCamera /></el-icon>
                      </div>
                      <span class="card-duration">{{ formatDuration(ch.duration) }}</span>
                      <div v-if="ch.progress?.is_completed" class="card-completed-badge">
                        <el-icon><CircleCheckFilled /></el-icon>
                      </div>
                    </div>
                    <div class="card-body">
                      <div class="card-title" :title="ch.name">{{ ch.name }}</div>
                      <div class="card-meta">
                        <span v-if="ch.progress" :class="ch.progress.is_completed ? 'meta-completed' : 'meta-progress'">
                          {{ ch.progress.is_completed ? '已完成' : Math.round(ch.progress.progress_percent) + '%' }}
                        </span>
                        <span v-else class="meta-notstarted">未开始</span>
                      </div>
                      <div v-if="ch.progress && !ch.progress.is_completed" class="card-progress-bar">
                        <div class="progress-fill" :style="{ width: ch.progress.progress_percent + '%' }"></div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div v-if="playerData.folders.length === 0" class="empty-catalog">
                暂无章节
              </div>
            </div>
          </div>

          <!-- 笔记 Tab：聊天式 -->
          <div v-if="activeTab === 'notes'" class="notes-tab">
            <div class="notes-header">
              <span class="notes-count">{{ notes.length }} 条笔记</span>
              <el-button size="small" :icon="Download" @click="handleExportNotes" :disabled="notes.length === 0" style="margin-left:auto">导出笔记</el-button>
            </div>

            <div class="notes-list">
              <div v-if="notes.length === 0" class="empty-notes">
                <span class="empty-hint">输入文字或点击截图按钮记笔记</span>
              </div>
              <template v-for="note in notes" :key="note.id">
                <div class="note-bubble">
                  <div class="bubble-time" @click="seekToTime(note.timestamp)">
                    <el-icon><Clock /></el-icon>
                    {{ formatDuration(note.timestamp) }}
                    <span class="bubble-seek-hint">点击跳转</span>
                  </div>
                  <div v-if="note.note_type === 'screenshot' && note.screenshot_path" class="bubble-screenshot">
                    <el-image :src="getScreenshotUrl(note.id)" alt="截图" class="screenshot-img" fit="contain" :preview-src-list="[getScreenshotUrl(note.id)]" preview-teleported />
                  </div>
                  <div class="bubble-text" v-html="renderMarkdown(note.content)" />
                  <div class="bubble-footer">
                    <span class="bubble-date">{{ formatDate(note.created_at) }}</span>
                    <el-button text type="danger" size="small" @click="handleDeleteNote(note.id)">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </div>
                </div>
              </template>
            </div>

            <!-- 底部输入栏 -->
            <div class="note-input-bar">
              <el-input
                v-model="newNoteContent"
                placeholder="输入笔记..."
                size="default"
                clearable
                @keyup.enter="handleSendNote"
              >
                <template #prefix>
                  <span class="input-time">{{ formatDuration(currentTime) }}</span>
                </template>
              </el-input>
              <el-button
                :type="isTakingScreenshot ? 'warning' : 'default'"
                :icon="Camera"
                :loading="isTakingScreenshot"
                class="screenshot-btn"
                :title="'截图 @' + formatDuration(currentTime)"
                @click="handleTakeScreenshot"
              />
              <el-button
                type="primary"
                :icon="Promotion"
                :disabled="!newNoteContent.trim() || isTakingScreenshot"
                @click="handleSendNote"
              />
            </div>
          </div>

          <!-- AI 助手 Tab -->
          <div v-if="activeTab === 'materials'" class="ai-chat-tab">
            <div class="chat-agent-bar">
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="7" cy="7" r="5" stroke="currentColor" stroke-width="1.2"/><path d="M4 5.5l3-2 3 2v3l-3 2-3-2v-3z" stroke="currentColor" stroke-width="1.2"/></svg>
              <el-select v-model="chatAgentSlug" placeholder="选择助手" size="small" style="width:160px" @change="onAgentChange">
                <el-option v-for="a in chatAgents" :key="a.slug" :label="a.name" :value="a.slug" />
              </el-select>
            </div>
            <div class="chat-messages" ref="chatRef">
              <div v-if="chatMessages.length === 0" class="chat-empty">
                <svg width="32" height="32" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="12" stroke="currentColor" stroke-width="1.5"/><path d="M12 12h8M12 16h8M12 20h5" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
                <p>有什么学习上的问题？试试问我</p>
              </div>
              <div v-for="(msg, i) in chatMessages" :key="i" class="chat-msg" :class="msg.role">
                <template v-if="msg.role === 'ai'">
                  <!-- AI 回复按段落分段 -->
                  <div v-for="(seg, si) in splitSegments(msg.content)" :key="si" class="msg-segment">
                    <div class="msg-text" v-html="renderMarkdown(seg)" />
                    <button class="seg-to-note" title="加入笔记" @click="addToNotes(seg)">
                      <svg width="11" height="11" viewBox="0 0 12 12" fill="none"><path d="M6 2v8M2 6h8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
                    </button>
                  </div>
                </template>
                <div v-else class="msg-body">
                  <div class="msg-text" v-html="renderMarkdown(msg.content)" />
                </div>
              </div>
              <div v-if="chatLoading" class="chat-msg ai">
                <div class="msg-typing"><span /><span /><span /></div>
              </div>
              <div v-if="chatMessages.length > 0 && !chatLoading" class="chat-actions">
                <el-button size="small" text @click="clearChat">
                  <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:3px"><path d="M3 4h6M4.5 4V3a1 1 0 011-1h1a1 1 0 011 1v1M8.5 4v4a1 1 0 01-1 1h-3a1 1 0 01-1-1V4" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>
                  清空对话
                </el-button>
                <el-button size="small" text @click="addAllToNotes">
                  <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style="margin-right:3px"><path d="M6 2v8M2 6h8" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
                  全部加入笔记
                </el-button>
              </div>
            </div>
            <div class="chat-input-bar">
              <el-input
                v-model="chatInput"
                type="textarea"
                :rows="2"
                placeholder="输入问题..."
                :disabled="chatLoading"
                @keydown.enter.prevent="handleChatSend"
              />
              <el-button
                type="primary"
                :loading="chatLoading"
                :disabled="!chatInput.trim()"
                @click="handleChatSend"
                style="flex-shrink:0"
              >发送</el-button>
            </div>
          </div>

          <!-- 讨论 Tab -->
          <div v-if="activeTab === 'discussion'" class="placeholder-tab">
            <el-empty description="讨论功能开发中" />
          </div>
        </div>
      </div>
    </template>

    <el-empty v-if="!loading && !playerData" description="课程不存在">
      <el-button type="primary" @click="goBack">返回课程列表</el-button>
    </el-empty>

  </div>

    <!-- 视线校准覆盖层 -->
  <Teleport to="body">
    <!-- 视频暂停后的学习确认 -->
    <div v-if="showPauseDialog" class="pause-dialog-overlay">
      <section class="pause-dialog-card" role="dialog" aria-modal="true" aria-labelledby="pause-dialog-title">
        <div class="pause-dialog-mark" aria-hidden="true">
          <span />
        </div>
        <p class="pause-dialog-kicker">LEARNING CHECK</p>
        <h3 id="pause-dialog-title">还在学习吗？</h3>
        <p class="pause-dialog-desc">视频已暂停 2 分钟。继续学习将恢复计时，也可以先退出休息。</p>
        <div class="pause-dialog-actions">
          <el-button type="primary" size="large" @click="handlePauseContinue">继续学习</el-button>
          <el-button size="large" @click="handlePauseExit">退出课程</el-button>
        </div>
      </section>
    </div>

    <!-- 笔记删除确认 -->
    <div v-if="pendingDeleteNoteId" class="note-delete-overlay" @click.self="cancelDeleteNote">
      <section class="note-delete-card" role="alertdialog" aria-modal="true" aria-labelledby="note-delete-title" aria-describedby="note-delete-desc">
        <div class="note-delete-mark" aria-hidden="true">
          <el-icon><Delete /></el-icon>
        </div>
        <p class="note-delete-kicker">DELETE NOTE</p>
        <h3 id="note-delete-title">确认删除笔记？</h3>
        <p id="note-delete-desc" class="note-delete-desc">删除后无法恢复，这条笔记及关联截图将一并移除。</p>
        <div class="note-delete-actions">
          <el-button size="large" :disabled="deletingNote" @click="cancelDeleteNote">取消</el-button>
          <el-button type="danger" size="large" :loading="deletingNote" @click="confirmDeleteNote">确认删除</el-button>
        </div>
      </section>
    </div>

    <!-- 目光离开确认弹窗 -->
    <div v-if="showAwayDialog" class="away-dialog-overlay">
      <div class="away-dialog-card">
        <div class="away-dialog-header">
          <div class="away-dialog-icon"><span>!</span></div>
          <h3>检测到您已离开屏幕</h3>
        </div>
        <p class="away-dialog-desc">是否还在学习？</p>
        <div class="away-dialog-actions">
          <el-button type="primary" size="large" class="away-btn-primary" @click="handleAwayLearning">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            我在听课
          </el-button>
          <el-button size="large" @click="handleAwayContinue">继续</el-button>
          <el-button size="large" class="away-btn-exit" @click="handleAwayExit">退出</el-button>
        </div>
      </div>
    </div>
    <!-- 模式选择 -->
    <div v-if="calibrating && calPhase === 'ready'" class="calibration-overlay" @click.self="cancelCalibration">
      <div class="calibration-card cal-select-card">
        <h3 class="cal-select-title">目光校准 — 选择距离模式</h3>
        <p class="cal-select-sub">请选择您要校准的使用距离，每个距离可分别校准</p>
        <div class="cal-mode-list">
          <div
            v-for="m in CALIBRATION_MODES"
            :key="m"
            class="cal-mode-item"
            :class="{ active: calSelectedMode === m, done: calModesCompleted[m] }"
            @click="calSelectedMode = m"
          >
            <div class="cal-mode-icon">
              <span v-if="calModesCompleted[m]" class="cal-mode-check">✓</span>
              <span v-else class="cal-mode-dot" />
            </div>
            <div class="cal-mode-info">
              <div class="cal-mode-name">{{ CALIBRATION_MODE_LABELS[m] }}</div>
              <div class="cal-mode-status">{{ calModesCompleted[m] ? '已校准' : '未校准' }}</div>
            </div>
          </div>
        </div>
        <p class="cal-hint">校准分为两个阶段：<br><strong>①</strong> 正常注视屏幕 4 秒<br><strong>②</strong> 移开目光（低头/转头）4 秒</p>
        <div class="cal-actions">
          <el-button type="primary" size="small" :disabled="!calSelectedMode" @click="startCalibration">
            校准{{ CALIBRATION_MODE_LABELS[calSelectedMode] }}
          </el-button>
          <el-button size="small" @click="finishCalibration">完成</el-button>
        </div>
      </div>
    </div>

    <!-- 校准进行中 -->
    <div v-if="calibrating && (calPhase === 'watching' || calPhase === 'away')" class="calibration-overlay-active">
      <div class="cal-bottom-bar">
        <div class="cal-phase-badge">{{ CALIBRATION_MODE_LABELS[calSelectedMode] }} · {{ calPhaseText }}</div>
        <div class="cal-progress-bar">
          <div class="cal-progress-fill" :style="{ width: calProgress + '%' }" />
        </div>
        <p class="cal-hint-active">{{ calHintText }}</p>
        <el-button size="small" text style="color:#fff;opacity:0.6" @click="cancelCalibration">取消</el-button>
      </div>
    </div>

    <!-- 结果 -->
    <div v-if="calibrating && (calPhase === 'done' || calPhase === 'error')" class="calibration-overlay" @click.self="cancelCalibration">
      <div class="calibration-card">
        <div class="calibration-target">
          <div class="cal-dot-ring">
            <div class="cal-dot" :class="{ complete: calPhase === 'done' }" />
          </div>
          <div class="cal-corner tl" /><div class="cal-corner tr" />
          <div class="cal-corner bl" /><div class="cal-corner br" />
        </div>
        <p class="cal-hint">
          <template v-if="calPhase === 'done'">
            {{ CALIBRATION_MODE_LABELS[calSelectedMode] }}校准完成！
            <template v-if="!allModesCalibrated">
              <br><small>还可校准其他距离模式以获得更好体验</small>
            </template>
            <template v-else>
              <br><small>三种距离模式均已校准</small>
            </template>
          </template>
          <template v-else-if="calPhase === 'error'">校准失败：{{ calError }}<br><small>请确保面部正对摄像头，再试一次</small></template>
        </p>
        <div class="cal-actions">
          <el-button v-if="calPhase === 'done'" type="primary" size="small" @click="finishCalibrationStep">继续</el-button>
          <el-button v-if="calPhase === 'error'" type="primary" size="small" @click="startCalibration">重试</el-button>
          <el-button v-if="calPhase === 'error'" size="small" @click="cancelCalibration">取消</el-button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import type { GazeState, CalibrationMode } from '@/composables/useGazeDetection'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, CaretRight, Delete, Clock, CircleCheckFilled, VideoCamera, Camera, Promotion, Plus, Download } from '@element-plus/icons-vue'
import { ElMessage, ElNotification } from 'element-plus'
import { marked } from 'marked'
import { getCoursePlayerData } from '@/api/player'
import { getNotes, createNote, deleteNote, takeScreenshot, getScreenshotUrl, updateNote } from '@/api/notes'
import { updateProgress } from '@/api/progress'
import { sendHeartbeat, reportFocusDelta } from '@/api/learning'
import { getGazeCalibration, saveGazeCalibration } from '@/api/auth'
import katex from 'katex'
import { sendChatMessageStream, getChatHistory, saveChatHistory } from '@/api/ai'
import api from '@/api/index'
import { initGazeDetection, stopGazeDetection, saveCalibration, getSavedCalibration, clearCalibration, collectSamples, computeCalibrationFromWatchingAway, getCalibrationStore, setActiveCalibrationMode, getActiveCalibrationMode, exportCalibrationStore, importCalibrationStore, reportSelfLearning, CALIBRATION_MODES, CALIBRATION_MODE_LABELS, CALIBRATION_MODE_HINTS } from '@/composables/useGazeDetection'
import { enrollGroup } from '@/api/enrollments'
import { formatDuration } from '@/utils/format'
import { useAuthStore } from '@/stores/auth'
import VideoPlayer from '@/components/player/VideoPlayer.vue'
import type { CoursePlayerData, ChapterWithProgress, CourseNote } from '@/types'
import 'katex/dist/katex.min.css'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

// 从任务页面跳转过来时携带的 task_id，用于自动状态同步
const linkedTaskId = computed(() => (route.query.task_id as string) || null)

import { updateTaskStatus } from '@/api/tasks'

const playerRef = ref<InstanceType<typeof VideoPlayer>>()
const loading = ref(false)
const isEnrolled = ref(false)
const enrolling = ref(false)
const playerData = ref<CoursePlayerData | null>(null)
const activeChapterId = ref<string | null>(null)
const activeTab = ref('catalog')
const expandedFolders = ref<Set<string>>(new Set())
const currentTime = ref(0)
let heartbeatTimer: number | null = null
let pauseCheckTimer: number | null = null
let pauseStartMs: number | null = null
let pauseDialogShown = false
let heartbeatPaused = false
let lastSentWatchSec = 0
let focusReportTimer: number | null = null

// 目光离开弹窗
const showAwayDialog = ref(false)
const showPauseDialog = ref(false)

onBeforeUnmount(() => {
  stopHeartbeat()
  stopGazeDetection()
  // 卸载前上报一次剩余的专注时间增量
  if (focusStats.value && focusStats.value.watchSec > lastSentWatchSec) {
    const delta = focusStats.value.watchSec - lastSentWatchSec
    if (delta > 0) {
      reportFocusDelta(delta).catch(() => {})
    }
  }
  if (focusReportTimer !== null) {
    clearInterval(focusReportTimer)
    focusReportTimer = null
  }
})

// 笔记状态
const notes = ref<CourseNote[]>([])
const newNoteContent = ref('')
const isTakingScreenshot = ref(false)
const pendingDeleteNoteId = ref<string | null>(null)
const deletingNote = ref(false)

// AI 助手状态
interface ChatMessage { role: 'user' | 'ai'; content: string }
interface AgentInfo { slug: string; name: string; description: string }
const chatMessages = ref<ChatMessage[]>([])
const chatInput = ref('')
const chatLoading = ref(false)
const chatThreadId = ref<string | null>(null)
const chatRef = ref<HTMLElement | null>(null)
const chatAgents = ref<AgentInfo[]>([])
const chatAgentSlug = ref('')
const chatAgentsLoading = ref(false)

const courseId = computed(() => route.params.id as string)
const isAdmin = computed(() => auth.isAdmin)

const tabs = [
  { key: 'catalog', label: '目录' },
  { key: 'notes', label: '笔记' },
  { key: 'materials', label: 'AI陪学' },
  { key: 'discussion', label: '讨论' }
]

const activeChapter = computed(() => {
  if (!playerData.value || !activeChapterId.value) return null
  for (const f of playerData.value.folders) {
    const found = f.chapters.find(ch => ch.id === activeChapterId.value)
    if (found) return found
  }
  return null
})

const gazeStatus = ref<GazeState>('off')
const focusStats = ref<{ totalSec: number; watchSec: number; awaySec: number; focusPct: number } | null>(null)

// 视线校准状态
const calibrating = ref(false)
const calPhase = ref<'idle' | 'ready' | 'watching' | 'away' | 'done' | 'error'>('idle')
const calProgress = ref(0)
const calError = ref('')
const calPhaseText = ref('')
const calHintText = ref('')

// 多距离校准
const activeCalMode = ref<CalibrationMode>(getActiveCalibrationMode())
const calModesCompleted = ref<Record<CalibrationMode, boolean>>({
  near: !!getCalibrationStore().near,
  medium: !!getCalibrationStore().medium,
  far: !!getCalibrationStore().far,
})
const calSelectedMode = ref<CalibrationMode>('medium')  // 当前校准中的距离
const activeCalModeLabel = computed(() => CALIBRATION_MODE_LABELS[activeCalMode.value])
const allModesCalibrated = computed(() => CALIBRATION_MODES.every(m => calModesCompleted.value[m]))
// 模式切换时触发动画
const modeChanging = ref(false)
watch(activeCalMode, () => {
  modeChanging.value = true
  setTimeout(() => { modeChanging.value = false }, 800)
})

let calAbort = false
let calTimer: ReturnType<typeof setTimeout> | null = null
const isHlsChapter = computed(() => {
  // 插件源章节使用 HLS 播放（后端解密 TS 分片，返回干净 m3u8）
  return activeChapter.value?.file_path?.startsWith('plugin:') ?? false
})

const currentChapterProgress = computed(() => {
  return activeChapter.value?.progress ?? null
})

function goBack() {
  router.push('/')
}

function toggleFolder(id: string) {
  const set = new Set(expandedFolders.value)
  if (set.has(id)) set.delete(id)
  else set.add(id)
  expandedFolders.value = set
}

function expandAll() {
  if (!playerData.value) return
  expandedFolders.value = new Set(playerData.value.folders.map(f => f.id))
}

function collapseAll() {
  expandedFolders.value = new Set()
}

async function switchChapter(ch: ChapterWithProgress) {

  if (activeChapterId.value && playerRef.value) {
    const player = playerRef.value as any
    const pos = player.getCurrentTime?.() || 0
    if (pos > 0) {
      try {
        await updateProgress(courseId.value, {
          position: pos,
          is_completed: false,
          chapter_id: activeChapterId.value,
          played_seconds: 0
        })
      } catch { /* silent */ }
    }
  }
  activeChapterId.value = ch.id
  currentTime.value = ch.progress?.last_position || 0
  // 切换章节时重新加载对应笔记
  loadNotes()
  // 启动心跳定时器（每 60s 上报学习状态）
  startHeartbeat()
}

/** 启动学习心跳（暂停也计时，暂停 2 分钟后弹窗确认） */
function startHeartbeat() {
  stopHeartbeat()
  const subId = playerData.value?.course?.subject_id
  if (!subId) return

  pauseStartMs = null
  pauseDialogShown = false
  heartbeatPaused = false

  // 每 60s 上报一次学习时长，暂停时也发送
  heartbeatTimer = window.setInterval(async () => {
    if (heartbeatPaused) return
    try {
      await sendHeartbeat(subId)
    } catch { /* 心跳失败不影响播放 */ }
  }, 60000)

  // 每 10s 检测暂停状态：暂停超过 2 分钟则弹窗确认
  pauseCheckTimer = window.setInterval(() => {
    if (heartbeatPaused) return
    const player = playerRef.value as any
    if (!player) return

    if (player.isPlaying()) {
      // 播放中 → 重置暂停跟踪
      pauseStartMs = null
      pauseDialogShown = false
    } else {
      // 暂停中
      if (pauseStartMs === null) {
        pauseStartMs = Date.now()
      }
      if (!pauseDialogShown && Date.now() - pauseStartMs >= 120000) {
        pauseDialogShown = true
        showPauseContinueDialog()
      }
    }
  }, 10000)
}

/** 暂停超时弹窗：继续计时或退出到首页 */
function showPauseContinueDialog() {
  // 弹窗出现 → 立即暂停计时
  heartbeatPaused = true
  showPauseDialog.value = true
}

function handlePauseContinue() {
  showPauseDialog.value = false
  heartbeatPaused = false
  pauseStartMs = Date.now()
  pauseDialogShown = false
}

function handlePauseExit() {
  showPauseDialog.value = false
  stopHeartbeat()
  router.push('/')
}

function stopHeartbeat() {
  if (heartbeatTimer !== null) {
    clearInterval(heartbeatTimer)
    heartbeatTimer = null
  }
  if (pauseCheckTimer !== null) {
    clearInterval(pauseCheckTimer)
    pauseCheckTimer = null
  }
  pauseStartMs = null
  pauseDialogShown = false
  heartbeatPaused = false
  showPauseDialog.value = false
}

// ── 目光离开弹窗处理 ──
function handleAwayLearning() {
  // 我在听课：恢复心跳 + 自学习扩展检测区域
  heartbeatPaused = false
  showAwayDialog.value = false
  reportSelfLearning()
  ElMessage.success('已记录您的学习状态，检测范围已微调')
}

function handleAwayContinue() {
  heartbeatPaused = false
  showAwayDialog.value = false
}

function handleAwayExit() {
  showAwayDialog.value = false
  stopHeartbeat()
  router.push('/')
}

// ── AI 助手 ──
async function loadChatHistory() {
  if (!courseId.value) return
  try {
    const msgs = await getChatHistory(courseId.value)
    if (msgs.length > 0) {
      chatMessages.value = msgs
      nextTick(() => scrollToBottom())
    }
  } catch { /* ignore */ }
}

function splitSegments(text: string): string[] {
  if (!text) return []
  // 按双换行分割，过滤空段落
  return text.split(/\n{2,}/).map(s => s.trim()).filter(Boolean)
}

async function persistChatHistory() {
  if (!courseId.value) return
  try {
    await saveChatHistory(courseId.value, chatMessages.value)
  } catch { /* ignore */ }
}

function clearChat() {
  chatMessages.value = []
  persistChatHistory()
}

async function addToNotes(content: string) {
  if (!courseId.value || !content.trim()) return
  try {
    await createNote(courseId.value, {
      course_id: courseId.value,
      content: content.trim(),
      timestamp: Math.floor(currentTime.value),
      chapter_id: activeChapterId.value || undefined,
      note_type: 'note',
    })
    ElMessage.success('已加入笔记')
  } catch { ElMessage.error('添加笔记失败') }
}

async function addAllToNotes() {
  const aiMsgs = chatMessages.value.filter(m => m.role === 'ai' && m.content.trim())
  if (aiMsgs.length === 0) { ElMessage.info('没有可加入笔记的 AI 回复'); return }
  let count = 0
  for (const msg of aiMsgs) {
    try {
      await createNote(courseId.value, {
        course_id: courseId.value,
        content: msg.content.trim(),
        timestamp: Math.floor(currentTime.value),
        chapter_id: activeChapterId.value || undefined,
        note_type: 'note',
      })
      count++
    } catch { /* skip */ }
  }
  ElMessage.success(`已将 ${count} 条 AI 回复加入笔记`)
}

async function loadChatAgents() {
  chatAgentsLoading.value = true
  try {
    const res: any = await api.get('/ai/agents')
    const items = res?.data?.items || []
    chatAgents.value = items
    if (items.length > 0 && !chatAgentSlug.value) {
      chatAgentSlug.value = items[0].slug
    }
  } catch { /* ignore */ }
  finally { chatAgentsLoading.value = false }
}

function onAgentChange() {
  persistChatHistory()
  chatMessages.value = []
  chatThreadId.value = null
  loadChatHistory()
}

async function handleChatSend() {
  const msg = chatInput.value.trim()
  if (!msg || chatLoading.value) return
  if (!chatAgentSlug.value) { ElMessage.warning('请先选择 AI 助手'); return }
  chatInput.value = ''
  chatMessages.value.push({ role: 'user', content: msg })
  chatLoading.value = true
  nextTick(() => scrollToBottom())

  // 占位消息
  const aiMsgIdx = chatMessages.value.length
  chatMessages.value.push({ role: 'ai', content: '' })
  let fullReply = ''

  await sendChatMessageStream(msg, {
    onContent: (text) => {
      fullReply += text
      chatMessages.value[aiMsgIdx].content = fullReply
      nextTick(() => scrollToBottom())
    },
    onEnd: (threadId) => {
      chatThreadId.value = threadId
      chatLoading.value = false
      if (!fullReply.trim()) {
        chatMessages.value[aiMsgIdx].content = '(空回复)'
      }
      persistChatHistory()
      nextTick(() => scrollToBottom())
    },
    onError: (err) => {
      chatLoading.value = false
      chatMessages.value[aiMsgIdx].content = '抱歉，AI 服务暂时不可用'
      nextTick(() => scrollToBottom())
    },
  }, chatThreadId.value || undefined, chatAgentSlug.value)
}

marked.setOptions({ breaks: true, gfm: true })

function renderMarkdown(text: string): string {
  if (!text) return ''
  // 1. 提取所有公式，用唯一占位符替换（避免 markdown 干扰 LaTeX）
  const formulas: { ph: string; latex: string; display: boolean }[] = []
  let processed = text
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, m) => {
      const ph = `⏎KATEX_${formulas.length}⏎`
      formulas.push({ ph, latex: m.trim(), display: true })
      return ph
    })
    .replace(/\$([^$\n]+?)\$/g, (_, m) => {
      const ph = `⏎KATEX_${formulas.length}⏎`
      formulas.push({ ph, latex: m.trim(), display: false })
      return ph
    })
  // 2. 解析 markdown（占位符不会被转换）
  try {
    let html = marked.parse(processed) as string
    // 3. 用 KaTeX 渲染替换占位符
    for (const { ph, latex, display } of formulas) {
      try {
        const rendered = katex.renderToString(latex, {
          displayMode: display,
          throwOnError: false,
        })
        html = html.replace(ph, rendered)
      } catch {
        html = html.replace(ph, display
          ? `<div class="formula-block">${latex}</div>`
          : `<span class="formula-inline">${latex}</span>`)
      }
    }
    return html
  } catch {
    return text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\n/g,'<br>')
  }
}

function scrollToBottom() {
  if (chatRef.value) {
    chatRef.value.scrollTop = chatRef.value.scrollHeight
  }
}

function handleProgressUpdate(position: number, duration: number, playedSeconds: number = 0) {
  currentTime.value = position
  if (!activeChapterId.value) return
  updateProgress(courseId.value, {
    position,
    is_completed: false,
    chapter_id: activeChapterId.value,
    played_seconds: playedSeconds
  }).catch(() => {})
}

function onTimeUpdate(time: number) {
  currentTime.value = time
}

async function handleCompleted() {
  if (!activeChapterId.value) return
  try {
    await updateProgress(courseId.value, {
      position: activeChapter.value?.duration || 0,
      is_completed: true,
      chapter_id: activeChapterId.value,
      played_seconds: 0  // 实际播放时间已由定时上报统计
    })
  } catch {
    ElMessage.error('标记完成失败')
  }
}

async function loadPlayerDataKeepChapter() {
  if (!courseId.value) return
  try {
    const data: any = await getCoursePlayerData(courseId.value)
    playerData.value = data
    isEnrolled.value = !!data.is_enrolled
    document.title = data.course.name || '课程播放'
    if (data.folders.length > 0 && activeChapterId.value) {
      // 保持当前章节不变，展开它所在的文件夹
      let foundFolder = data.folders[0].id
      for (const f of data.folders) {
        if (f.chapters.some((ch: any) => ch.id === activeChapterId.value)) {
          foundFolder = f.id
          break
        }
      }
      expandedFolders.value = new Set([foundFolder])
    } else if (data.folders.length > 0) {
      expandedFolders.value = new Set([data.folders[0].id])
    }
  } catch {
    ElMessage.error('加载课程失败')
    router.back()
  }
}

function handleNext() {
  if (!activeChapterId.value || !playerData.value) return
  const all: ChapterWithProgress[] = []
  for (const f of playerData.value.folders) {
    all.push(...f.chapters)
  }
  const idx = all.findIndex(ch => ch.id === activeChapterId.value)
  if (idx < 0) return
  if (idx >= all.length - 1) {
    // 已经是最后一集 → 平滑重播
    const player = playerRef.value as any
    if (player?.replayCurrent) player.replayCurrent()
    return
  }
  // 如果下一集已完成，重播当前章节
  if (all[idx + 1].progress?.is_completed) {
    const player = playerRef.value as any
    if (player?.replayCurrent) player.replayCurrent()
    return
  }
  switchChapter(all[idx + 1])
}

async function handleCancelCompleted(chapterId: string) {
  try {
    await updateProgress(courseId.value, {
      position: 0,
      is_completed: false,
      chapter_id: chapterId
    })
    ElMessage.success('已完成标记已取消')
    await loadPlayerDataKeepChapter()
  } catch {
    ElMessage.error('取消失败')
  }
}

async function handleMarkCompleted() {
  if (!activeChapterId.value) return
  try {
    await updateProgress(courseId.value, {
      position: currentTime.value || activeChapter.value?.duration || 0,
      is_completed: true,
      chapter_id: activeChapterId.value,
      played_seconds: 0  // 实际播放时间已由定时上报统计
    })
    // 有关联任务则自动完成
    if (linkedTaskId.value) {
      updateTaskStatus(linkedTaskId.value, { status: '已完成', actual_minutes: Math.round((currentTime.value || 0) / 60) }).catch(() => {})
    }
    ElMessage.success('章节已标记为完成')
    await loadPlayerDataKeepChapter()
  } catch {
    ElMessage.error('标记完成失败')
  }
}

async function handleEnroll() {
  if (!courseId.value) return
  enrolling.value = true
  try {
    // 获取课程的课程组ID
    const gId = playerData.value?.course?.course_group_id
    if (!gId) {
      ElMessage.error('该课程没有所属课程组，无法选课')
      return
    }
    await enrollGroup(gId)
    ElMessage.success('选课成功，开始学习吧！')
    isEnrolled.value = true
    await loadPlayerData()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '选课失败')
  } finally {
    enrolling.value = false
  }
}

function onVideoLoaded(_dur: number) {}

// ─── 笔记操作 ─────────────────────────────────

async function loadNotes() {
  try {
    notes.value = await getNotes(courseId.value, activeChapterId.value ?? undefined)
  } catch { /* silent */ }
}

function seekToTime(time: number) {
  if (playerRef.value) {
    (playerRef.value as any).seekTo(time)
  }
}

async function handleExportNotes() {
  const loadingMsg = ElMessage({
    type: 'info',
    message: '正在生成导出文件...',
    duration: 0,
  })
  try {
    const token = localStorage.getItem('ischool_access_token')
    if (!token) {
      loadingMsg.close()
      ElMessage.error('未登录，请先登录')
      return
    }
    const resp = await fetch(`/api/v1/courses/${courseId.value}/notes/export`, {
      headers: { 'Authorization': `Bearer ${token}` },
    })
    if (!resp.ok) {
      loadingMsg.close()
      let detail = '导出失败'
      try {
        const errJson = await resp.json()
        detail = errJson.detail || detail
      } catch {}
      ElMessage.error(detail)
      return
    }
    const blob = await resp.blob()
    // 验证内容是否为 HTML（非 JSON 错误响应）
    if (blob.type && !blob.type.includes('html')) {
      const text = await blob.slice(0, 200).text()
      if (text.trim().startsWith('{')) {
        loadingMsg.close()
        ElMessage.error('服务器返回异常，请重试')
        return
      }
    }
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const name = (playerData.value?.course?.name || '笔记').replace(/[\\/:*?"<>|]/g, '_')
    a.download = `${name}_笔记.html`
    document.body.appendChild(a)
    a.click()
    // 延迟释放 URL 确保浏览器已启动下载
    setTimeout(() => {
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    }, 2000)
    loadingMsg.close()
  } catch (e: any) {
    loadingMsg.close()
    ElMessage.error(e?.message || '导出失败，请检查网络连接')
  }
}

async function handleSendNote() {
  if (!newNoteContent.value.trim()) return
  try {
    await createNote(courseId.value, {
      course_id: courseId.value,
      chapter_id: activeChapterId.value,
      timestamp: Math.floor(currentTime.value),
      content: newNoteContent.value.trim()
    })
    ElMessage.success('笔记已添加')
    newNoteContent.value = ''
    await loadNotes()
  } catch {
    ElMessage.error('添加笔记失败')
  }
}

async function handleTakeScreenshot() {
  if (!activeChapterId.value) {
    ElMessage.warning('请先选择章节')
    return
  }
  isTakingScreenshot.value = true
  try {
    const player = playerRef.value as any
    const video = player?.art?.video as HTMLVideoElement | null

    if (!video || !video.videoWidth) {
      ElMessage.warning('视频尚未加载，请稍后再试')
      return
    }

    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d')!
    ctx.drawImage(video, 0, 0)
    const blob = await new Promise<Blob | null>(resolve =>
      canvas.toBlob(resolve, 'image/jpeg', 0.92)
    )
    if (!blob) {
      ElMessage.error('截图生成失败，请重试')
      return
    }

    const timestamp = Math.floor(video.currentTime || currentTime.value)
    await takeScreenshot(courseId.value, timestamp, blob, activeChapterId.value)
    ElMessage.success('截图笔记已创建')
    await loadNotes()
  } catch (e: any) {
    console.error('[截图] 失败:', e)
    const msg = e?.response?.data?.detail || e?.response?.data?.message || e?.message || '截图失败'
    ElMessage.error(msg)
  } finally {
    isTakingScreenshot.value = false
  }
}

function handleDeleteNote(noteId: string) {
  pendingDeleteNoteId.value = noteId
}

function cancelDeleteNote() {
  if (!deletingNote.value) pendingDeleteNoteId.value = null
}

async function confirmDeleteNote() {
  if (!pendingDeleteNoteId.value || deletingNote.value) return
  deletingNote.value = true
  try {
    await deleteNote(pendingDeleteNoteId.value)
    pendingDeleteNoteId.value = null
    ElMessage.success('笔记已删除')
    await loadNotes()
  } catch {
    ElMessage.error('删除笔记失败，请稍后重试')
  } finally {
    deletingNote.value = false
  }
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

// ─── 加载数据 ─────────────────────────────────

async function loadPlayerData() {
  if (!courseId.value) return
  loading.value = true
  try {
    const data: any = await getCoursePlayerData(courseId.value)
    playerData.value = data
    isEnrolled.value = !!data.is_enrolled
    document.title = data.course.name || '课程播放'

    if (data.folders.length > 0) {
      // 先找有实际进度且未完成的章节（用户正在看的）
      let resumeChapter: any = null
      let resumeFolder: string | null = null
      // 再找最近完成的章节
      let completedChapter: any = null
      let completedFolder: string | null = null

      for (const f of data.folders) {
        for (const ch of f.chapters) {
          if (!ch.progress) continue

          if (!ch.progress.is_completed && ch.progress.last_position > 0) {
            // 优先：有进度且未完成 -> 恢复观看
            if (!resumeChapter || ch.progress.last_position > resumeChapter.progress.last_position) {
              resumeChapter = ch
              resumeFolder = f.id
            }
          } else if (ch.progress.is_completed) {
            // 备选：已完成的章节 -> 按 last_played_at 找最近完成的
            if (!completedChapter) {
              completedChapter = ch
              completedFolder = f.id
            } else if (ch.progress.last_played_at && completedChapter.progress?.last_played_at &&
                       new Date(ch.progress.last_played_at) > new Date(completedChapter.progress.last_played_at)) {
              completedChapter = ch
              completedFolder = f.id
            }
          }
        }
      }

      // 决策：有恢复中的章节 > 最近完成的 > 全无进度选第一个
      const target = resumeChapter || completedChapter
      if (target) {
        activeChapterId.value = target.id
        currentTime.value = target.progress?.last_position || 0
        expandedFolders.value = new Set([resumeFolder || completedFolder || data.folders[0].id])
      } else {
        // 完全无进度
        expandedFolders.value = new Set([data.folders[0].id])
        for (const f of data.folders) {
          if (f.chapters.length > 0) {
            activeChapterId.value = f.chapters[0].id
            currentTime.value = 0
            break
          }
        }
      }
    }
    // 加载后启动心跳（暂停也计时 + 暂停超时检测）
    startHeartbeat()
  } catch {
    ElMessage.error('加载课程失败')
    router.back()
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await loadPlayerData()
  // 视线检测（静默降级）
  initGazeDetection({
    onGazeChange: (state) => { gazeStatus.value = state },
    onAway: () => {
      const player = playerRef.value as any
      // 尝试暂停视频
      try {
        if (player?.pause) player.pause()
        if (player?.art?.pause) player.art.pause()
      } catch {}
      heartbeatPaused = true
      showAwayDialog.value = true
    },
    onBack: () => { heartbeatPaused = false },
    onFocusStats: (stats) => {
      focusStats.value = stats
      try {
        localStorage.setItem('focus_today', JSON.stringify({
          date: new Date().toLocaleDateString('zh-CN'),
          totalSec: stats.totalSec,
          watchSec: stats.watchSec,
          focusPct: stats.focusPct,
        }))
      } catch {}
    },
    onCalibrationModeChange: (mode) => {
      activeCalMode.value = mode
    },
  })
  // 每 30 秒上报一次专注时间增量到后端
  focusReportTimer = window.setInterval(() => {
    if (focusStats.value && focusStats.value.watchSec > lastSentWatchSec) {
      const delta = focusStats.value.watchSec - lastSentWatchSec
      if (delta > 0) {
        reportFocusDelta(delta).catch(() => {})
        lastSentWatchSec = focusStats.value.watchSec
      }
    }
  }, 30000)
  if (courseId.value) {
    loadNotes()
  }
  // 如果是从任务跳转过来，自动将关联任务标记为进行中
  if (linkedTaskId.value) {
    updateTaskStatus(linkedTaskId.value, { status: '进行中' }).catch(() => {})
  }
  // 从后端加载注视校准数据
  loadCalibrationFromServer()
})

// 视线校准
function openCalibration() {
  calibrating.value = true
  calPhase.value = 'ready'
  calProgress.value = 0
  calError.value = ''
  calAbort = false
  calPhaseText.value = ''
  calHintText.value = ''
  // 刷新各模式完成状态
  const store = getCalibrationStore()
  calModesCompleted.value = {
    near: !!store.near,
    medium: !!store.medium,
    far: !!store.far,
  }
}

function cancelCalibration() {
  calibrating.value = false
  calPhase.value = 'idle'
  calAbort = true
  if (calTimer) { clearTimeout(calTimer); calTimer = null }
}

async function startCalibration() {
  if (!calSelectedMode.value) return
  calAbort = false

  // === 第一阶段：看屏幕 ===
  calPhase.value = 'watching'
  calPhaseText.value = '第一阶段（1/2）'
  calHintText.value = CALIBRATION_MODE_HINTS[calSelectedMode.value]
  calProgress.value = 0

  // 给予 1 秒准备时间
  await delay(1000)
  if (calAbort) return

  // 倒计时 4 秒
  for (let i = 4; i > 0; i--) {
    calProgress.value = Math.round((4 - i) / 4 * 50)
    calHintText.value = `请正常注视屏幕... ${i}秒`
    await delay(1000)
    if (calAbort) return
  }
  calProgress.value = 50

  // 收集看屏幕样本（3 秒）
  let watchingSamples: { x: number; y: number }[]
  try {
    watchingSamples = await collectSamples(3000)
  } catch (e: any) {
    calPhase.value = 'error'
    calError.value = `看屏幕采样失败：${e.message}`
    return
  }
  if (calAbort) return

  // === 第二阶段：不看屏幕 ===
  calPhase.value = 'away'
  calPhaseText.value = '第二阶段（2/2）'
  calHintText.value = '请将目光移开屏幕（低头或转头）'
  calProgress.value = 50

  // 给予 1 秒准备
  await delay(1000)
  if (calAbort) return

  // 倒计时 4 秒
  for (let i = 4; i > 0; i--) {
    calProgress.value = 50 + Math.round((4 - i) / 4 * 40)
    calHintText.value = `请看向别处... ${i}秒`
    await delay(1000)
    if (calAbort) return
  }
  calProgress.value = 90

  // 收集不看屏幕样本（3 秒）
  let awaySamples: { x: number; y: number }[]
  try {
    awaySamples = await collectSamples(3000)
  } catch (e: any) {
    calPhase.value = 'error'
    calError.value = `不看屏幕采样失败：${e.message}`
    return
  }
  if (calAbort) return

  // === 计算校准 ===
  try {
    computeCalibrationFromWatchingAway(
      watchingSamples,
      awaySamples,
      window.innerWidth,
      window.innerHeight,
      calSelectedMode.value,
    )
    calProgress.value = 100
    calPhase.value = 'done'
    calModesCompleted.value[calSelectedMode.value] = true
    // 同步到后端
    syncCalibrationToServer()
  } catch (e: any) {
    calPhase.value = 'error'
    calError.value = e.message || '校准计算失败'
  }
}

function delay(ms: number) {
  return new Promise(r => { calTimer = setTimeout(r, ms) })
}

/** 单次校准完成后返回模式选择 */
function finishCalibrationStep() {
  calPhase.value = 'ready'
}

/** 退出校准面板 */
function finishCalibration() {
  calibrating.value = false
  calPhase.value = 'idle'
  // 同步完整校准数据到后端
  syncCalibrationToServer()
}

/** 切换当前使用的距离模式 */
function cycleCalibrationMode() {
  const modes: CalibrationMode[] = ['medium', 'near', 'far', 'medium']
  const idx = modes.indexOf(activeCalMode.value)
  const nextMode = modes[idx + 1]
  activeCalMode.value = nextMode
  setActiveCalibrationMode(nextMode)
  // 更新当前使用的校准数据
  const store = getCalibrationStore()
  if (store[nextMode]) {
    saveCalibration(store[nextMode]!, nextMode)
  }
}

/** 同步校准数据到后端 */
async function syncCalibrationToServer() {
  try {
    const json = exportCalibrationStore()
    await saveGazeCalibration(json)
  } catch { /* 静默失败，不影响用户操作 */ }
}

/** 从后端加载校准数据 */
async function loadCalibrationFromServer() {
  try {
    const res = await getGazeCalibration()
    if (res.data) {
      const imported = importCalibrationStore(res.data)
      if (imported) {
        // 更新本地状态
        const store = getCalibrationStore()
        calModesCompleted.value = {
          near: !!store.near,
          medium: !!store.medium,
          far: !!store.far,
        }
        activeCalMode.value = store.activeMode
        console.log('[gaze] 已从后端加载校准数据')
      }
    }
  } catch { /* 静默失败 */ }
}

// 目录自动滚动：当前播放章节切换时滚入视图
watch(activeChapterId, async () => {
  await nextTick()
  const el = document.querySelector('.chapter-card.active')
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }
})

watch(activeTab, (tab) => {
  if (tab === 'materials') {
    if (chatAgents.value.length === 0) loadChatAgents()
    else if (chatMessages.value.length === 0) loadChatHistory()
  }
  if (tab === 'notes') {
    loadNotes()  // 切到笔记 tab 时刷新
  }
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.course-view {
  width: 100%;
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(720px 320px at 8% 0%, rgba(201,100,66,.06), transparent 58%),
    #f3f0e8;
}

/* ── 顶部导航栏 ── */
.top-bar {
  flex: 0 0 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 18px;
  background: rgba(250, 249, 245, 0.78);
  border-bottom: 1px solid rgba(255,255,255,.74);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  box-shadow: 0 1px 0 rgba(61,61,58,.06);
}

.top-bar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.back-btn {
  width: 34px;
  height: 34px;
  padding: 0;
  font-size: 18px;
  border: 1px solid rgba(255,255,255,.72) !important;
  background: rgba(255,255,255,.55) !important;
  box-shadow: 0 1px 0 rgba(255,255,255,.86) inset, 0 3px 10px rgba(20,20,19,.05);
}

.course-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: $text-primary;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.top-bar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.course-view :deep(.el-button) {
  border-radius: $border-radius-base;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
}

.course-view :deep(.el-button:not(.el-button--primary):not(.el-button--success)) {
  border-color: rgba(255,255,255,.72);
  background-color: rgba(255,255,255,.56);
  box-shadow: 0 1px 0 rgba(255,255,255,.84) inset, 0 0 0 1px rgba(61,61,58,.06);
}

/* ── 主内容区 ── */
.main-content {
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 12px;
  padding: 12px;
  overflow: hidden;
}

/* ── 左栏：播放器 ── */
.left-panel {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow: hidden;
}

.video-info {
  flex: 0 0 auto;
  padding: 10px 12px;
  background: rgba(250,249,245,.72);
  border: 1px solid rgba(255,255,255,.72);
  border-radius: $border-radius-lg;
  backdrop-filter: blur(16px);
  box-shadow: 0 1px 0 rgba(255,255,255,.82) inset, 0 6px 20px rgba(20,20,19,.04);
}

.video-title {
  font-size: 15px;
  font-weight: 500;
  color: $text-primary;
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.video-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.gaze-status {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12px; padding: 2px 8px; border-radius: 999px;
  margin-left: auto;
  &.watching { background: rgba(22,163,74,0.1); color: #17a34a; }
  &.away { background: rgba(181,51,51,0.1); color: #b53333; }
  &.noface { background: rgba(234,179,8,0.1); color: #eab308; }
  &.off { background: rgba(135,134,127,0.1); color: #87867f; }
}
.gaze-dot {
  width: 6px; height: 6px; border-radius: 50%;
  .watching & { background: #17a34a; }
  .away & { background: #b53333; animation: pulse 1.2s infinite; }
  .noface & { background: #eab308; }
  .off & { background: #87867f; }
}
.focus-stats {
  display: inline-flex; align-items: center; gap: 2px;
  font-size: 12px; color: $text-secondary; margin-left: 4px;
  svg { flex-shrink: 0; }
}

.time-display {
  font-size: 14px;
  color: $text-placeholder;
  font-variant-numeric: tabular-nums;
}

/* ── 右栏：侧边栏 ── */
.right-panel {
  width: clamp(320px, 27vw, 380px);
  min-width: 320px;
  max-height: 100%;
  display: flex;
  flex-direction: column;
  background: rgba(250,249,245,.72);
  border: 1px solid rgba(255,255,255,.72);
  border-radius: $border-radius-lg;
  backdrop-filter: blur(18px);
  box-shadow: 0 1px 0 rgba(255,255,255,.84) inset, 0 8px 24px rgba(20,20,19,.045);
  overflow: hidden;
}

.sidebar-tabs {
  display: flex;
  gap: 4px;
  margin: 8px;
  padding: 4px;
  border-radius: $border-radius-base;
  background: rgba(240,238,230,.65);
  border-bottom: 1px solid $border-color;
}

.tab-btn {
  flex: 1;
  padding: 8px 10px;
  border: 1px solid transparent;
  background: transparent;
  border-radius: $border-radius-sm;
  font-size: 13px;
  color: $text-secondary;
  cursor: pointer;
  transition: all $duration-base $ease-in-out;
  white-space: nowrap;

  &:hover { background: rgba(255,255,255,.62); color: $primary-color; }
  &.active {
    background: rgba(255,255,255,.82);
    border-color: rgba(255,255,255,.9);
    color: $primary-color;
    font-weight: $font-weight-medium;
    box-shadow: 0 1px 0 #fff inset, 0 2px 8px rgba(20,20,19,.06);
  }
}

@media (max-width: 960px) {
  .top-bar { flex-basis: 52px; height: 52px; padding: 0 10px; }
  .course-title { font-size: 15px; }
  .main-content {
    display: block;
    padding: 8px;
    overflow-y: auto;
    overscroll-behavior: contain;
  }
  .left-panel { display: block; overflow: visible; }
  .left-panel :deep(.video-player-wrapper) {
    width: 100%;
    height: auto;
    aspect-ratio: 16 / 9;
    min-height: 0;
  }
  .video-info { margin-top: 8px; }
  .right-panel {
    width: 100%;
    min-width: 0;
    height: min(560px, 62vh);
    min-height: 380px;
    margin-top: 10px;
  }
}

@media (max-width: 560px) {
  .top-bar-right .el-button { padding-left: 8px; padding-right: 8px; }
  .main-content { padding: 0; }
  .video-info { margin: 0; border-width: 0 0 1px; border-radius: 0; }
  .video-controls { align-items: flex-start; flex-direction: column; gap: 5px; }
  .gaze-status { margin-left: 0; }
  .right-panel { margin-top: 8px; border-left: 0; border-right: 0; border-radius: 0; height: 56vh; min-height: 360px; }
  .sidebar-tabs { overflow-x: auto; }
  .tab-btn { min-width: 72px; }
  .card-thumb { width: 104px; min-height: 59px; }
  .thumb-placeholder { min-height: 59px; }
}

/* ── 目录 Tab ── */
.catalog-tab {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
  scrollbar-width: thin;
  scrollbar-color: $border-color transparent;
}

.catalog-actions {
  display: flex;
  gap: 4px;
  padding: 4px 12px 8px;
  border-bottom: 1px solid $border-color;
}

.folder-list { padding: 0; }
.folder-item { border-bottom: 1px solid $border-color; }

.folder-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;
  &:hover { background: $primary-subtle; }
}

.folder-arrow {
  font-size: 12px;
  color: $text-placeholder;
  transition: transform 0.2s;
  flex-shrink: 0;
  &.expanded { transform: rotate(90deg); }
}

.folder-label {
  flex: 1;
  font-size: 14px;
  font-weight: 500;
  color: $text-primary;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.folder-count {
  font-size: 12px;
  color: $text-placeholder;
  flex-shrink: 0;
}

/* ── 章节卡片 ── */
.chapter-grid {
  padding: 4px 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.chapter-card {
  display: flex;
  gap: 10px;
  padding: 8px;
  border-radius: $border-radius-base;
  cursor: pointer;
  transition: background 0.15s, box-shadow 0.15s;
  background: rgba(255,255,255,.48);
  border: 1px solid rgba(255,255,255,.7);
  box-shadow: 0 1px 0 rgba(255,255,255,.78) inset, 0 3px 10px rgba(20,20,19,.035);

  &:hover { background: rgba(255,255,255,.72); transform: translateY(-1px); }
  &.active {
    background: rgba(201,100,66,.1);
    outline: 1px solid rgba($primary-color, 0.2);
    box-shadow: 0 1px 0 rgba(255,255,255,.7) inset, 0 4px 14px rgba(201,100,66,.08);
  }
}

.card-thumb {
  position: relative;
  width: 120px;
  min-height: 68px;
  border-radius: 4px;
  overflow: hidden;
  flex-shrink: 0;
  background: $bg-muted;
}

.thumb-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.thumb-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  min-height: 68px;
  color: $text-placeholder;
  background: $bg-muted;
}

.card-duration {
  position: absolute;
  right: 4px;
  bottom: 4px;
  padding: 1px 5px;
  font-size: 11px;
  color: $bg-white;
  background: rgba(20, 20, 19, 0.65);
  border-radius: 3px;
  line-height: 1.5;
}

.card-completed-badge {
  position: absolute;
  top: 4px;
  right: 4px;
  color: $success-color;
  font-size: 16px;
  background: rgba($bg-elevated, 0.9);
  border-radius: 50%;
  line-height: 1;
}

.card-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  justify-content: center;
}

.card-title {
  font-size: 13px;
  font-weight: 500;
  color: $text-primary;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  line-height: 1.4;
}

.card-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;

  .meta-completed { color: $success-color; }
  .meta-progress { color: $primary-color; }
  .meta-notstarted { color: $text-placeholder; }
}

.card-progress-bar {
  height: 4px;
  background: $bg-muted;
  border-radius: 2px;
  overflow: hidden;
  margin-top: 2px;
}

.progress-fill {
  height: 100%;
  background: $primary-color;
  border-radius: 2px;
  transition: width 0.3s ease;
}

/* ── 笔记 Tab ── */
.notes-tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  background:
    radial-gradient(360px 180px at 100% 0%, rgba($primary-color, .055), transparent 68%),
    rgba(250, 249, 245, .54);
}

.notes-header {
  min-height: 54px;
  padding: 10px 14px;
  display: flex;
  align-items: center;
  border-bottom: 1px solid rgba(61, 61, 58, .07);
  background: rgba(255, 255, 255, .44);
  backdrop-filter: blur(14px);
}

.notes-count {
  padding: 4px 9px;
  border: 1px solid rgba($primary-color, .12);
  border-radius: $border-radius-pill;
  font-size: 12px;
  font-weight: 600;
  color: $primary-color;
  background: rgba($primary-color, .07);
}

.notes-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  scrollbar-width: thin;
}

.note-bubble {
  position: relative;
  padding: 13px 14px 10px;
  border: 1px solid rgba(255, 255, 255, .76);
  border-radius: 14px;
  background: rgba(255, 255, 255, .58);
  box-shadow: 0 1px 0 rgba(255,255,255,.9) inset, 0 0 0 1px rgba(61,61,58,.045), 0 5px 16px rgba(20,20,19,.035);
  transition: transform .18s $ease-spring, box-shadow .18s $ease-spring, background .18s;

  & + & { margin-top: 10px; }
  &:hover {
    transform: translateY(-1px);
    background: rgba(255, 255, 255, .76);
    box-shadow: 0 1px 0 #fff inset, 0 8px 22px rgba(20,20,19,.055);
  }
}

.bubble-time {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: $primary-color;
  font-weight: 600;
  margin-bottom: 9px;
  cursor: pointer;
  padding: 3px 8px;
  border: 1px solid rgba($primary-color, .11);
  border-radius: $border-radius-pill;
  background: $primary-soft;

  &:hover { background: rgba($primary-color, 0.14); }
}

.bubble-seek-hint {
  font-weight: 400;
  font-size: 11px;
  color: rgba($primary-color, 0.4);
}

.bubble-screenshot {
  margin-bottom: 9px;
  overflow: hidden;
  border-radius: 10px;
  background: $bg-muted;

  .screenshot-img {
    width: 100%;
    max-width: 100%;
    max-height: 190px;
    border-radius: 10px;
    border: 1px solid rgba(61,61,58,.06);
    cursor: pointer;
    transition: transform .22s $ease-spring;
    &:hover { transform: scale(1.015); }
  }
}

.bubble-text {
  font-size: 14px;
  color: $text-primary;
  line-height: 1.6;
  white-space: pre-wrap;
}

.bubble-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  padding-top: 7px;
  border-top: 1px solid rgba(61,61,58,.055);

  :deep(.el-button) {
    width: 28px;
    min-height: 28px;
    padding: 0;
    border-radius: 8px;
    opacity: .48;
  }
  :deep(.el-button:hover) {
    opacity: 1;
    background: rgba($danger-color, .08);
  }
}

.bubble-date {
  font-size: 12px;
  color: $text-placeholder;
}

.empty-notes {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-hint {
  font-size: 14px;
  color: $text-placeholder;
}

/* ── 底部输入栏 ── */
.note-input-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid rgba(61,61,58,.07);
  background: rgba(250,249,245,.86);
  backdrop-filter: blur(18px);
  box-shadow: 0 -8px 24px rgba(20,20,19,.025);

  .el-input { flex: 1; }
  :deep(.el-input__wrapper) {
    min-height: 40px;
    border-radius: 12px !important;
  }
  :deep(.el-button) {
    width: 40px;
    min-height: 40px;
    padding: 0;
    border-radius: 12px;
  }
}

.input-time {
  font-size: 12px;
  color: $text-placeholder;
  font-variant-numeric: tabular-nums;
}

.screenshot-btn { flex-shrink: 0; font-size: 18px; }

/* ── 占位 Tab ── */
// ── AI 聊天 ──
.ai-chat-tab {
  flex: 1; display: flex; flex-direction: column; min-height: 0;
  padding: 8px; gap: 6px;
}

.chat-agent-bar {
  display: flex; align-items: center; gap: 4px;
  padding: 4px 6px; background: $bg-muted; border-radius: $border-radius-sm;
  svg { color: $text-placeholder; flex-shrink: 0; }
}

.chat-messages {
  flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
}

.chat-empty {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: $text-placeholder; gap: 8px;
  p { font-size: 13px; margin: 0; }
}

.chat-msg { }
.chat-msg.ai { background: $bg-muted; border-radius: 6px; padding: 6px 8px; }
.chat-msg.user { background: #fff; border-radius: 6px; padding: 6px 8px; border: 1px solid $border-color; }

.chat-msg + .chat-msg { margin-top: 4px; }

.msg-body {
  flex: 1; min-width: 0; display: flex; align-items: flex-start; gap: 4px;
}

.msg-text {
  font-size: 12px; line-height: 1.5; flex: 1; min-width: 0;
  padding: 0;
}

.msg-segment {
  position: relative;
  .msg-text { display: block; }
  .seg-to-note {
    position: absolute; right: 0; top: 0; opacity: 0;
    width: 18px; height: 18px; border-radius: 3px;
    display: flex; align-items: center; justify-content: center;
    border: none; background: transparent; color: $text-placeholder;
    cursor: pointer; transition: all $duration-fast $ease-spring;
  }
  &:hover .seg-to-note { opacity: 0.6; }
  .seg-to-note:hover { opacity: 1; background: $primary-soft; color: $primary-color; }
}
.msg-segment + .msg-segment { margin-top: 8px; padding-top: 8px; border-top: 1px dashed rgba(0,0,0,0.08); }

.msg-to-note {
  opacity: 0; flex-shrink: 0; margin-top: 2px;
  width: 22px; height: 22px; border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
  border: none; background: transparent; color: $text-placeholder;
  cursor: pointer; transition: all $duration-fast $ease-spring;
  .chat-msg:hover & { opacity: 1; }
  &:hover { background: $primary-soft; color: $primary-color; }
}

.chat-actions {
  display: flex; gap: 4px; justify-content: center; padding: 4px 0;
  border-top: 1px solid $border-color; margin-top: 4px;
}

.msg-text :deep(p) { margin: 4px 0; &:first-child { margin-top: 0; } &:last-child { margin-bottom: 0; } }
.msg-text :deep(ul), .msg-text :deep(ol) { margin: 4px 0; padding-left: 18px; }
.msg-text :deep(li) { margin: 2px 0; }
.msg-text :deep(code) {
  font-family: $font-mono; font-size: 12px; padding: 1px 4px; border-radius: 3px;
  .user & { background: rgba(255,255,255,0.2); color: #fff; }
  .ai & { background: rgba(0,0,0,0.06); color: #b53333; }
}
.msg-text :deep(strong) { font-weight: 600; }
.msg-text :deep(br) { display: block; content: ''; margin: 2px 0; }
.msg-text :deep(table) { border-collapse: collapse; font-size: 11px; width: 100%; table-layout: fixed; }
.msg-text :deep(th), .msg-text :deep(td) { border: 1px solid rgba(0,0,0,0.08); padding: 3px 5px; text-align: left; }
.msg-text :deep(th) { background: rgba(0,0,0,0.04); font-weight:600; }
.msg-text :deep(pre) { background: rgba(0,0,0,0.05); padding: 6px 8px; border-radius: 4px; margin: 4px 0; font-size: 11px; white-space: pre-wrap; }
.msg-text :deep(code) { font-family: $font-mono; font-size: 11px; padding: 1px 3px; border-radius: 3px; white-space: pre-wrap; .user & { background: rgba(255,255,255,0.2); color:#fff; } .ai & { background: rgba(0,0,0,0.05); color:#b53333; } }
.msg-text :deep(pre code) { padding:0; background:none; color:inherit; font-size:11px; white-space:pre-wrap; }
.msg-text :deep(blockquote) { margin: 4px 0; padding: 3px 10px; border-left: 3px solid $primary-color; color: $text-secondary; background: rgba(0,0,0,0.02); border-radius: 0 3px 3px 0; font-size:12px; }
.msg-text :deep(a) { color: $primary-color; text-decoration: underline; }
.msg-text :deep(img) { max-width:100%; border-radius:4px; margin:4px 0; }
.msg-text :deep(.formula-inline) { font-family: $font-mono; padding:1px 3px; background: rgba(0,0,0,0.03); border-radius:3px; font-size:11px; }
.msg-text :deep(.formula-block) { font-family: $font-mono; padding:6px 10px; background: rgba(0,0,0,0.03); border-radius:4px; margin:6px 0; font-size:12px; text-align:center; overflow-x:auto; }

.msg-typing { display: flex; gap: 4px; padding: 2px 0;
  span { width: 6px; height: 6px; border-radius: 50%; background: $text-placeholder; animation: typing 1.4s infinite both;
    &:nth-child(2) { animation-delay: 0.2s; }
    &:nth-child(3) { animation-delay: 0.4s; }
  }
}
@keyframes typing { 0%, 60%, 100% { opacity: 0.3; } 30% { opacity: 1; } }

.chat-input-bar { display: flex; gap: 6px; align-items: flex-end; }

.placeholder-tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 16px;
}

/* ── 未选课引导页 ── */
.enroll-prompt {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
}

.enroll-card {
  @include glass(0.65, 12px);
  border-radius: $border-radius-lg;
  overflow: hidden;
  max-width: 420px;
  width: 100%;
  text-align: center;
}

.enroll-cover {
  height: 160px;
  background-size: cover;
  background-position: center;
}

.enroll-info {
  padding: 28px 24px 32px;
}

.enroll-title {
  margin: 0 0 8px;
  font-size: 20px;
  font-weight: $font-weight-bold;
  color: $text-primary;
}

.enroll-desc {
  margin: 0 0 6px;
  font-size: 14px;
  color: $text-secondary;
}

.enroll-hint {
  margin: 0 0 20px;
  font-size: 13px;
  color: $text-placeholder;
}

.enroll-btn {
  width: 100%;
}

/* 视线校准 */
.gaze-calibrate {
  margin-left: 6px;
  font-size: 11px;
  color: $text-secondary;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
  &:hover { color: $text-primary; }
}

/* ── 目光离开弹窗 ── */
.away-dialog-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 20000;
  animation: awayFadeIn 0.25s ease;
}

.pause-dialog-overlay {
  position: fixed;
  inset: 0;
  z-index: 21000;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(20,20,19,.5);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  animation: awayFadeIn .22s ease;
}

.pause-dialog-card {
  width: min(420px, 100%);
  padding: 30px;
  border: 1px solid rgba(255,255,255,.72);
  border-radius: 22px;
  color: $text-primary;
  text-align: center;
  background:
    radial-gradient(260px 140px at 50% 0%, rgba(201,100,66,.1), transparent 70%),
    rgba(250,249,245,.92);
  box-shadow: 0 1px 0 rgba(255,255,255,.9) inset, 0 24px 70px rgba(20,20,19,.2);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  animation: awaySlideUp .26s $ease-spring;
}

.pause-dialog-mark {
  display: grid;
  width: 50px;
  height: 50px;
  margin: 0 auto 15px;
  place-items: center;
  border-radius: 50%;
  color: $primary-color;
  background: rgba(201,100,66,.1);
  box-shadow: 0 0 0 1px rgba(201,100,66,.12);
}

.pause-dialog-mark span {
  width: 11px;
  height: 17px;
  border-right: 3px solid currentColor;
  border-left: 3px solid currentColor;
}

.pause-dialog-kicker {
  margin: 0 0 6px;
  color: $primary-color;
  font: 600 10px $font-mono;
  letter-spacing: .16em;
}

.pause-dialog-card h3 {
  margin: 0;
  font: 500 25px/1.25 $font-display;
}

.pause-dialog-desc {
  margin: 12px auto 22px;
  max-width: 32ch;
  color: $text-secondary;
  font-size: 13px;
  line-height: 1.7;
}

.pause-dialog-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.note-delete-overlay {
  position: fixed;
  inset: 0;
  z-index: 22000;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(20,20,19,.5);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  animation: awayFadeIn .2s ease;
}

.note-delete-card {
  width: min(400px, 100%);
  padding: 28px;
  border: 1px solid rgba(255,255,255,.74);
  border-radius: 22px;
  text-align: center;
  color: $text-primary;
  background:
    radial-gradient(260px 140px at 50% 0%, rgba($danger-color,.08), transparent 70%),
    rgba(250,249,245,.94);
  box-shadow: 0 1px 0 rgba(255,255,255,.92) inset, 0 24px 70px rgba(20,20,19,.22);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  animation: awaySlideUp .24s $ease-spring;
}

.note-delete-mark {
  display: grid;
  width: 48px;
  height: 48px;
  margin: 0 auto 14px;
  place-items: center;
  border-radius: 50%;
  color: $danger-color;
  font-size: 20px;
  background: rgba($danger-color,.09);
  box-shadow: 0 0 0 1px rgba($danger-color,.12);
}

.note-delete-kicker {
  margin: 0 0 6px;
  color: $danger-color;
  font: 600 10px $font-mono;
  letter-spacing: .16em;
}

.note-delete-card h3 {
  margin: 0;
  font: 500 24px/1.3 $font-display;
}

.note-delete-desc {
  max-width: 31ch;
  margin: 11px auto 21px;
  color: $text-secondary;
  font-size: 13px;
  line-height: 1.7;
}

.note-delete-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;

  :deep(.el-button--danger) {
    color: #fff;
    border-color: rgba($danger-color,.72);
    background: linear-gradient(135deg, rgba($danger-color,.94), rgba(161,43,43,.94));
    box-shadow: 0 1px 0 rgba(255,255,255,.2) inset, 0 6px 16px rgba($danger-color,.17);
  }
}

@keyframes awayFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
.away-dialog-card {
  background: #fff;
  border-radius: 16px;
  padding: 40px 48px 32px;
  text-align: center;
  width: min(440px, calc(100vw - 32px));
  box-sizing: border-box;
  min-width: 380px;
  max-width: 440px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
  animation: awaySlideUp 0.3s ease;
}
@keyframes awaySlideUp {
  from { transform: translateY(30px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
.away-dialog-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.away-dialog-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #fef3c7;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: 700;
  color: #f59e0b;
}
.away-dialog-header h3 {
  width: 100%;
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  line-height: 1.5;
  text-align: center;
  color: #1f2937;
}
.away-dialog-desc {
  width: 100%;
  margin: 8px 0 28px;
  font-size: 14px;
  text-align: center;
  color: #6b7280;
}
.away-dialog-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.away-btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  padding: 14px 0 !important;
}
.away-btn-exit {
  color: #ef4444 !important;
  border-color: #fca5a5 !important;
  &:hover {
    color: #dc2626 !important;
    border-color: #ef4444 !important;
  }
}

@media (max-width: 480px) {
  .away-dialog-card {
    min-width: 0;
    padding: 32px 24px 24px;
  }
}

.calibration-overlay {
  position: fixed; inset: 0;
  padding: 20px;
  background: rgba(20,20,19,.5);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  display: flex; align-items: center; justify-content: center;
  z-index: 10000;
}
.calibration-card {
  background:
    radial-gradient(320px 160px at 50% 0%, rgba(201,100,66,.1), transparent 72%),
    rgba(250,249,245,.93);
  border: 1px solid rgba(255,255,255,.72);
  border-radius: 22px;
  padding: 32px;
  text-align: center;
  max-width: 500px;
  width: 100%;
  box-shadow: 0 1px 0 rgba(255,255,255,.9) inset, 0 24px 70px rgba(20,20,19,.22);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
}
.calibration-target {
  position: relative;
  width: 120px; height: 120px;
  margin: 0 auto 24px;
}
.cal-dot-ring {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
}
.cal-dot {
  width: 20px; height: 20px;
  border-radius: 50%;
  background: #c96442;
  transition: transform 0.3s, opacity 0.3s;
  &.pulsing {
    animation: cal-pulse 1.2s ease-in-out infinite;
  }
  &.complete {
    background: #17a34a;
    transform: scale(1.3);
  }
}
@keyframes cal-pulse {
  0%, 100% { transform: scale(1); opacity: 0.7; box-shadow: 0 0 0 0 rgba(201,100,66,0.4); }
  50% { transform: scale(1.15); opacity: 1; box-shadow: 0 0 0 12px rgba(201,100,66,0); }
}
.cal-corner {
  position: absolute;
  width: 24px; height: 24px;
  border-color: #c96442;
  border-style: solid;
  &.tl { top: 0; left: 0; border-width: 3px 0 0 3px; border-radius: 6px 0 0 0; }
  &.tr { top: 0; right: 0; border-width: 3px 3px 0 0; border-radius: 0 6px 0 0; }
  &.bl { bottom: 0; left: 0; border-width: 0 0 3px 3px; border-radius: 0 0 0 6px; }
  &.br { bottom: 0; right: 0; border-width: 0 3px 3px 0; border-radius: 0 0 6px 0; }
}
.cal-hint {
  font-size: 15px;
  color: #333;
  margin: 0 0 20px;
  small { color: #999; font-size: 12px; }
}
.cal-actions {
  display: flex; gap: 12px; justify-content: center;
}

/* 校准采样覆盖层（全屏） */
.calibration-overlay-active {
  position: fixed; inset: 0;
  background: rgba(20,20,19,.5);
  backdrop-filter: blur(8px);
  z-index: 10000;
}
.cal-bottom-bar {
  position: fixed;
  bottom: 48px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  width: min(440px, calc(100vw - 32px));
  gap: 14px;
  padding: 22px 24px;
  border: 1px solid rgba(255,255,255,.16);
  border-radius: 20px;
  background: rgba(20,20,19,.7);
  box-shadow: 0 20px 60px rgba(0,0,0,.28);
  backdrop-filter: blur(18px);
  z-index: 10001;
}
.cal-phase-badge {
  background: rgba(255,255,255,0.1);
  color: #fff;
  font-size: 12px;
  padding: 4px 14px;
  border-radius: 999px;
}
.cal-progress-bar {
  width: 100%;
  height: 6px;
  background: rgba(255,255,255,0.2);
  border-radius: 4px;
  overflow: hidden;
}
.cal-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #c96442, #e88d62);
  border-radius: 4px;
  transition: width 0.5s ease;
}
.cal-hint-active {
  font-size: 16px;
  color: #fff;
  margin: 0;
  text-shadow: 0 1px 4px rgba(0,0,0,0.5);
}

/* 多距离模式选择 */
.cal-select-card {
  max-width: 480px;
}
.cal-select-title {
  font: 500 24px/1.25 $font-display;
  color: $text-primary;
  margin: 0 0 8px;
}
.cal-select-sub {
  font-size: 13px;
  color: $text-secondary;
  margin: 0 0 24px;
}
.cal-mode-list {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}
.cal-mode-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 12px;
  border: 1px solid rgba(255,255,255,.72);
  border-radius: 14px;
  background: rgba(255,255,255,.46);
  box-shadow: 0 1px 0 rgba(255,255,255,.8) inset, 0 4px 14px rgba(20,20,19,.04);
  cursor: pointer;
  transition: all 0.2s;
  &:hover { border-color: rgba(201,100,66,.28); background: rgba(255,255,255,.68); transform: translateY(-1px); }
  &.active { border-color: rgba(201,100,66,.42); background: rgba(201,100,66,.1); box-shadow: 0 0 0 2px rgba(201,100,66,.08); }
  &.done { border-color: rgba(23,163,74,.24); background: rgba(23,163,74,.07); }
}
.cal-mode-icon {
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
}
.cal-mode-dot {
  width: 16px; height: 16px;
  border-radius: 50%;
  border: 2px solid $text-placeholder;
}
.cal-mode-item.active .cal-mode-dot {
  border-color: #c96442;
  background: #c96442;
}
.cal-mode-check {
  width: 32px; height: 32px;
  border-radius: 50%;
  background: #17a34a;
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 18px;
  font-weight: bold;
}
.cal-mode-info {
  text-align: center;
}
.cal-mode-name {
  font-size: 14px;
  font-weight: 600;
  color: $text-primary;
}
.cal-mode-status {
  font-size: 12px;
  color: $text-placeholder;
  margin-top: 2px;
}
.cal-mode-item.done .cal-mode-status { color: #17a34a; }

@media (max-width: 560px) {
  .pause-dialog-card,
  .note-delete-card,
  .calibration-card { padding: 26px 20px; }
  .pause-dialog-actions,
  .note-delete-actions { grid-template-columns: 1fr; }
  .cal-mode-list { flex-direction: column; }
  .cal-mode-item { flex-direction: row; justify-content: flex-start; padding: 12px 14px; }
  .cal-mode-info { text-align: left; }
}

/* 注视状态栏中的模式标签 */
.gaze-mode-tag {
  display: inline-block;
  font-size: 12px;
  font-weight: 500;
  padding: 2px 10px;
  border-radius: 999px;
  background: rgba(201,100,66,0.12);
  color: #c96442;
  margin: 0 6px;
  cursor: pointer;
  transition: background 0.2s, transform 0.2s;
  &:hover { background: rgba(201,100,66,0.25); transform: scale(1.05); }
  &.changing {
    animation: mode-change-pulse 0.8s ease;
  }
}
@keyframes mode-change-pulse {
  0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(201,100,66,0.3); }
  40% { transform: scale(1.2); box-shadow: 0 0 0 6px rgba(201,100,66,0.15); }
  100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(201,100,66,0); }
}
</style>

<style>
#webgazerVideoContainer {
  position: fixed !important;
  bottom: 20px !important; right: 20px !important;
  top: auto !important; left: auto !important;
  width: 50px !important; height: 50px !important;
  border-radius: 6px !important;
  overflow: hidden !important;
  z-index: 9999 !important;
  border: 1px solid rgba(201,100,66,0.3) !important;
  display: none !important;
}
#webgazerVideoContainer video {
  width: 100% !important; height: 100% !important; object-fit: cover !important;
}
#webgazerVideoContainer canvas {
  position: absolute !important; top: 0 !important; left: 0 !important;
  width: 100% !important; height: 100% !important;
}
#webgazerVideoContainer.show {
  display: block !important;
  width: 120px !important; height: 90px !important;
}
</style>
