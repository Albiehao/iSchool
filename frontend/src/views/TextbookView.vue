<template>
  <div class="page-container">
    <div class="page-header">
      <h1 class="page-title">参考教材</h1>
      <el-button type="primary" @click="openCreate">+ 添加教材</el-button>
    </div>

    <el-table :data="items" stripe style="width:100%" v-loading="loading">
      <el-table-column prop="book_name" label="书名" min-width="200" />
      <el-table-column prop="teacher" label="授课老师" width="150" />
      <el-table-column prop="subject_name" label="学科" width="120" />
      <el-table-column prop="note" label="备注" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑教材' : '添加教材'" width="500px">
      <el-form ref="formRef" :model="form" label-width="100px">
        <el-form-item label="书名" required>
          <el-input v-model="form.book_name" />
        </el-form-item>
        <el-form-item label="授课老师">
          <el-input v-model="form.teacher" />
        </el-form-item>
        <el-form-item label="学科">
          <el-select v-model="form.subject_id" placeholder="选择学科" clearable style="width:100%">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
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
import { fetchTextbooks, createTextbook, updateTextbook, deleteTextbook } from '@/api/study_extras'
import type { TextbookItem } from '@/api/study_extras'
import { getSubjects } from '@/api/subjects'

const loading = ref(false)
const saving = ref(false)
const items = ref<TextbookItem[]>([])
const subjects = ref<{ id: string; name: string }[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref('')
const form = ref<Partial<TextbookItem>>({ book_name: '', teacher: '', subject_id: null, note: '' })

async function load() {
  loading.value = true
  try {
    const [res, subList]: any = await Promise.all([fetchTextbooks(), getSubjects()])
    items.value = res.data || []
    subjects.value = subList || []
  } catch { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

function openCreate() {
  isEdit.value = false; editId.value = ''
  form.value = { book_name: '', teacher: '', subject_id: null, note: '' }
  dialogVisible.value = true
}

function openEdit(row: TextbookItem) {
  isEdit.value = true; editId.value = row.id
  form.value = { ...row }
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.value.book_name) { ElMessage.warning('请填写书名'); return }
  saving.value = true
  try {
    if (isEdit.value) { await updateTextbook(editId.value, form.value); ElMessage.success('已更新') }
    else { await createTextbook(form.value); ElMessage.success('已添加') }
    dialogVisible.value = false; await load()
  } catch { ElMessage.error('操作失败') }
  finally { saving.value = false }
}

async function handleDelete(row: TextbookItem) {
  try {
    await ElMessageBox.confirm('确认删除该教材？', '提示')
    await deleteTextbook(row.id); ElMessage.success('已删除'); await load()
  } catch {}
}

onMounted(load)
</script>

<style scoped lang="scss">
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 20px; font-weight: 700; margin: 0; }
</style>
