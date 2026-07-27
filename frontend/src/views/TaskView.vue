<template>
  <div class="task-page">
    <section class="task-hero">
      <div class="hero-copy">
        <span class="hero-kicker">TODAY · 每日计划</span>
        <h1>{{ dateLabel }}</h1>
        <p>{{ unfinishedCount ? `还有 ${unfinishedCount} 项值得专注` : '今天的任务已经全部收尾' }}</p>
      </div>
      <div class="hero-actions">
        <el-button class="secondary-action" @click="$router.push('/review-stats')">学习数据</el-button>
        <el-button class="secondary-action agent-action" @click="showApiKeyDialog = true">Agent 接入</el-button>
        <el-button type="primary" class="create-action" @click="openCreate">＋ 新建任务</el-button>
      </div>
    </section>

    <section class="summary-grid" aria-label="今日任务概览">
      <article class="summary-card summary-progress">
        <div class="progress-ring" :style="{ '--progress': `${completionRate * 3.6}deg` }">
          <span>{{ completionRate }}%</span>
        </div>
        <div>
          <span class="summary-label">完成进度</span>
          <strong>{{ completedCount }} / {{ tasks.length }}</strong>
          <small>{{ unfinishedCount ? `下一步：完成一件最重要的事` : '漂亮，今日计划已完成' }}</small>
        </div>
      </article>
      <article class="summary-card">
        <span class="summary-icon warm">◷</span>
        <div>
          <span class="summary-label">计划投入</span>
          <strong>{{ plannedTotal }} <em>分钟</em></strong>
          <small>{{ formatDuration(plannedTotal) }}</small>
        </div>
      </article>
      <article class="summary-card">
        <span class="summary-icon green">✓</span>
        <div>
          <span class="summary-label">实际学习</span>
          <strong>{{ actualTotal }} <em>分钟</em></strong>
          <small>记录真实节奏，不追求完美</small>
        </div>
      </article>
    </section>

    <div class="planner-toolbar">
      <div class="date-nav">
        <el-button text class="nav-arrow" aria-label="上一天" @click="changeDate(-1)">‹</el-button>
        <el-date-picker v-model="currentDate" type="date" format="YYYY-MM-DD" value-format="YYYY-MM-DD"
          class="date-picker" />
        <el-button text class="nav-arrow" aria-label="下一天" @click="changeDate(1)">›</el-button>
        <el-button text class="today-button" @click="goToday">回到今天</el-button>
      </div>
      <div class="view-filters" aria-label="筛选任务">
        <button v-for="filter in statusFilters" :key="filter.value" type="button"
          :class="{ active: statusFilter === filter.value }" @click="statusFilter = filter.value">
          {{ filter.label }}
          <span>{{ filter.count }}</span>
        </button>
      </div>
    </div>

    <section v-loading="loadingTasks" class="task-board">
      <header class="task-board-head">
        <div>
          <h2>{{ statusFilter === 'all' ? '今日任务' : statusFilters.find(item => item.value === statusFilter)?.label }}</h2>
          <span>{{ filteredTasks.length }} 项</span>
        </div>
        <p>调整状态 · 点击任务查看详情</p>
      </header>

      <div v-if="filteredTasks.length" class="task-cards">
        <article v-for="task in filteredTasks" :key="task.id" class="task-card"
          :class="{ done: task.status === '已完成', running: task.status === '进行中', high: task.priority === '高' }">
          <div class="timeline-cell" aria-hidden="true">
            <time>{{ task.planned_start_at ? formatTime(task.planned_start_at) : '待安排' }}</time>
            <span class="timeline-dot"></span>
          </div>

          <button class="task-main" type="button" @click="openEdit(task)">
            <span class="task-title">{{ task.content }}</span>
            <span v-if="task.status === '已完成' && task.completed_at" class="task-completed-at">✓ {{ formatTime(task.completed_at) }} 完成</span>
            <span class="task-meta">
              <b :class="`priority priority-${task.priority}`">{{ task.priority }}优先级</b>
              <span v-if="task.subject_name">{{ task.subject_name }}</span>
              <span>约 {{ task.estimated_minutes || 0 }} 分钟</span>
              <span v-if="expectedEndTime(task) && task.status !== '已完成'" class="expected-time">预计 {{ expectedEndTime(task) }} 完成</span>
            </span>
            <span v-if="task.chapter_name || task.course_name" class="course-binding">
              {{ task.chapter_name || task.course_name }}
            </span>
            <small v-if="task.notes" class="task-note">{{ task.notes }}</small>
          </button>

          <div class="task-actions">
            <select :value="task.status" class="status-picker" :class="`status-${task.status}`"
              aria-label="任务状态" @change="handleStatusSelect(task, $event)">
              <option value="未开始">未完成</option>
              <option value="进行中">处理中</option>
              <option value="已完成">已完成</option>
            </select>
            <el-button v-if="task.course_id" text class="course-button" @click="openCourse(task)">去学习</el-button>
            <span v-else class="action-placeholder" aria-hidden="true"></span>
            <el-dropdown trigger="click" @command="handleTaskCommand($event, task)">
              <button type="button" class="more-button" :aria-label="`更多操作：${task.content}`">•••</button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="edit">编辑任务</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除任务</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </article>
      </div>

      <div v-else class="empty-state">
        <span>EMPTY DAY</span>
        <h3>{{ tasks.length ? '这里暂时没有任务' : '这一天还没有安排' }}</h3>
        <p>{{ tasks.length ? '换一个筛选条件看看。' : '从一门课程或一个清晰的小目标开始。' }}</p>
        <el-button v-if="!tasks.length" type="primary" @click="openCreate">布置第一项任务</el-button>
      </div>
    </section>

    <!-- 编辑/创建弹窗 -->
    <el-dialog v-model="dialogVisible" class="task-editor-dialog"
      :title="isEditing ? '编辑任务' : '新建任务'" width="720px" destroy-on-close>
      <el-form :model="form" label-position="top" class="task-editor-form">
        <div class="form-section-heading">
          <div><strong>基本信息</strong><span>明确要做什么，以及它的重要程度</span></div>
        </div>

        <!-- 任务类型 -->
        <el-form-item label="任务类型" class="task-type-field">
          <el-radio-group v-model="form.task_type" class="task-type-switch">
            <el-radio value="video_task">
              <span class="type-option"><strong>课程任务</strong><small>绑定课程或视频，学习后自动完成</small></span>
            </el-radio>
            <el-radio value="generic">
              <span class="type-option"><strong>普通任务</strong><small>用于复习、整理等自定义事项</small></span>
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="任务名称">
          <el-input v-model="form.content" :placeholder="form.task_type === 'video_task' ? '自动填充：视频名称（可选修改）' : '例如：复习笔记整理'" />
        </el-form-item>

        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="优先级">
              <el-select v-model="form.priority" style="width:100%">
                <el-option label="高" value="高" />
                <el-option label="中" value="中" />
                <el-option label="低" value="低" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="预估时长(分钟)">
              <el-input-number v-model="form.estimated_minutes" :min="0" :max="600" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="学科">
              <el-select v-model="form.subject_id" clearable placeholder="选择学科" style="width:100%"
                @change="onSubjectChange">
                <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <div class="form-section-heading">
          <div><strong>时间安排</strong><span>预计完成时间可留空，由开始时间和时长自动推算</span></div>
        </div>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="计划开始时间">
              <el-date-picker v-model="form.planned_start_at" type="datetime" format="YYYY-MM-DD HH:mm" value-format="YYYY-MM-DD HH:mm:ss" placeholder="选择时间" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预计完成时间">
              <el-date-picker v-model="form.planned_end_at" type="datetime" format="YYYY-MM-DD HH:mm" value-format="YYYY-MM-DD HH:mm:ss" placeholder="留空则按预计时长计算" style="width:100%" />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- video_task 模式：级联选择器 -->
        <template v-if="form.task_type === 'video_task'">
          <div class="form-section-heading">
            <div><strong>学习内容</strong><span>按顺序选择书本、课程和视频</span></div>
          </div>
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="书本">
                <el-select v-model="form.book_id" clearable filterable placeholder="选择书本" style="width:100%" :disabled="!form.subject_id">
                  <el-option v-for="b in filteredTextbooks" :key="b.id" :label="b.book_name + (b.teacher ? ' (' + b.teacher + ')' : '')" :value="b.id" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="课程">
                <el-select v-model="form.course_id" clearable filterable placeholder="选择课程" style="width:100%"
                  @change="onCourseChange">
                  <el-option v-for="c in filteredCourses" :key="c.id" :label="c.name" :value="c.id" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="视频（可选）">
            <el-select v-model="form.chapter_id" clearable filterable placeholder="不选则任务绑定整门课程" style="width:100%"
              :disabled="!form.course_id" @change="onChapterSelect($event)">
              <el-option v-for="ch in chaptersWithProgress" :key="ch.id" :label="ch.name + (ch.is_completed ? ' [已完成]' : ch.progress_percent > 0 ? ' [' + ch.progress_percent + '%]' : '')" :value="ch.id">
                <span>{{ ch.name }}</span>
                <span v-if="ch.is_completed" style="float:right;color:#52c41a;font-size:12px">已完成</span>
                <span v-else-if="ch.progress_percent > 0" style="float:right;color:#faad14;font-size:12px">{{ ch.progress_percent }}%</span>
              </el-option>
            </el-select>
          </el-form-item>
        </template>

        <div class="form-section-heading compact">
          <div><strong>补充信息</strong><span>可选</span></div>
        </div>
        <el-form-item label="备注">
          <el-input v-model="form.notes" type="textarea" :rows="2" placeholder="备注信息（可选）" />
        </el-form-item>
        <el-form-item v-if="isEditing" label="实际完成时长(分钟)">
          <el-input-number v-model="form.actual_minutes" :min="0" :max="600" style="width:100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="editor-footer">
          <span>修改会立即同步到每日计划</span>
          <div>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" @click="saveTask" :loading="saving">保存任务</el-button>
          </div>
        </div>
      </template>
    </el-dialog>

    <!-- API Key 管理 + CLI 工具弹窗 -->
    <el-dialog v-model="showApiKeyDialog" title="API 密钥管理" width="600px">
      <el-tabs v-model="activeApiTab">
        <el-tab-pane label="API Key" name="keys">
          <div class="api-key-list">
            <div v-for="k in apiKeys" :key="k.id" class="api-key-item">
              <div class="api-key-info">
                <strong>{{ k.name }}</strong>
                <code>{{ k.prefix }}****</code>
                <small v-if="k.last_used_at">最后使用: {{ k.last_used_at }}</small>
              </div>
              <el-button text type="danger" size="small" @click="handleDeleteApiKey(k)">删除</el-button>
            </div>
            <div v-if="apiKeys.length === 0" class="empty-state">
              <p>暂无 API Key</p>
            </div>
          </div>
          <div class="api-key-create">
            <el-input v-model="newApiKeyName" placeholder="密钥名称，如：手机计时器" size="small" style="width:260px" />
            <el-button type="primary" size="small" @click="handleCreateApiKey" :loading="creatingKey">创建密钥</el-button>
          </div>
          <div v-if="createdKeyPlain" class="api-key-result">
            <p class="warn">请立即保存此密钥，关闭后不再显示:</p>
            <el-input :model-value="createdKeyPlain" readonly>
              <template #append>
                <el-button @click="copyKey">复制</el-button>
              </template>
            </el-input>
          </div>
        </el-tab-pane>

        <el-tab-pane label="接入工具" name="cli">
          <div class="cli-section">
            <h3 style="margin-top:0">CLI、OpenAPI 与 MCP</h3>
            <p class="cli-desc">下载接入工具后，请从统一文档中心查看配置、命令和安全说明，避免使用过期示例。</p>

            <div class="cli-download-row">
              <el-button type="primary" @click="downloadCli" :loading="downloadingCli">下载 ischool_cli.py</el-button>
              <el-button @click="downloadMcpConfig">下载 MCP 配置模板</el-button>
              <el-button @click="showApiKeyDialog = false; router.push('/docs?section=agent')">打开完整指南</el-button>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  fetchTasks, createTask, updateTask, deleteTask,
  fetchTaskCourses, updateTaskStatus,
  fetchApiKeys, createApiKey, deleteApiKey,
  fetchTaskTextbooks, fetchUnfinishedVideos,
} from '@/api/tasks'
import type { DailyTask, CourseWithChapters, ApiKeyItem, ApiKeyCreated, TextbookItem, ChapterWithProgress } from '@/api/tasks'
import { getSubjects } from '@/api/subjects'

const router = useRouter()

function localDateString(date = new Date()) {
  const offset = date.getTimezoneOffset() * 60_000
  return new Date(date.getTime() - offset).toISOString().slice(0, 10)
}

const currentDate = ref(localDateString())
const tasks = ref<DailyTask[]>([])
const subjects = ref<any[]>([])
const courses = ref<CourseWithChapters[]>([])
const textbooks = ref<TextbookItem[]>([])
const chaptersWithProgress = ref<ChapterWithProgress[]>([])
const apiKeys = ref<ApiKeyItem[]>([])
const loadingTasks = ref(false)
let taskLoadSequence = 0
const plannedTotal = computed(() => tasks.value.reduce((sum, task) => sum + (task.estimated_minutes || 0), 0))
const actualTotal = computed(() => tasks.value.reduce((sum, task) => sum + (task.actual_minutes || 0), 0))
const unfinishedCount = computed(() => tasks.value.filter(task => task.status !== '已完成').length)
const completedCount = computed(() => tasks.value.length - unfinishedCount.value)
const completionRate = computed(() => tasks.value.length ? Math.round((completedCount.value / tasks.value.length) * 100) : 0)
const statusFilter = ref<'all' | 'todo' | 'running' | 'done'>('all')
const statusFilters = computed(() => [
  { value: 'all' as const, label: '全部', count: tasks.value.length },
  { value: 'todo' as const, label: '待完成', count: tasks.value.filter(task => task.status !== '已完成').length },
  { value: 'running' as const, label: '进行中', count: tasks.value.filter(task => task.status === '进行中').length },
  { value: 'done' as const, label: '已完成', count: tasks.value.filter(task => task.status === '已完成').length },
])
const filteredTasks = computed(() => {
  if (statusFilter.value === 'todo') return tasks.value.filter(task => task.status !== '已完成')
  if (statusFilter.value === 'running') return tasks.value.filter(task => task.status === '进行中')
  if (statusFilter.value === 'done') return tasks.value.filter(task => task.status === '已完成')
  return tasks.value
})
const dateLabel = computed(() => {
  const date = new Date(`${currentDate.value}T00:00:00`)
  return new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', weekday: 'short' }).format(date)
})

function formatDuration(minutes: number) {
  if (!minutes) return '还没有安排学习时长'
  if (minutes < 60) return `约 ${minutes} 分钟的专注时间`
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return `约 ${hours} 小时${rest ? ` ${rest} 分钟` : ''}`
}

// Dialog
const dialogVisible = ref(false)
const isEditing = ref(false)
const editingId = ref<string | null>(null)
const form = ref({
  task_type: 'video_task',
  content: '',
  priority: '中',
  subject_id: null as string | null,
  book_id: null as string | null,
  course_id: null as string | null,
  chapter_id: null as string | null,
  estimated_minutes: 0,
  actual_minutes: 0,
  planned_start_at: null as string | null,
  planned_end_at: null as string | null,
  notes: '',
})
const saving = ref(false)

// API Key dialog
const showApiKeyDialog = ref(false)
const newApiKeyName = ref('')
const createdKeyPlain = ref('')
const creatingKey = ref(false)

// 计算属性：按学科过滤书本
const filteredTextbooks = computed(() => {
  if (!form.value.subject_id) return []
  return textbooks.value.filter(t => t.subject_id === form.value.subject_id)
})

// 计算属性：按学科过滤课程
const filteredCourses = computed(() => {
  if (!form.value.subject_id) return courses.value
  return courses.value.filter(c => c.subject_id === form.value.subject_id)
})

// 科目变化时重新加载书本/课程和清空后续选择
async function onSubjectChange() {
  form.value.book_id = null
  form.value.course_id = null
  form.value.chapter_id = null
  chaptersWithProgress.value = []
  if (form.value.subject_id) {
    try {
      const [tbRes, csRes] = await Promise.all([
        fetchTaskTextbooks(form.value.subject_id),
        fetchTaskCourses(form.value.subject_id),
      ])
      textbooks.value = tbRes || []
      courses.value = csRes || []
    } catch { textbooks.value = []; courses.value = [] }
  } else {
    textbooks.value = []
    try {
      const res = await fetchTaskCourses()
      courses.value = res || []
    } catch { courses.value = [] }
  }
}

// 课程变化时加载视频
async function onCourseChange() {
  form.value.chapter_id = null
  chaptersWithProgress.value = []
  if (form.value.course_id) {
    try {
      const selectedCourse = courses.value.find(c => c.id === form.value.course_id)
      if (selectedCourse && !isEditing.value && !form.value.content.trim()) {
        form.value.content = selectedCourse.name
      }
      if (selectedCourse?.subject_id && !form.value.subject_id) {
        form.value.subject_id = selectedCourse.subject_id
        const textbookRes = await fetchTaskTextbooks(selectedCourse.subject_id)
        textbooks.value = textbookRes || []
      }
      const res = await fetchUnfinishedVideos(form.value.course_id)
      chaptersWithProgress.value = res || []
    } catch { chaptersWithProgress.value = [] }
  }
}

// 选择视频时自动填充任务名称
function onChapterSelect(chapterId: string | null) {
  if (chapterId) {
    const ch = chaptersWithProgress.value.find(c => c.id === chapterId)
    if (ch && !isEditing.value) {
      form.value.content = ch.name
    }
  }
}

function formatTime(iso: string | null) {
  if (!iso) return ''
  return iso.slice(11, 16)
}

function expectedEndTime(task: DailyTask) {
  if (task.planned_end_at) return formatTime(task.planned_end_at)
  if (!task.planned_start_at || !task.estimated_minutes) return ''
  const start = new Date(task.planned_start_at.replace(' ', 'T'))
  if (Number.isNaN(start.getTime())) return ''
  start.setMinutes(start.getMinutes() + task.estimated_minutes)
  return start.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false })
}

function toDateTimeLocal(value: string | null) {
  if (!value) return ''
  return value.slice(0, 16)
}

async function inlineUpdate(task: DailyTask, patch: Record<string, unknown>) {
  try {
    const result = await updateTask(task.id, patch)
    if (result?.data) Object.assign(task, result.data)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '单元格保存失败')
    await loadTasks()
  }
}

function updatePlannedStart(task: DailyTask, event: Event) {
  const value = (event.target as HTMLInputElement).value
  task.planned_start_at = value ? `${value}:00` : null
  inlineUpdate(task, { planned_start_at: task.planned_start_at })
}

async function changeTaskStatus(task: DailyTask, status: string) {
  if (status === '已完成') {
    try {
      await updateTaskStatus(task.id, {
        status: '已完成',
        actual_minutes: task.estimated_minutes || 0,
      })
      await loadTasks()
    } catch (e: any) {
      ElMessage.error(e?.response?.data?.detail || '状态更新失败')
      await loadTasks()
    }
    return
  }
  try {
    await updateTaskStatus(task.id, { status })
    await loadTasks()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '状态更新失败')
    await loadTasks()
  }
}

function changeDate(offset: number) {
  const d = new Date(`${currentDate.value}T12:00:00`)
  d.setDate(d.getDate() + offset)
  currentDate.value = localDateString(d)
}

function goToday() {
  currentDate.value = localDateString()
}

async function loadTasks() {
  const sequence = ++taskLoadSequence
  loadingTasks.value = true
  try {
    const taskRes = await fetchTasks({ date: currentDate.value })
    if (sequence === taskLoadSequence) {
      tasks.value = taskRes || []
    }
  } catch (e: any) {
    if (sequence === taskLoadSequence) ElMessage.error('加载任务失败')
  } finally {
    if (sequence === taskLoadSequence) loadingTasks.value = false
  }
}

async function loadSubjects() {
  try {
    subjects.value = await getSubjects()
  } catch { /* ignore */ }
}

async function loadCourses() {
  try {
    const res = await fetchTaskCourses()
    courses.value = res || []
  } catch { /* ignore */ }
}

async function loadApiKeys() {
  try {
    const res = await fetchApiKeys()
    apiKeys.value = res || []
  } catch { /* ignore */ }
}

watch(currentDate, () => {
  loadTasks()
})

onMounted(() => {
  loadTasks()
})

function openCreate() {
  isEditing.value = false
  editingId.value = null
  form.value = { task_type: 'video_task', content: '', priority: '中', subject_id: null, book_id: null, course_id: null, chapter_id: null, estimated_minutes: 0, actual_minutes: 0, planned_start_at: null, planned_end_at: null, notes: '' }
  textbooks.value = []
  chaptersWithProgress.value = []
  dialogVisible.value = true
  if (!subjects.value.length) loadSubjects()
  if (!courses.value.length) loadCourses()
}

function openEdit(task: DailyTask) {
  isEditing.value = true
  editingId.value = task.id
  form.value = {
    task_type: task.task_type || 'video_task',
    content: task.content,
    priority: task.priority,
    subject_id: task.subject_id,
    book_id: null,
    course_id: task.course_id,
    chapter_id: task.chapter_id,
    estimated_minutes: task.estimated_minutes,
    actual_minutes: task.actual_minutes,
    planned_start_at: task.planned_start_at || null,
    planned_end_at: task.planned_end_at || null,
    notes: task.notes || '',
  }
  if (!subjects.value.length) loadSubjects()
  // 如果是 video_task，加载相关数据
  fetchTaskCourses(task.subject_id || undefined).then(r => { courses.value = r || [] }).catch(() => {})
  if (task.subject_id) fetchTaskTextbooks(task.subject_id).then(r => { textbooks.value = r || [] }).catch(() => {})
  if (task.course_id) {
    fetchUnfinishedVideos(task.course_id).then(r => { chaptersWithProgress.value = r || [] }).catch(() => {})
  }
  dialogVisible.value = true
}

function handleStatusSelect(task: DailyTask, event: Event) {
  changeTaskStatus(task, (event.target as HTMLSelectElement).value)
}

async function saveTask() {
  if (!form.value.content.trim()) {
    ElMessage.warning('请输入任务名称')
    return
  }
  if (form.value.task_type === 'video_task' && !form.value.course_id) {
    ElMessage.warning('课程任务至少需要绑定一门课程')
    return
  }
  saving.value = true
  try {
    const payload = {
      task_type: form.value.task_type,
      content: form.value.content.trim(),
      priority: form.value.priority,
      subject_id: form.value.subject_id,
      course_id: form.value.task_type === 'video_task' ? form.value.course_id : null,
      chapter_id: form.value.task_type === 'video_task' ? form.value.chapter_id : null,
      estimated_minutes: form.value.estimated_minutes,
      planned_start_at: form.value.planned_start_at,
      planned_end_at: form.value.planned_end_at,
      notes: form.value.notes,
    }
    if (isEditing.value && editingId.value) {
      await updateTask(editingId.value, payload)
      ElMessage.success('任务已更新')
    } else {
      await createTask({ ...payload, date: currentDate.value })
      ElMessage.success('任务已创建')
    }
    dialogVisible.value = false
    await loadTasks()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function openCourse(task: DailyTask) {
  if (!task.course_id) return
  // 自动将任务标记为进行中
  if (task.status !== '进行中' && task.status !== '已完成') {
    try {
      await updateTaskStatus(task.id, { status: '进行中' })
    } catch { /* ignore */ }
  }
  router.push(`/course/${task.course_id}?task_id=${task.id}`)
}

function handleTaskCommand(command: string, task: DailyTask) {
  if (command === 'edit') openEdit(task)
  if (command === 'delete') handleDelete(task)
}

async function handleDelete(task: DailyTask) {
  try {
    await ElMessageBox.confirm('确认删除此任务？', '确认')
    await deleteTask(task.id)
    ElMessage.success('已删除')
    await loadTasks()
  } catch { /* ignore */ }
}

async function handleCreateApiKey() {
  if (!newApiKeyName.value.trim()) {
    ElMessage.warning('请输入密钥名称')
    return
  }
  creatingKey.value = true
  try {
    const res = await createApiKey(newApiKeyName.value.trim())
    createdKeyPlain.value = res.plain_key
    newApiKeyName.value = ''
    await loadApiKeys()
    ElMessage.success('密钥已创建')
  } catch {
    ElMessage.error('创建失败')
  } finally {
    creatingKey.value = false
  }
}

function handleDeleteApiKey(key: ApiKeyItem) {
  ElMessageBox.confirm('删除后使用此密钥的外部应用将无法访问，确认删除？', '确认').then(async () => {
    await deleteApiKey(key.id)
    ElMessage.success('已删除')
    await loadApiKeys()
  }).catch(() => {})
}

async function copyKey() {
  try {
    await navigator.clipboard.writeText(createdKeyPlain.value)
    ElMessage.success('已复制')
  } catch {
    ElMessage.error('复制失败')
  }
}

watch(showApiKeyDialog, (v) => {
  if (v) {
    createdKeyPlain.value = ''
    loadApiKeys()
  }
})

// ── CLI 相关 ──────────────────────────────────────────────────────

const activeApiTab = ref('keys')
const downloadingCli = ref(false)
async function downloadCli() {
  downloadingCli.value = true
  try {
    await downloadFile('/api/v1/tasks/cli/download', 'ischool_cli.py')
  } finally {
    downloadingCli.value = false
  }
}

async function downloadMcpConfig() {
  await downloadFile('/api/v1/tasks/cli/mcp-config', 'ischool_mcp.json')
}

async function downloadFile(url: string, filename: string) {
  try {
    const resp = await fetch(url)
    if (!resp.ok) throw new Error('下载失败')
    const blob = await resp.blob()
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(a.href)
    ElMessage.success('已下载: ' + filename)
  } catch {
    ElMessage.error('下载失败')
  }
}
</script>

<style scoped>
.task-page {
  max-width: 1440px;
  margin: 0 auto;
  padding: 16px 24px 72px;
}
.task-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 14px 2px 16px;
  color: #141413;
  border-bottom: 1px solid #e1ddd3;
}
.hero-copy { max-width: 720px; }
.hero-kicker { font-size: 12px; font-weight: 650; letter-spacing: .08em; color: #b55a3a; }
.hero-copy h1 { margin: 3px 0; font-family: Georgia, 'Songti SC', serif; font-size: 23px; font-weight: 500; line-height: 1.3; }
.hero-copy p { margin: 0; color: #6d6a64; font-size: 13px; }
.hero-actions {
  display: flex;
  align-items: center;
  align-self: start;
  gap: 8px;
}
.planner-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin: 12px 0 0;
  padding: 8px 10px;
  border: 1px solid #ded9cf;
  border-bottom: 0;
  border-radius: 6px 6px 0 0;
  background: #faf9f5;
}
.date-nav {
  display: flex;
  align-items: center;
  gap: 8px;
}
.toolbar-note { color: #77736c; font-size: 12px; }
.checkin-card {
  background: #f5f4ed;
  padding: 8px 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}
.checkin-stat {
  font-weight: 700;
  font-size: 18px;
  color: #c96442;
}
.checkin-label {
  color: #666;
}
.checkin-rate {
  font-weight: 600;
  font-size: 14px;
  padding: 2px 8px;
  border-radius: 4px;
}
.checkin-rate.good { background: #e6f7e6; color: #389e0d; }
.checkin-rate.mid { background: #fff7e6; color: #d46b08; }

.task-list {
  min-height: 120px;
  overflow-x: auto;
  border: 1px solid #ded9cf;
  border-radius: 0 0 6px 6px;
  background: #fffefa;
  box-shadow: 0 8px 24px rgba(58, 49, 39, .045);
}
.task-sheet { min-width: 1240px; }
.sheet-row {
  display: grid;
  grid-template-columns: 44px 104px 76px 130px minmax(230px, 1fr) 168px minmax(190px, .8fr) 100px 82px 104px;
  min-height: 44px;
  border-bottom: 1px solid #ebe7df;
  background: #fffefa;
}
.sheet-row:last-child { border-bottom: 0; }
.sheet-row:not(.sheet-head):hover { background: #fcf6f1; }
.sheet-row.running { background: #fffbf2; box-shadow: inset 3px 0 #d6a04b; }
.sheet-row.done { color: #95918a; background: #faf9f6; }
.sheet-row.done .task-name-input { color: #95918a; text-decoration: line-through; }
.sheet-head {
  position: sticky;
  top: 0;
  z-index: 2;
  min-height: 36px;
  color: #68645d;
  background: #f3f0e9;
  font-size: 12px;
  font-weight: 600;
}
.sheet-head > span,
.sheet-cell {
  display: flex;
  align-items: center;
  min-width: 0;
  padding: 5px 8px;
  border-right: 1px solid #e6e1d8;
}
.sheet-head > span:last-child,
.sheet-cell:last-child { border-right: 0; }
.sheet-cell { font-size: 13px; }
.cell-check { justify-content: center; padding: 0; }
.cell-date { color: #77736c; font-variant-numeric: tabular-nums; }
.cell-input,
.cell-select {
  width: 100%;
  height: 30px;
  box-sizing: border-box;
  border: 1px solid transparent;
  border-radius: 2px;
  outline: none;
  color: inherit;
  background: transparent;
  font: inherit;
}
.cell-input { padding: 0 6px; }
.cell-select { padding: 0 4px; cursor: pointer; }
.cell-input:hover,
.cell-select:hover { border-color: #d4cbc0; background: #fff; }
.cell-input:focus,
.cell-select:focus { border-color: #c96442; background: #fff; box-shadow: 0 0 0 1px #c96442; }
.cell-content { gap: 5px; }
.task-name-input { min-width: 0; font-weight: 500; }
.detail-link,
.cell-binding button,
.cell-actions button {
  padding: 2px 4px;
  border: 0;
  color: #b55a3a;
  background: transparent;
  cursor: pointer;
  white-space: nowrap;
}
.detail-link { opacity: 0; font-size: 12px; }
.sheet-row:hover .detail-link,
.detail-link:focus { opacity: 1; }
.cell-binding button { max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
.cell-binding .muted-link { color: #8d8982; }
.priority-select.priority-高 { color: #c53d3d; background: #fff1f0; }
.priority-select.priority-中 { color: #a76600; background: #fff7e6; }
.priority-select.priority-低 { color: #287355; background: #edf8f2; }
.status-select { font-weight: 500; }
.status-select.status-未开始 { color: #68645d; }
.status-select.status-进行中 { color: #9a650b; background: #fff7e5; }
.status-select.status-已完成 { color: #367555; background: #edf7f0; }
.duration-cell { gap: 2px; }
.duration-input { text-align: right; }
.duration-cell span { color: #8d8982; white-space: nowrap; }
.cell-actions {
  justify-content: flex-end;
  gap: 4px;
}
.cell-actions .danger-link { color: #a9473f; }
.task-list::-webkit-scrollbar { height: 10px; }
.task-list::-webkit-scrollbar-thumb { background: #cfc7bb; border: 2px solid #fffefa; }
.task-list::-webkit-scrollbar-track { background: #f3f0e9; }
.task-list :deep(.el-checkbox) { height: 28px; }
.task-list :deep(.el-checkbox__inner) { border-radius: 2px; }
.task-list :deep(.el-checkbox__input.is-checked .el-checkbox__inner) { background: #c96442; border-color: #c96442; }
.task-list :deep(.el-checkbox__label) { display: none; }
.task-list button:focus-visible {
  outline: 2px solid #c96442;
  outline-offset: 1px;
}

.empty-state {
  text-align: center;
  padding: 64px 20px;
  color: #766f65;
  background: #fff;
}
.empty-state > span { font: 600 11px ui-monospace, monospace; letter-spacing: .16em; color: #b47a51; }
.empty-state h3 { margin: 8px 0 4px; color: #2b2a27; font-family: Georgia, 'Songti SC', serif; font-size: 22px; }
.empty-state p { margin: 0 0 18px; }

/* API Key */
.api-key-list {
  margin-bottom: 12px;
}
.api-key-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}
.api-key-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.api-key-info code {
  font-size: 12px;
  color: #666;
  background: #f5f5f5;
  padding: 1px 6px;
  border-radius: 3px;
}
.api-key-info small {
  font-size: 11px;
  color: #999;
}
.api-key-create {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}
.api-key-result {
  background: #fffbe6;
  border: 1px solid #ffe58f;
  border-radius: 6px;
  padding: 12px;
}
.api-key-result .warn {
  font-size: 13px;
  color: #d46b08;
  margin-bottom: 8px;
}

/* CLI 工具 */
.cli-section {
  font-size: 14px;
  color: #333;
}
.cli-desc {
  color: #666;
  font-size: 13px;
  margin-bottom: 12px;
}
.cli-download-row {
  display: flex;
  gap: 10px;
  margin-bottom: 8px;
}
.cli-step {
  margin-bottom: 16px;
}
.cli-step strong {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
}
.cli-tip {
  font-size: 12px;
  color: #888;
  margin-top: 4px;
  margin-bottom: 0;
}
.cli-code-box {
  font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
}
.cli-commands {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.cli-cmd-item {
  display: flex;
  flex-direction: column;
}
.cli-cmd-label {
  font-size: 12px;
  color: #555;
  margin-bottom: 2px;
}

/* Daily focus workspace */
.task-page {
  max-width: 1180px;
  padding: 26px 28px 84px;
  color: #20231f;
}
.task-hero {
  padding: 8px 2px 22px;
  border-bottom: 0;
}
.hero-kicker {
  color: #c4623c;
  font-size: 11px;
  font-weight: 750;
  letter-spacing: .14em;
}
.hero-copy h1 {
  margin: 5px 0 4px;
  font-size: clamp(26px, 3vw, 38px);
  font-weight: 600;
  letter-spacing: -.035em;
}
.hero-copy p {
  color: #7b7d75;
  font-size: 14px;
}
.hero-actions {
  align-self: center;
  gap: 10px;
}
.hero-actions :deep(.el-button) {
  height: 40px;
  margin-left: 0;
  border-radius: 11px;
  font-weight: 650;
}
.hero-actions .secondary-action {
  border-color: #e6e5df;
  background: rgba(255, 255, 255, .8);
}
.hero-actions .create-action {
  padding: 0 19px;
  border-color: #222821;
  background: #222821;
  box-shadow: 0 7px 18px rgba(34, 40, 33, .16);
}

.summary-grid {
  display: grid;
  grid-template-columns: 1.15fr 1fr 1fr;
  gap: 12px;
  margin-bottom: 18px;
}
.summary-card {
  display: flex;
  align-items: center;
  gap: 15px;
  min-height: 92px;
  padding: 15px 18px;
  border: 1px solid #e9e8e2;
  border-radius: 16px;
  background: rgba(255, 255, 255, .9);
  box-shadow: 0 8px 24px rgba(54, 58, 49, .045);
}
.summary-card > div:last-child {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.summary-label {
  margin-bottom: 3px;
  color: #85877f;
  font-size: 12px;
}
.summary-card strong {
  color: #252923;
  font-size: 23px;
  font-variant-numeric: tabular-nums;
  line-height: 1.15;
}
.summary-card strong em {
  color: #71746d;
  font-size: 12px;
  font-style: normal;
  font-weight: 500;
}
.summary-card small {
  overflow: hidden;
  margin-top: 6px;
  color: #9a9b95;
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.progress-ring {
  --progress: 0deg;
  display: grid;
  width: 58px;
  height: 58px;
  flex: 0 0 58px;
  place-items: center;
  border-radius: 50%;
  background: conic-gradient(#d56b42 var(--progress), #eeeae3 0);
  position: relative;
}
.progress-ring::after {
  position: absolute;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: #fff;
  content: '';
}
.progress-ring span {
  z-index: 1;
  font-size: 12px;
  font-weight: 750;
}
.summary-icon {
  display: grid;
  width: 44px;
  height: 44px;
  flex: 0 0 44px;
  place-items: center;
  border-radius: 13px;
  font-size: 21px;
}
.summary-icon.warm { color: #c0653e; background: #fff0e8; }
.summary-icon.green { color: #4d7b63; background: #eaf4ed; }
.planner-toolbar {
  min-height: 48px;
  margin: 0 0 12px;
  padding: 5px 6px;
  border: 0;
  border-radius: 13px;
  background: #f1f1ec;
}
.date-nav { gap: 1px; }
.date-nav :deep(.date-picker) { width: 142px; }
.date-nav :deep(.el-input__wrapper) {
  border-radius: 9px;
  background: transparent;
  box-shadow: none;
}
.nav-arrow {
  width: 34px;
  padding: 0;
  color: #5e625b;
  font-size: 24px;
}
.today-button { color: #b65d3a; font-weight: 650; }
.view-filters {
  display: flex;
  align-items: center;
  gap: 3px;
}
.view-filters button {
  padding: 7px 10px;
  border: 0;
  border-radius: 9px;
  color: #72756e;
  background: transparent;
  cursor: pointer;
  font: inherit;
  font-size: 12px;
}
.view-filters button span {
  margin-left: 4px;
  opacity: .65;
  font-variant-numeric: tabular-nums;
}
.view-filters button:hover { color: #282c26; }
.view-filters button.active {
  color: #252a24;
  background: #fff;
  box-shadow: 0 2px 8px rgba(49, 53, 46, .07);
  font-weight: 700;
}
.task-board {
  overflow: hidden;
  border: 1px solid #e7e6e0;
  border-radius: 17px;
  background: rgba(255, 255, 255, .92);
  box-shadow: 0 12px 35px rgba(48, 52, 45, .055);
}
.task-board-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 17px 20px 12px;
}
.task-board-head > div {
  display: flex;
  align-items: baseline;
  gap: 9px;
}
.task-board-head h2 {
  margin: 0;
  font-size: 16px;
  letter-spacing: -.01em;
}
.task-board-head span,
.task-board-head p {
  margin: 0;
  color: #999b94;
  font-size: 11px;
}
.task-cards { padding: 0 10px 10px; }
.task-card {
  display: grid;
  grid-template-columns: 90px minmax(0, 1fr) auto;
  align-items: center;
  min-height: 86px;
  border-top: 1px solid #eeede8;
  border-radius: 12px;
  transition: background .18s ease, transform .18s ease;
  content-visibility: auto;
  contain-intrinsic-size: auto 86px;
}
.task-card:hover {
  background: #faf9f5;
  transform: translateY(-1px);
}
.task-card.running { background: #fffbf2; }
.task-card.high { box-shadow: inset 3px 0 #dd7550; }
.task-card.done { opacity: .66; }
.task-card.done .task-title {
  text-decoration: line-through;
  text-decoration-color: #aaa;
}
.timeline-cell {
  align-self: stretch;
  display: grid;
  grid-template-columns: 55px 20px;
  align-items: center;
  justify-content: end;
  position: relative;
}
.timeline-cell::before,
.timeline-cell::after {
  position: absolute;
  right: 9px;
  width: 1px;
  height: 50%;
  background: #dedfd8;
  content: '';
}
.timeline-cell::before { top: 0; }
.timeline-cell::after { bottom: 0; }
.task-card:first-child .timeline-cell::before { top: 50%; height: 0; }
.task-card:last-child .timeline-cell::after { height: 0; }
.timeline-cell time {
  color: #777a73;
  font-size: 11px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
  text-align: right;
}
.timeline-cell time:first-letter { text-transform: uppercase; }
.timeline-dot {
  z-index: 1;
  justify-self: center;
  width: 9px;
  height: 9px;
  border: 2px solid #fff;
  border-radius: 50%;
  background: #aeb0aa;
  box-shadow: 0 0 0 1px #bfc1ba;
}
.task-card.high .timeline-dot {
  background: #d86c46;
  box-shadow: 0 0 0 1px #d86c46, 0 0 0 5px #fff1eb;
}
.task-card.running .timeline-dot {
  background: #d99b3d;
  box-shadow: 0 0 0 1px #d99b3d, 0 0 0 5px #fff0cd;
}
.task-card.done .timeline-dot {
  background: #668873;
  box-shadow: 0 0 0 1px #668873;
}
.task-main {
  display: flex;
  min-width: 0;
  padding: 13px 10px;
  border: 0;
  flex-direction: column;
  align-items: flex-start;
  color: inherit;
  background: transparent;
  cursor: pointer;
  text-align: left;
}
.task-title {
  overflow: hidden;
  max-width: 100%;
  font-size: 14px;
  font-weight: 680;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.task-completed-at {
  margin-top: 3px;
  font-size: 11px;
  color: #4f715d;
  font-weight: 650;
}
.task-meta {
  display: flex;
  min-width: 0;
  margin-top: 7px;
  flex-wrap: wrap;
  gap: 5px 12px;
  color: #85877f;
  font-size: 11px;
}
.task-meta .expected-time {
  color: #b15c3b;
  font-weight: 650;
}
.priority {
  padding: 2px 6px;
  border-radius: 5px;
  font-weight: 650;
}
.priority-高 { color: #bd533b; background: #fff0eb; }
.priority-中 { color: #9a6b26; background: #fff6df; }
.priority-低 { color: #4d7660; background: #eaf4ed; }
.course-binding,
.task-note {
  overflow: hidden;
  max-width: 100%;
  margin-top: 6px;
  color: #6c756b;
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.course-binding::before { content: '↗  '; }
.task-note { color: #9a9b95; }
.task-actions {
  display: grid;
  grid-template-columns: 104px 60px 34px;
  align-items: center;
  justify-items: center;
  gap: 5px;
  box-sizing: border-box;
  width: 220px;
  padding: 0 8px 0 5px;
  justify-self: end;
}
.status-picker {
  width: 104px;
  min-height: 32px;
  padding: 0 28px 0 10px;
  border: 0;
  border-radius: 9px;
  color: #62665f;
  background: #f1f1ed;
  cursor: pointer;
  font: inherit;
  font-size: 12px;
  font-weight: 650;
}
.status-picker :deep(.el-select__wrapper) {
  min-height: 32px;
  border-radius: 9px;
  background: #f1f1ed;
  box-shadow: none;
  font-size: 12px;
  font-weight: 650;
}
.status-picker.status-进行中 { color: #9b671d; background: #fff2d7; }
.status-picker.status-已完成 { color: #4f715d; background: #eaf3ed; }
.task-actions :deep(.el-button) {
  margin-left: 0;
  color: #b45b39;
  font-size: 12px;
  font-weight: 650;
}
.course-button { width: 60px; }
.action-placeholder {
  display: block;
  width: 60px;
  height: 1px;
}
.more-button {
  padding: 7px 8px;
  border: 0;
  border-radius: 8px;
  color: #777a73;
  background: transparent;
  cursor: pointer;
  letter-spacing: 1px;
}
.more-button:hover { background: #ecece7; }
.task-main:focus-visible,
.view-filters button:focus-visible,
.more-button:focus-visible {
  outline: 2px solid #d36b43;
  outline-offset: 2px;
}

/* Task editor */
:global(.task-editor-dialog) {
  display: flex;
  max-height: 90vh;
  max-width: calc(100vw - 32px);
  margin: 5vh auto !important;
  overflow: hidden;
  flex-direction: column;
  border-radius: 20px;
  background: #fbfbf8;
  box-shadow: 0 28px 80px rgba(31, 35, 29, .22);
}
:global(.task-editor-dialog .el-dialog__header) {
  flex: 0 0 auto;
  margin: 0;
  padding: 22px 26px 10px;
  border: 0;
  background: #fbfbf8;
}
:global(.task-editor-dialog .el-dialog__title) {
  color: #232720;
  font-size: 20px;
  font-weight: 720;
  letter-spacing: -.02em;
}
:global(.task-editor-dialog .el-dialog__headerbtn) {
  top: 12px;
  right: 14px;
  width: 40px;
  height: 40px;
  border-radius: 11px;
}
:global(.task-editor-dialog .el-dialog__headerbtn:hover) { background: #f2f2ed; }
:global(.task-editor-dialog .el-dialog__body) {
  min-height: 0;
  overflow-y: auto;
  flex: 1 1 auto;
  padding: 0 26px 22px;
  background: #fbfbf8;
}
.editor-intro {
  margin: 0 -26px 20px;
  padding: 16px 26px;
  border-bottom: 1px solid #ecebe6;
  background: #f5f5f0;
}
.editor-intro span {
  color: #c0613d;
  font-size: 10px;
  font-weight: 750;
  letter-spacing: .14em;
}
.editor-intro p {
  margin: 4px 0 0;
  color: #777a72;
  font-size: 12px;
}
.form-section-heading {
  display: flex;
  align-items: center;
  margin: 0 -26px 20px;
  padding: 15px 26px 12px;
  border-top: 1px solid #ebeae5;
  border-bottom: 1px solid #ebeae5;
  background: #f5f5f1;
}
.form-section-heading:first-child { border-top: 0; }
.form-section-heading > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.form-section-heading strong {
  color: #2c312a;
  font-size: 13px;
}
.form-section-heading span {
  color: #8e9089;
  font-size: 11px;
}
.form-section-heading.compact { margin-top: 4px; }
.task-editor-form :deep(.el-form-item) { margin-bottom: 18px; }
.task-editor-form :deep(.el-form-item__label) {
  height: auto;
  margin-bottom: 7px;
  color: #555a52;
  font-size: 12px;
  font-weight: 680;
  line-height: 1.2;
}
.task-editor-form :deep(.el-input__wrapper),
.task-editor-form :deep(.el-select__wrapper),
.task-editor-form :deep(.el-date-editor.el-input__wrapper),
.task-editor-form :deep(.el-input-number) {
  min-height: 40px;
  border-radius: 10px;
  background: #fff;
  box-shadow: 0 0 0 1px #dfded8 inset;
}
.task-editor-form :deep(.el-input__wrapper.is-focus),
.task-editor-form :deep(.el-select__wrapper.is-focused) {
  box-shadow: 0 0 0 1px #c66542 inset, 0 0 0 3px rgba(198, 101, 66, .1);
}
.task-editor-form :deep(.el-textarea__inner) {
  min-height: 82px !important;
  padding: 11px 13px;
  border-radius: 10px;
  box-shadow: 0 0 0 1px #dfded8 inset;
  resize: vertical;
}
.task-type-switch {
  display: grid;
  width: 100%;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.task-type-switch :deep(.el-radio) {
  box-sizing: border-box;
  width: 100%;
  height: auto;
  min-height: 54px;
  margin: 0;
  padding: 10px 13px;
  border: 1px solid #dfded8;
  border-radius: 11px;
  align-items: flex-start;
  background: #fff;
  white-space: normal;
}
.task-type-switch :deep(.el-radio.is-checked) {
  border-color: #ce704d;
  background: #fff5f0;
  box-shadow: 0 0 0 2px rgba(206, 112, 77, .08);
}
.task-type-switch :deep(.el-radio__input) { margin-top: 2px; }
.task-type-switch :deep(.el-radio__label) {
  padding-left: 7px;
  color: #555a52;
  line-height: 1.45;
}
.type-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.type-option strong {
  color: #333830;
  font-size: 13px;
}
.type-option small {
  color: #8b8e86;
  font-size: 11px;
  font-weight: 400;
}
.task-editor-form :deep(.el-divider) {
  margin: 8px 0 22px;
  border-color: #e6e4de;
}
.task-editor-form :deep(.el-divider__text) {
  padding: 0 10px 0 0;
  color: #333830;
  background: #fbfbf8;
  font-size: 12px;
  font-weight: 700;
}
:global(.task-editor-dialog .el-dialog__footer) {
  flex: 0 0 auto;
  padding: 10px 26px 18px;
  border: 0;
  background: #fbfbf8;
}
.editor-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.editor-footer > span {
  color: #999b94;
  font-size: 11px;
}
.editor-footer > div { display: flex; gap: 8px; }
.editor-footer :deep(.el-button) {
  min-width: 84px;
  height: 38px;
  margin: 0;
  border-radius: 10px;
}
.editor-footer :deep(.el-button--primary) {
  border-color: #252a24;
  background: #252a24;
}

@media (max-width: 760px) {
  .task-page { padding: 16px 12px 88px; }
  .task-hero { align-items: flex-start; flex-direction: column; padding: 12px 0; }
  .hero-actions { width: 100%; flex-wrap: wrap; }
  .hero-actions :deep(.el-button) { flex: 1; margin-left: 0; }
  .planner-toolbar { align-items: stretch; flex-direction: column; }
  .date-nav { justify-content: space-between; flex-wrap: wrap; }
  .summary-grid { grid-template-columns: 1fr 1fr; }
  .summary-progress { grid-column: 1 / -1; }
  .view-filters { overflow-x: auto; padding-bottom: 2px; }
  .view-filters button { flex: 0 0 auto; }
  .task-board-head p { display: none; }
  .task-card { grid-template-columns: 74px minmax(0, 1fr); }
  .timeline-cell { grid-template-columns: 43px 20px; }
  .task-actions {
    grid-column: 2;
    grid-template-columns: 96px 60px 34px;
    width: 200px;
    padding: 0 8px 12px 10px;
    justify-content: start;
  }
  .task-actions .course-button { display: inline-flex; }
  .task-table-head { display: none; }
  .task-item { align-items: flex-start; padding: 10px; }
  .task-right { flex-direction: column; }
  .task-content { flex-wrap: wrap; }
  :deep(.el-dialog) { width: calc(100vw - 24px) !important; }
  :deep(.el-col-8), :deep(.el-col-12) { max-width: 100%; flex: 0 0 100%; }
  .task-type-switch { grid-template-columns: 1fr; }
  .editor-footer > span { display: none; }
  .editor-footer { justify-content: flex-end; }
}

@media (max-width: 480px) {
  .agent-action { display: none; }
  .summary-grid { grid-template-columns: 1fr; }
  .summary-progress { grid-column: auto; }
  .summary-card { min-height: 78px; }
  .date-nav :deep(.date-picker) { width: 132px; }
  .status-picker { width: 96px; }
}
</style>
