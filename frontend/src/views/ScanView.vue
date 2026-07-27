<template>
  <div class="scan-view page-container">
    <div class="page-header"><h1 class="page-title">扫描课程</h1></div>
    <div class="admin-card scan-card">
      <div class="scan-icon">
        <svg width="48" height="48" viewBox="0 0 48 48" fill="none"><path d="M8 24h32M16 10h-4v4M32 10h4v4M16 38h-4v-4M32 38h4v-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="24" cy="24" r="7" stroke="currentColor" stroke-width="2"/></svg>
      </div>
      <p class="scan-desc">提交全量扫描任务，自动扫描所有课程组文件夹</p>
      <el-button type="primary" size="large" :loading="submitting" @click="handleScan" round>
        {{ submitting ? '提交中...' : '开始扫描' }}
      </el-button>
      <div v-if="submitted" class="scan-result">
        <el-result icon="success" title="扫描任务已提交" sub-title="可在扫描任务页面查看进度">
          <template #extra>
            <el-button type="primary" @click="$router.push('/admin/scan-tasks')">查看任务进度</el-button>
          </template>
        </el-result>
      </div>
    </div>
    <div style="text-align: center; margin-top: 24px;"><el-button @click="$router.push('/')">返回首页</el-button></div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/index'

const submitting = ref(false)
const submitted = ref(false)

const handleScan = async () => {
  submitting.value = true
  try {
    const res: any = await api.post('/scan-tasks', { scan_type: 'full' })
    submitted.value = true
    ElMessage.success('全量扫描任务已提交')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '提交失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.scan-card { text-align: center;
  .scan-icon { width: 88px; height: 88px; background: $primary-soft; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: $primary-color; margin: 0 auto 16px; }
  .scan-desc { color: $text-regular; font-size: $font-size-base; margin-bottom: 24px; line-height: 1.6; }
}

.scan-result { margin-top: 28px; padding-top: 24px; border-top: 1px solid $border-glass; }
</style>
