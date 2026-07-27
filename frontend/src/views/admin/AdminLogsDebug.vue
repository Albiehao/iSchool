<template>
  <div class="admin-logs-debug page-container">
    <div class="page-header">
      <h1 class="page-title">实时调试日志</h1>
      <div class="toolbar">
        <el-tag type="info" size="small" effect="plain">
          {{ connected ? '已连接' : '未连接' }}
        </el-tag>
        <el-button size="small" :type="paused ? 'success' : 'warning'" @click="togglePause">
          {{ paused ? '继续' : '暂停' }}
        </el-button>
        <el-button size="small" :icon="Delete" @click="clearLogs">清屏</el-button>
        <el-button size="small" :icon="Refresh" @click="reconnect">重连</el-button>
        <el-select v-model="filterLevel" placeholder="级别过滤" clearable size="small" style="width:110px">
          <el-option label="DEBUG" value="DEBUG" />
          <el-option label="INFO" value="INFO" />
          <el-option label="WARNING" value="WARNING" />
          <el-option label="ERROR" value="ERROR" />
          <el-option label="CRITICAL" value="CRITICAL" />
        </el-select>
        <el-input v-model="searchText" placeholder="搜索关键词" clearable size="small" style="width:160px" />
      </div>
    </div>

    <div class="log-container" ref="logContainer">
      <div v-if="!connected && logs.length === 0" class="log-empty">
        正在连接实时日志流...
      </div>
      <div v-for="(log, i) in displayLogs" :key="i" class="log-line" :class="logClass(log.level)">
        <span class="log-time">{{ log.time }}</span>
        <span class="log-level" :class="'level-' + log.level.toLowerCase()">{{ log.level.padEnd(5) }}</span>
        <span class="log-name">{{ log.name }}</span>
        <span class="log-msg">{{ log.message }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { Refresh, Delete } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const logs = ref<{ time: string; level: string; name: string; message: string }[]>([])
const connected = ref(false)
const paused = ref(false)
const filterLevel = ref('')
const searchText = ref('')
const logContainer = ref<HTMLElement | null>(null)
let eventSource: EventSource | null = null
let autoScroll = true

const displayLogs = computed(() => {
  let items = logs.value
  if (filterLevel.value) {
    const levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    const idx = levels.indexOf(filterLevel.value)
    items = items.filter(l => levels.indexOf(l.level) >= idx)
  }
  if (searchText.value) {
    const q = searchText.value.toLowerCase()
    items = items.filter(l => l.message.toLowerCase().includes(q) || l.name.toLowerCase().includes(q))
  }
  return items
})

function logClass(level: string) {
  return level === 'ERROR' || level === 'CRITICAL' ? 'log-error' :
    level === 'WARNING' ? 'log-warning' :
    level === 'DEBUG' ? 'log-debug' : ''
}

function clearLogs() {
  logs.value = []
}

function togglePause() {
  paused.value = !paused.value
}

function connect() {
  if (eventSource) {
    eventSource.close()
  }

  const token = localStorage.getItem('ischool_access_token')
  const url = `/api/v1/logs/debug/stream?token=${token}`
  eventSource = new EventSource(url)

  eventSource.onopen = () => {
    connected.value = true
  }

  eventSource.onmessage = (event) => {
    if (!event.data) return
    try {
      const data = JSON.parse(event.data)
      if (data.type === 'history') {
        if (Array.isArray(data.logs)) {
          logs.value = data.logs
        }
        nextTick(scrollToBottom)
      } else if (data.type === 'log' && data.entry) {
        if (!paused.value) {
          logs.value.push(data.entry)
          // 限制内存中的日志数
          if (logs.value.length > 2000) {
            logs.value = logs.value.slice(-1000)
          }
          if (autoScroll) {
            nextTick(scrollToBottom)
          }
        }
      }
    } catch { /* ignore parse errors */ }
  }

  eventSource.onerror = () => {
    connected.value = false
    // 自动重连
    setTimeout(() => {
      if (eventSource?.readyState === EventSource.CLOSED) {
        connect()
      }
    }, 3000)
  }
}

function scrollToBottom() {
  if (logContainer.value) {
    logContainer.value.scrollTop = logContainer.value.scrollHeight
  }
}

function reconnect() {
  connect()
}

// 检测用户是否手动滚动
function onScroll() {
  if (!logContainer.value) return
  const el = logContainer.value
  autoScroll = el.scrollHeight - el.scrollTop - el.clientHeight < 50
}

onMounted(() => {
  connect()
  if (logContainer.value) {
    logContainer.value.addEventListener('scroll', onScroll)
  }
})

onUnmounted(() => {
  if (eventSource) {
    eventSource.close()
    eventSource = null
  }
  if (logContainer.value) {
    logContainer.value.removeEventListener('scroll', onScroll)
  }
})
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.log-container {
  background: #1e1e1e;
  color: #d4d4d4;
  font-family: 'Cascadia Code', 'Fira Code', 'JetBrains Mono', 'Consolas', monospace;
  font-size: 13px;
  line-height: 1.6;
  border-radius: 6px;
  padding: 12px;
  height: calc(100vh - 200px);
  overflow-y: auto;
  white-space: nowrap;

  &::-webkit-scrollbar {
    width: 8px;
    height: 8px;
  }
  &::-webkit-scrollbar-thumb {
    background: #555;
    border-radius: 4px;
  }
  &::-webkit-scrollbar-track {
    background: #2a2a2a;
  }
}

.log-empty {
  color: #888;
  text-align: center;
  padding: 40px 0;
}

.log-line {
  display: flex;
  gap: 8px;
  padding: 1px 0;
  border-bottom: 1px solid #2a2a2a;
}

.log-time {
  color: #6a9955;
  flex-shrink: 0;
}

.log-level {
  flex-shrink: 0;
  font-weight: bold;
}

.level-debug { color: #569cd6; }
.level-info { color: #4ec9b0; }
.level-warning { color: #dcdcaa; }
.level-error { color: #f44747; }
.level-critical { color: #ff0000; }

.log-name {
  color: #9cdcfe;
  flex-shrink: 0;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.log-msg {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}

.log-error { background: rgba(244, 71, 71, 0.08); }
.log-warning { background: rgba(220, 220, 170, 0.06); }
.log-debug { background: rgba(86, 156, 214, 0.04); }
</style>
