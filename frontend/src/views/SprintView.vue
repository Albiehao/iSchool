<template>
  <div class="page-container">
    <div class="page-header">
      <h1 class="page-title">考前冲刺</h1>
      <el-button type="primary" @click="openCreate">+ 添加冲刺项</el-button>
    </div>

    <el-table :data="items" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="content" label="冲刺内容" min-width="300" />
      <el-table-column prop="sort_order" label="排序" width="80" />
      <el-table-column prop="note" label="备注" min-width="180" show-overflow-tooltip />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑冲刺项' : '添加冲刺项'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="冲刺内容" required>
          <el-input v-model="form.content" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" style="width:100%" />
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
import { fetchSprints, createSprint, updateSprint, deleteSprint } from '@/api/study_extras'
import type { SprintItem } from '@/api/study_extras'

const loading = ref(false)
const saving = ref(false)
const items = ref<SprintItem[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref('')
const form = ref<Partial<SprintItem>>({ content: '', note: '', sort_order: 0 })

async function load() {
  loading.value = true
  try {
    const res: any = await fetchSprints()
    items.value = res.data || []
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

function openCreate() {
  isEdit.value = false; editId.value = ''
  form.value = { content: '', note: '', sort_order: 0 }
  dialogVisible.value = true
}

function openEdit(row: SprintItem) {
  isEdit.value = true; editId.value = row.id
  form.value = { ...row }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.value.content) { ElMessage.warning('请填写冲刺内容'); return }
  saving.value = true
  try {
    if (isEdit.value) { await updateSprint(editId.value, form.value); ElMessage.success('已更新') }
    else { await createSprint(form.value); ElMessage.success('已创建') }
    dialogVisible.value = false; await load()
  } catch { ElMessage.error('操作失败') }
  finally { saving.value = false }
}

async function handleDelete(row: SprintItem) {
  try {
    await ElMessageBox.confirm('确认删除该冲刺项？', '提示')
    await deleteSprint(row.id); ElMessage.success('已删除'); await load()
  } catch {}
}

onMounted(load)
</script>

<style scoped lang="scss">
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 700; margin: 0; }
</style>
