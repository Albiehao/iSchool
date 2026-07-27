<template>
  <div class="admin-logs page-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>系统日志</span>
          <div class="card-actions">
            <el-select v-model="filterLevel" placeholder="日志级别" clearable size="small" style="width:120px;margin-right:8px" @change="loadLogs(1)">
              <el-option v-for="l in filters.levels" :key="l" :label="l" :value="l" />
            </el-select>
            <el-select v-model="filterCategory" placeholder="日志分类" clearable size="small" style="width:140px;margin-right:8px" @change="loadLogs(1)">
              <el-option v-for="c in filters.categories" :key="c" :label="c" :value="c" />
            </el-select>
            <el-button size="small" :icon="Refresh" @click="loadLogs()">刷新</el-button>
            <el-button size="small" type="danger" :icon="Delete" :loading="clearing" @click="handleClear">清理</el-button>
          </div>
        </div>
      </template>
      <el-table :data="logs" v-loading="loading" stripe size="small" style="width:100%">
        <el-table-column label="级别" width="80">
          <template #default="{ row }">
            <el-tag :type="tagType(row.level)" size="small">{{ row.level }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="message" label="消息" min-width="300" show-overflow-tooltip />
        <el-table-column prop="user_id" label="用户" width="220" show-overflow-tooltip />
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrap" v-if="total > 0">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next, total"
          small
          @current-change="loadLogs"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Refresh, Delete } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { getLogs, getLogFilters, clearLogs, type LogItem, type LogFilters } from '@/api/logs'

const logs = ref<LogItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(50)
const loading = ref(false)
const clearing = ref(false)
const filterLevel = ref<string | undefined>()
const filterCategory = ref<string | undefined>()
const filters = ref<LogFilters>({ categories: [], levels: [] })

function tagType(level: string) {
  switch (level) {
    case 'ERROR': return 'danger'
    case 'WARNING': return 'warning'
    case 'INFO': return 'info'
    default: return ''
  }
}

function formatTime(iso: string) {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

async function loadLogs(p?: number) {
  if (p) page.value = p
  loading.value = true
  try {
    const result = await getLogs(page.value, pageSize.value, filterLevel.value, filterCategory.value)
    logs.value = result.items
    total.value = result.total
  } catch {
    ElMessage.error('加载日志失败')
  } finally {
    loading.value = false
  }
}

async function loadFilters() {
  try {
    filters.value = await getLogFilters()
  } catch {}
}

async function handleClear() {
  try {
    await ElMessageBox.confirm('将清理 30 天前的日志，确定吗？', '确认清理', { type: 'warning' })
  } catch { return }
  clearing.value = true
  try {
    await clearLogs(30)
    ElMessage.success('清理完成')
    loadLogs(1)
  } catch {
    ElMessage.error('清理失败')
  } finally {
    clearing.value = false
  }
}

onMounted(() => {
  loadFilters()
  loadLogs()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}
.card-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>
