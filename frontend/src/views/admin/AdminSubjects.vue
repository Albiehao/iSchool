<template>
  <div class="admin-subjects page-container">
    <div class="page-header"><h1 class="page-title">科目管理</h1></div>
    <div class="admin-card">
      <div class="table-toolbar">
        <el-button size="small" type="primary" @click="showDialog = true; editItem = null">+ 添加科目</el-button>
      </div>
      <el-table :data="items" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="科目名称" />
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="80" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" text @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference><el-button size="small" text type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <el-dialog v-model="showDialog" :title="editItem ? '编辑科目' : '添加科目'" width="420px">
      <el-form :model="form" label-width="80px" size="small">
        <el-form-item label="名称" required><el-input v-model="form.name" placeholder="如 英语" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSubjects, createSubject, updateSubject, deleteSubject } from '@/api/subjects'
import type { Subject } from '@/types'

const loading = ref(false)
const saving = ref(false)
const items = ref<Subject[]>([])
const showDialog = ref(false)
const editItem = ref<Subject | null>(null)
const form = ref({ name: '', description: '', sort_order: 0 })

async function load() {
  loading.value = true
  try { items.value = await getSubjects() } catch {} finally { loading.value = false }
}

function handleEdit(row: Subject) {
  editItem.value = row
  form.value = { name: row.name, description: row.description || '', sort_order: row.sort_order }
  showDialog.value = true
}

async function handleSave() {
  if (!form.value.name) { ElMessage.warning('请填写名称'); return }
  saving.value = true
  try {
    if (editItem.value) {
      await updateSubject(editItem.value.id, form.value)
      ElMessage.success('已更新')
    } else {
      await createSubject(form.value)
      ElMessage.success('已创建')
    }
    showDialog.value = false; form.value = { name: '', description: '', sort_order: 0 }; editItem.value = null
    load()
  } catch (e: any) { ElMessage.error(e?.response?.data?.detail || '操作失败') }
  finally { saving.value = false }
}

async function handleDelete(id: string) {
  try { await deleteSubject(id); ElMessage.success('已删除'); load() }
  catch (e: any) { ElMessage.error(e?.response?.data?.detail || '删除失败') }
}

onMounted(load)
</script>

<style scoped lang="scss">
.table-toolbar { margin-bottom: 12px; }
</style>
