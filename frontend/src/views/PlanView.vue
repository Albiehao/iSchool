<template>
  <div class="page-container">
    <div class="page-header">
      <h1 class="page-title">长期规划（甘特图）</h1>
      <el-button type="primary" @click="openCreate">+ 添加规划</el-button>
    </div>

    <el-table :data="items" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="milestone" label="里程碑" min-width="200" />
      <el-table-column prop="subject_name" label="学科" width="120" />
      <el-table-column prop="start_date" label="开始日期" width="120" />
      <el-table-column prop="end_date" label="结束日期" width="120" />
      <el-table-column prop="status" label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="priority" label="优先级" width="100">
        <template #default="{ row }">
          <el-tag :type="priorityType(row.priority)" size="small">{{ row.priority }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="note" label="备注" min-width="140" show-overflow-tooltip />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑规划' : '添加规划'" width="520px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="里程碑" required>
          <el-input v-model="form.milestone" />
        </el-form-item>
        <el-form-item label="学科">
          <el-select v-model="form.subject_id" placeholder="选择学科" clearable style="width:100%">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="form.end_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width:100%">
            <el-option label="未开始" value="未开始" />
            <el-option label="进行中" value="进行中" />
            <el-option label="已完成" value="已完成" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级">
          <el-select v-model="form.priority" style="width:100%">
            <el-option label="高" value="高" />
            <el-option label="中" value="中" />
            <el-option label="低" value="低" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.note" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchPlans, createPlan, updatePlan, deletePlan } from '@/api/study_extras'
import type { PlanItem } from '@/api/study_extras'
import { getSubjects } from '@/api/subjects'

const loading = ref(false)
const saving = ref(false)
const items = ref<PlanItem[]>([])
const subjects = ref<{ id: string; name: string }[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref('')
const form = ref<Partial<PlanItem>>({ milestone: '', subject_id: null, start_date: null, end_date: null, status: '未开始', priority: '中', note: '' })

const statusType = (s: string) => s === '已完成' ? 'success' : s === '进行中' ? 'primary' : 'info'
const priorityType = (p: string) => p === '高' ? 'danger' : p === '中' ? 'warning' : 'info'

async function load() {
  loading.value = true
  try {
    const [res, subList]: any = await Promise.all([fetchPlans(), getSubjects()])
    items.value = res.data || []
    subjects.value = subList || []
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

function openCreate() {
  isEdit.value = false; editId.value = ''
  form.value = { milestone: '', subject_id: null, start_date: null, end_date: null, status: '未开始', priority: '中', note: '' }
  dialogVisible.value = true
}

function openEdit(row: PlanItem) {
  isEdit.value = true; editId.value = row.id
  form.value = { ...row }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.value.milestone) { ElMessage.warning('请填写里程碑名称'); return }
  saving.value = true
  try {
    if (isEdit.value) { await updatePlan(editId.value, form.value); ElMessage.success('已更新') }
    else { await createPlan(form.value); ElMessage.success('已创建') }
    dialogVisible.value = false; await load()
  } catch { ElMessage.error('操作失败') }
  finally { saving.value = false }
}

async function handleDelete(row: PlanItem) {
  try {
    await ElMessageBox.confirm('确认删除该规划？', '提示')
    await deletePlan(row.id); ElMessage.success('已删除'); await load()
  } catch {}
}

onMounted(load)
</script>

<style scoped lang="scss">
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 700; margin: 0; }
</style>
