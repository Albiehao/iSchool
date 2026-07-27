<template>
  <div class="admin-courses page-container">
    <div class="page-header">
      <h1 class="page-title">课程管理</h1>
      <div class="header-actions">
        <el-button type="primary" @click="showCreateDialog = true">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>创建课程
        </el-button>
        <el-button :loading="scanAllLoading" @click="handleScanAll">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M1.5 7h11M4.5 3H3v2M9.5 3H11v2M4.5 11H3V9M9.5 11H11V9" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><circle cx="7" cy="7" r="2" stroke="currentColor" stroke-width="1.2"/></svg>扫描所有
        </el-button>
      </div>
    </div>

    <div class="admin-card">
      <div class="table-toolbar">
        <el-input v-model="searchKeyword" placeholder="搜索课程名称..." clearable style="width:320px" @input="handleSearch">
          <template #prefix>
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><circle cx="6" cy="6" r="4" stroke="currentColor" stroke-width="1.3"/><path d="M9.5 9.5L13 13" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>
          </template>
        </el-input>
        <div class="view-toggle">
          <el-button-group>
            <el-button :type="viewMode === 'table' ? 'primary' : 'default'" size="small" @click="viewMode = 'table'">
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="2" y="2" width="10" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/><rect x="2" y="8" width="10" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/></svg>
              列表
            </el-button>
            <el-button :type="viewMode === 'card' ? 'primary' : 'default'" size="small" @click="viewMode = 'card'">
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="2" y="2" width="4" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/><rect x="8" y="2" width="4" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/><rect x="2" y="8" width="4" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/><rect x="8" y="8" width="4" height="4" rx="1" stroke="currentColor" stroke-width="1.2"/></svg>
              卡片
            </el-button>
          </el-button-group>
        </div>
      </div>
      <el-table v-if="viewMode === 'table'" :data="courses" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="name" label="课程名称" min-width="180" />
        <el-table-column prop="subject" label="科目" width="100">
          <template #default="{ row }"><span>{{ row.subject?.name || '-' }}</span></template>
        </el-table-column>
        <el-table-column prop="category" label="分类" width="100">
          <template #default="{ row }"><span>{{ row.category?.name || '-' }}</span></template>
        </el-table-column>
        <el-table-column prop="chapter_count" label="课时" width="60" align="center" />
        <el-table-column prop="uploader_name" label="上传人" width="100">
          <template #default="{ row }"><span>{{ row.uploader_name || '-' }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text @click="editCourse(row)">编辑</el-button>
            <el-tag v-if="!row.course_group_id" size="small" type="info" style="margin:0 8px">未分组</el-tag>
            <el-button v-else size="small" text @click="refreshCourse(row)" :loading="refreshingId === row.id">扫描</el-button>
            <el-popconfirm title="确定删除此课程？" @confirm="handleDelete(row)">
              <template #reference><el-button size="small" text type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="viewMode === 'card'" v-loading="loading" class="course-card-grid">
        <el-empty v-if="courses.length === 0 && !loading" description="暂无课程" />
        <div v-for="course in courses" :key="course.id" class="course-card-item" @click="editCourse(course)">
          <div class="card-cover">
            <img v-if="course.cover_image || course.thumbnail_path" :src="course.cover_image || course.thumbnail_path || undefined" :alt="course.name" />
            <svg v-else width="28" height="28" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="10" stroke="currentColor" stroke-width="1.5" opacity="0.4"/><path d="M12 10v8l6-4-6-4z" fill="currentColor" opacity="0.4"/></svg>
          </div>
          <div class="card-body">
            <h4 class="card-name">{{ course.name }}</h4>
            <div class="card-meta">
              <span>{{ course.subject?.name || '-' }}</span>
              <span>{{ course.chapter_count ?? 0 }} 课时</span>
            </div>
            <div class="card-actions">
              <el-button size="small" text type="primary" @click.stop="editCourse(course)">编辑</el-button>
              <el-tag v-if="!course.course_group_id" size="small" type="info">未分组</el-tag>
              <el-button v-else size="small" text @click.stop="refreshCourse(course)" :loading="refreshingId === course.id">扫描</el-button>
              <el-popconfirm title="确定删除此课程？" @confirm="handleDelete(course)">
                <template #reference><el-button size="small" text type="danger" @click.stop>删除</el-button></template>
              </el-popconfirm>
            </div>
          </div>
        </div>
      </div>

      <div v-if="total > 0" class="pagination">
        <el-pagination v-model:current-page="currentPage" :page-size="pageSize" :total="total" layout="prev, pager, next" background @current-change="loadCourses" />
      </div>
    </div>

    <el-dialog v-model="showCreateDialog" title="创建课程" width="500px">
      <el-form :model="createForm" label-width="100px" size="small">
        <el-form-item label="课程名称" required>
          <el-input v-model="createForm.name" placeholder="请输入课程名称" />
        </el-form-item>
        <el-form-item label="课程分类">
          <el-select v-model="createForm.category_id" placeholder="选择分类" clearable style="width:100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="科目">
          <el-select v-model="createForm.subject_id" placeholder="选择科目" clearable style="width:100%">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getCourses, scanCourses, createCourse, deleteCourse } from '@/api/courses'
import { getSubjects } from '@/api/subjects'
import { getCategories } from '@/api/categories'
import { refreshCourseGroupStats, scanCourseGroup } from '@/api/courseGroups'
import type { Course, Subject, Category } from '@/types'

const router = useRouter()
const loading = ref(false)
const courses = ref<Course[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = 20
const searchKeyword = ref('')
const scanAllLoading = ref(false)
const refreshingId = ref<string | null>(null)
const creating = ref(false)

const subjects = ref<Subject[]>([])
const categories = ref<Category[]>([])
const showCreateDialog = ref(false)
const createForm = ref({ name: '', category_id: '' as string | null, subject_id: '' as string | null })
const viewMode = ref<'table' | 'card'>('table')

let searchTimer: ReturnType<typeof setTimeout> | null = null
const handleSearch = () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { currentPage.value = 1; loadCourses() }, 300)
}

const loadCourses = async () => {
  loading.value = true
  try {
    const result = await getCourses({ page: currentPage.value, page_size: pageSize, search: searchKeyword.value || null })
    courses.value = result.items
    total.value = result.total
  } catch {
    ElMessage.error('加载课程列表失败')
  } finally {
    loading.value = false
  }
}

const loadOptions = async () => {
  try {
    subjects.value = await getSubjects()
    categories.value = await getCategories()
  } catch {}
}

const editCourse = (course: Course) => {
  router.push(`/admin/course/${course.id}/edit`)
}

const refreshCourse = (course: Course) => {
  if (!course.course_group_id) {
    ElMessage.info('该课程未关联课程组，请在课程组管理中进行扫描')
    return
  }
  refreshingId.value = course.id
  scanCourseGroup(course.course_group_id).then((res: any) => {
    const taskId = res?.task_id
    if (taskId) {
      ElMessage.success('扫描任务已提交，将在后台执行')
      router.push('/admin/scan-tasks')
    } else {
      ElMessage.success('扫描任务已提交')
    }
    loadCourses()
  }).catch((e: any) => {
    ElMessage.error(e?.response?.data?.detail || '提交失败')
  }).finally(() => {
    refreshingId.value = null
  })
}

const handleDelete = async (course: Course) => {
  try {
    await deleteCourse(course.id)
    ElMessage.success('已删除')
    loadCourses()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '删除失败')
  }
}

const handleScanAll = () => {
  scanAllLoading.value = true
  scanCourses().then((res: any) => {
    const taskId = res?.task_id
    if (taskId) {
      ElMessage.success('全量扫描任务已提交，将在后台执行')
      router.push('/admin/scan-tasks')
    } else {
      ElMessage.success('扫描任务已提交')
    }
    loadCourses()
  }).catch((e: any) => {
    ElMessage.error(e?.response?.data?.detail || '提交失败')
  }).finally(() => {
    scanAllLoading.value = false
  })
}

const handleCreate = async () => {
  if (!createForm.value.name) { ElMessage.warning('请输入课程名称'); return }
  creating.value = true
  try {
    await createCourse({
      name: createForm.value.name,
      category_id: createForm.value.category_id || null,
      subject_id: createForm.value.subject_id || null
    })
    ElMessage.success('课程创建成功')
    showCreateDialog.value = false
    createForm.value = { name: '', category_id: null, subject_id: null }
    loadCourses()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '创建失败')
  } finally {
    creating.value = false
  }
}

onMounted(() => { loadCourses(); loadOptions() })
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.header-actions { display: flex; gap: 10px; }
.table-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.pagination { display: flex; justify-content: center; margin-top: 20px; padding-bottom: 16px; }

.course-card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; min-height: 200px; }
.course-card-item { @include glass(0.65, 12px); border-radius: $border-radius-lg; overflow: hidden; cursor: pointer; transition: all $duration-base $ease-spring;
  &:hover { box-shadow: $shadow-float; transform: translateY(-2px); border-color: $border-light; }
  &:active { transform: translateY(0); box-shadow: $shadow-xs; }
}
.card-cover { height: 120px; background: #000; display: flex; align-items: center; justify-content: center; color: rgba(255,255,255,0.7); position: relative; overflow: hidden;
  &::before { content: ''; position: absolute; inset: 0; background: radial-gradient(140% 100% at 0% 0%, rgba(201,100,66,0.2), transparent 55%); }
  img { width: 100%; height: 100%; object-fit: cover; position: absolute; top: 0; left: 0; transition: transform $duration-slow $ease-spring; }
  &:hover img { transform: scale(1.04); }
}
.card-body { padding: 12px 14px 14px;
  .card-name { margin: 0 0 6px; font-size: 13.5px; font-weight: $font-weight-bold; color: $text-primary; letter-spacing: -0.1px; line-height: 1.45; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .card-meta { display: flex; gap: 10px; margin-bottom: 10px;
    span { font-size: 11.5px; color: $text-secondary; }
  }
  .card-actions { display: flex; gap: 4px; }
}
</style>
