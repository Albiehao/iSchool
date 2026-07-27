<template>
  <div class="admin-scan-tasks page-container">
    <div class="page-header">
      <h1 class="page-title">任务中心</h1>
      <div class="toolbar">
        <el-select v-model="filterType" size="small" style="width:130px" @change="loadTasks">
          <el-option label="全部任务" value="" />
          <el-option label="扫描任务" value="scan" />
          <el-option label="雪碧图" value="sprite" />
        </el-select>
        <el-button type="primary" :loading="submitting" @click="submitScan">全量扫描</el-button>
        <el-button :icon="Refresh" @click="loadTasks">刷新</el-button>
      </div>
    </div>

    <div class="task-list" v-loading="loading">
      <div v-if="tasks.length === 0" class="empty-state">暂无任务</div>

      <div v-for="task in tasks" :key="task.id" class="task-card" :class="'task-' + task.status">
        <div class="task-header">
          <div class="task-status-area">
            <span class="status-dot" :class="'dot-' + task.status" />
            <span class="status-label">{{ statusLabel(task.status) }}</span>
            <el-tag v-if="task.task_type === 'sprite'" type="success" size="small">雪碧图</el-tag>
            <el-tag v-else-if="task.scan_type === 'full'" type="warning" size="small">全量扫描</el-tag>
            <el-tag v-else-if="task.scan_type === 'course_group'" type="primary" size="small">{{ task.target_name || '课程组' }}</el-tag>
            <el-tag v-else-if="task.task_type === 'scan'" size="small">扫描</el-tag>
          </div>
          <div class="task-time">{{ formatTime(task.created_at) }}</div>
          <el-button size="small" text type="danger" :icon="Delete" @click="handleDelete(task.id)" />
        </div>

        <!-- 进度条 -->
        <div class="task-progress" v-if="task.status === 'running' || task.status === 'pending'">
          <div class="phase-indicator">
            <span class="phase-dot" :class="'phase-' + (task.scan_phase || 'discovery')" />
            <span class="phase-label">{{ task.task_type === 'sprite' ? '生成中' : phaseLabel(task.scan_phase) }}</span>
            <span class="phase-sub">{{ task.message }}</span>
          </div>
          <el-progress :percentage="task.progress" :stroke-width="8" :status="task.status === 'running' ? '' : 'warning'" :text-inside="true" />
          <div class="progress-message">{{ task.message }}</div>
        </div>

        <!-- 完成 -->
        <div class="task-result" v-if="task.status === 'completed'">
          <div v-if="task.task_type === 'sprite'" class="result-sprite">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="#17a34a" stroke-width="1.5"/><path d="M8 12l3 3 5-5" stroke="#17a34a" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
            <span class="result-msg">{{ task.message }}</span>
          </div>
          <div v-else class="stat-grid">
            <div class="stat-item"><span class="stat-value stat-new">{{ task.new_added }}</span><span class="stat-label">新增</span></div>
            <div class="stat-item"><span class="stat-value stat-update">{{ task.updated }}</span><span class="stat-label">更新</span></div>
            <div class="stat-item"><span class="stat-value stat-delete">{{ task.deleted }}</span><span class="stat-label">删除</span></div>
            <div class="stat-item"><span class="stat-value">{{ task.scanned_files }}</span><span class="stat-label">扫描</span></div>
          </div>
          <div class="task-result-msg">{{ task.message }}</div>
        </div>

        <!-- 失败 -->
        <div class="task-failed" v-if="task.status === 'failed'">
          <el-alert :title="task.message" type="error" show-icon :closable="false" />
        </div>

        <div v-if="task.errors && task.errors.length > 0" class="task-errors">
          <el-collapse>
            <el-collapse-item name="errors">
              <template #title><span class="error-title">错误详情（{{ task.errors.length }} 条）</span></template>
              <div v-for="(err, i) in task.errors" :key="i" class="error-line">{{ err }}</div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { Refresh, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/index'

interface TaskItem {
  id: string
  status: string
  progress: number
  message: string
  task_type: string
  scan_type: string
  target_id: string | null
  target_name: string | null
  folder_path: string | null
  total_files: number
  scanned_files: number
  new_added: number
  updated: number
  deleted: number
  errors: string[]
  scan_phase: string
  thread_progress: any[]
  task_params: any
  created_at: string | null
  started_at: string | null
  completed_at: string | null
}

const tasks = ref<TaskItem[]>([])
const loading = ref(false)
const submitting = ref(false)
const filterType = ref('')
let pollTimer: ReturnType<typeof setInterval> | null = null

async function loadTasks() {
  loading.value = true
  try {
    const res: any = await api.get('/scan-tasks')
    const data = res?.data || {}
    let items = (data.items || []) as TaskItem[]
    if (filterType.value) {
      items = items.filter(t => t.task_type === filterType.value)
    }
    tasks.value = items
  } catch {
    // ignore
  } finally {
    loading.value = false
  }
}

async function submitScan() {
  submitting.value = true
  try {
    await api.post('/scan-tasks', { task_type: 'scan', scan_type: 'full' })
    ElMessage.success('全量扫描任务已提交')
    await loadTasks()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '提交失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id: string) {
  try { await ElMessageBox.confirm('确定删除此任务记录？', '确认', { type: 'warning' }) } catch { return }
  try {
    await api.delete(`/scan-tasks/${id}`)
    ElMessage.success('已删除')
    await loadTasks()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '删除失败')
  }
}

function statusLabel(status: string) {
  switch (status) {
    case 'pending': return '等待中'
    case 'running': return '运行中'
    case 'completed': return '已完成'
    case 'failed': return '失败'
    default: return status
  }
}

function phaseLabel(phase: string) {
  switch (phase) {
    case 'discovery': return '发现章节'
    case 'media': return '媒体处理'
    case 'done': return '完成'
    default: return phase || '处理中'
  }
}

function formatTime(iso: string | null) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function startPolling() {
  pollTimer = setInterval(() => {
    const hasRunning = tasks.value.some(t => t.status === 'running' || t.status === 'pending')
    if (hasRunning) loadTasks()
  }, 2000)
}

onMounted(() => { loadTasks(); startPolling() })
onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
.toolbar { display: flex; gap: 8px; }
.empty-state { text-align: center; padding: 60px 0; color: $text-placeholder; font-size: 15px; }
.task-list { display: flex; flex-direction: column; gap: 12px; }

.task-card {
  background: #fff; border-radius: $border-radius-lg; padding: 16px 20px;
  border: 1px solid rgba(0,0,0,0.06); transition: box-shadow 0.2s;
  &:hover { box-shadow: $shadow-float; }
}

.task-header { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.task-status-area { display: flex; align-items: center; gap: 6px; }

.status-dot {
  width: 8px; height: 8px; border-radius: 50%; display: inline-block;
  &.dot-pending { background: $warning-color; }
  &.dot-running { background: $primary-color; animation: pulse 1.2s infinite; }
  &.dot-completed { background: $success-color; }
  &.dot-failed { background: $danger-color; }
}
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

.status-label { font-weight: 600; font-size: 14px; }
.task-time { color: $text-secondary; font-size: 12px; margin-left: auto; }

.task-progress { margin: 8px 0; }
.phase-indicator { display: flex; align-items: center; gap: 6px; margin-bottom: 10px; padding: 8px 12px; background: #f5f7fa; border-radius: 8px; font-size: 13px; }
.phase-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
  &.phase-discovery { background: #409eff; animation: pulse 1.5s infinite; }
  &.phase-media { background: #67c23a; animation: pulse 1s infinite; }
  &.phase-done { background: #909399; }
}
.phase-label { font-weight: 600; color: $text-primary; }
.phase-sub { color: $text-secondary; font-size: 12px; margin-left: 2px; }
.progress-message { font-size: 13px; color: $text-regular; margin-top: 6px; }

.task-result { margin-top: 8px; }
.result-sprite { display: flex; align-items: center; gap: 8px; justify-content: center; padding: 8px 0; }
.result-msg { font-size: 14px; color: $text-regular; }

.stat-grid { display: flex; gap: 24px; justify-content: center; }
.stat-item { text-align: center; }
.stat-value { display: block; font-size: 22px; font-weight: 700; color: $text-primary; font-variant-numeric: tabular-nums;
  &.stat-new { color: $success-color; } &.stat-update { color: $primary-color; } &.stat-delete { color: $danger-color; }
}
.stat-label { display: block; font-size: 11px; color: $text-secondary; margin-top: 2px; }
.task-result-msg { text-align: center; font-size: 13px; color: $text-secondary; margin-top: 8px; }

.task-failed { margin-top: 8px; }
.task-errors { margin-top: 8px; }
.error-line { font-size: 12px; color: $danger-color; font-family: monospace; padding: 2px 0; border-bottom: 1px solid rgba(0,0,0,0.04); }
</style>
