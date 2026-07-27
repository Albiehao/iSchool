<template>
  <div class="page-container">
    <div class="page-header">
      <h1 class="page-title">作息表</h1>
      <el-button type="primary" @click="openCreate">+ 添加作息</el-button>
    </div>

    <el-table :data="items" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="time_slot" label="时间段" width="150" />
      <el-table-column prop="activity" label="事项" min-width="180" />
      <el-table-column prop="duration_hours" label="时长(小时)" width="110" />
      <el-table-column prop="tag" label="标签" width="120">
        <template #default="{ row }">
          <el-tag v-if="row.tag" size="small">{{ row.tag }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑作息' : '添加作息'" width="480px">
      <el-form ref="formRef" :model="form" label-width="100px">
        <el-form-item label="时间段" required>
          <el-input v-model="form.time_slot" placeholder="如 07:00-07:20" />
        </el-form-item>
        <el-form-item label="事项" required>
          <el-input v-model="form.activity" />
        </el-form-item>
        <el-form-item label="时长(小时)">
          <el-input-number v-model="form.duration_hours" :min="0" :step="0.1" style="width:100%" />
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="form.tag" placeholder="如 习惯/学习/休息" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.note" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" style="width:100%" />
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
import { fetchSchedules, createSchedule, updateSchedule, deleteSchedule } from '@/api/study_extras'
import type { ScheduleItem } from '@/api/study_extras'

const loading = ref(false)
const saving = ref(false)
const items = ref<ScheduleItem[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref('')
const form = ref<Partial<ScheduleItem>>({ time_slot: '', activity: '', duration_hours: 0, tag: '', note: '', sort_order: 0 })

async function load() {
  loading.value = true
  try {
    const res: any = await fetchSchedules()
    items.value = res.data || []
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

function openCreate() {
  isEdit.value = false; editId.value = ''
  form.value = { time_slot: '', activity: '', duration_hours: 0, tag: '', note: '', sort_order: 0 }
  dialogVisible.value = true
}

function openEdit(row: ScheduleItem) {
  isEdit.value = true; editId.value = row.id
  form.value = { ...row }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.value.time_slot || !form.value.activity) {
    ElMessage.warning('请填写时间段和事项'); return
  }
  saving.value = true
  try {
    if (isEdit.value) {
      await updateSchedule(editId.value, form.value)
      ElMessage.success('已更新')
    } else {
      await createSchedule(form.value)
      ElMessage.success('已创建')
    }
    dialogVisible.value = false
    await load()
  } catch { ElMessage.error('操作失败') }
  finally { saving.value = false }
}

async function handleDelete(row: ScheduleItem) {
  try {
    await ElMessageBox.confirm('确认删除该作息条目？', '提示')
    await deleteSchedule(row.id)
    ElMessage.success('已删除')
    await load()
  } catch {}
}

onMounted(load)
</script>

<style scoped lang="scss">
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 700; margin: 0; }
</style>
