<template>
  <div class="course-selection page-container" v-loading="loading">
    <div class="page-header">
      <h1 class="page-title">选课中心</h1>
      <p class="page-desc">浏览可选课程和课程组，选课后即可开始学习</p>
    </div>

    <!-- ─── 轮播图：展示前3个课程组 ─── -->
    <section v-if="groups.length > 0" class="carousel-section">
      <el-carousel :interval="5000" height="320px" indicator-position="outside">
        <el-carousel-item v-for="group in featuredGroups" :key="group.id">
          <div class="carousel-card" @click="goToGroup(group.id)">
            <div v-if="group.cover_image" class="carousel-bg" :style="{ backgroundImage: `url(${group.cover_image})` }" />
            <div class="carousel-overlay">
              <div class="carousel-content">
                <h2 class="carousel-title">{{ group.name }}</h2>
                <p class="carousel-desc">{{ group.course_count }} 门课程</p>
                <p v-if="group.courses[0]?.description" class="carousel-sub">{{ group.courses[0].description }}</p>
                <el-tag v-if="group.is_enrolled" type="success" size="small" effect="dark">已选课</el-tag>
                <el-tag v-else type="primary" size="small" effect="dark">可选课</el-tag>
              </div>
            </div>
          </div>
        </el-carousel-item>
      </el-carousel>
    </section>

    <!-- ─── 课程组（文件夹样式，露出视频封面） ─── -->
    <section class="section-block">
      <div class="section-header">
        <h2 class="section-title">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" style="margin-right:6px"><path d="M2 4.5C2 3.67 2.67 3 3.5 3h4.59c.4 0 .78.16 1.06.44l1.41 1.41c.14.14.33.22.53.22H16.5c.83 0 1.5.67 1.5 1.5v8c0 .83-.67 1.5-1.5 1.5h-13A1.5 1.5 0 012 14.5v-10z" stroke="currentColor" stroke-width="1.3" fill="rgba(201,100,66,0.08)"/></svg>
          课程组
        </h2>
        <span class="section-count">{{ groups.length }} 个课程组</span>
        <el-button type="primary" size="small" @click="showCreateGroupDialog = true">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" style="margin-right:4px"><path d="M7 2v10M2 7h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>创建课程组
        </el-button>
      </div>

      <template v-if="groups.length > 0">
        <div class="folder-grid">
          <article
            v-for="group in groups"
            :key="group.id"
            class="folder-card"
            @click="goToGroup(group.id)"
          >
            <!-- 文件夹标签 -->
            <div class="folder-tab">
              <div class="folder-tab-inner">
                <svg width="14" height="14" viewBox="0 0 20 20" fill="none" style="margin-right:5px;flex-shrink:0"><path d="M2 4.5C2 3.67 2.67 3 3.5 3h4.59c.4 0 .78.16 1.06.44l1.41 1.41c.14.14.33.22.53.22H16.5c.83 0 1.5.67 1.5 1.5v8c0 .83-.67 1.5-1.5 1.5h-13A1.5 1.5 0 012 14.5v-10z" stroke="currentColor" stroke-width="1.3" fill="none"/></svg>
                {{ group.name }}
              </div>
              <div v-if="group.is_enrolled" class="folder-enrolled-tag">已选</div>
            </div>

            <!-- 文件夹主体：露出课程封面 -->
            <div class="folder-body">
              <div class="folder-covers">
                <template v-if="group.courses && group.courses.length > 0">
                  <div
                    v-for="(course, idx) in group.courses.slice(0, 4)"
                    :key="course.id"
                    class="folder-cover-item"
                    :class="{ 'is-overflow': idx > 1 }"
                  >
                    <img
                      v-if="course.cover_image"
                      :src="course.cover_image"
                      :alt="course.name"
                      class="folder-cover-img"
                    />
                    <div v-else class="folder-cover-placeholder">
                      <svg width="20" height="20" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="10" stroke="currentColor" stroke-width="1.2" opacity="0.4"/><path d="M11 10v8l6-4-6-4z" fill="currentColor" opacity="0.4"/></svg>
                    </div>
                  </div>
                  <div v-if="group.courses.length > 4" class="folder-cover-more">
                    +{{ group.courses.length - 4 }}
                  </div>
                </template>
                <div v-else class="folder-empty">暂无课程</div>
              </div>
            </div>

            <!-- 底部操作 -->
            <div class="folder-footer">
              <span class="folder-count">{{ group.course_count }} 门课</span>
              <div class="folder-actions">
                <el-button
                  v-if="group.is_enrolled"
                  type="warning"
                  plain
                  size="small"
                  class="action-btn"
                  :loading="unenrollingId === group.id"
                  @click.stop="handleUnenroll(group)"
                >退选</el-button>
                <el-button
                  v-else
                  type="primary"
                  size="small"
                  class="action-btn"
                  :loading="enrollingId === group.id"
                  @click.stop="handleEnroll(group)"
                >选课</el-button>
              </div>
            </div>
            <!-- 我创建的课程组：管理/删除 -->
            <div v-if="group.uploader_id && group.uploader_id === currentUserId" class="folder-owner-actions">
              <el-button size="small" text type="primary" @click.stop="goToGroup(group.id)">管理</el-button>
              <el-button size="small" text type="danger" @click.stop="handleDeleteGroup(group)">删除</el-button>
            </div>
          </article>
        </div>
      </template>
      <el-empty v-else-if="!loading" description="暂无可选课程组" />
    </section>

    <!-- ─── 单独课程 ─── -->
    <section class="section-block">
      <div class="section-header">
        <h2 class="section-title">
          <svg width="18" height="18" viewBox="0 0 28 28" fill="none" style="margin-right:6px"><circle cx="14" cy="14" r="10" stroke="currentColor" stroke-width="1.5" opacity="0.5"/><path d="M11 10v8l6-4-6-4z" fill="currentColor" opacity="0.5"/></svg>
          单独课程
        </h2>
        <span class="section-count">{{ standaloneCourses.length }} 门课程</span>
      </div>

      <template v-if="standaloneCourses.length > 0">
        <div class="group-grid">
          <article
            v-for="course in standaloneCourses"
            :key="course.id"
            class="group-card"
            @click="goToCourse(course.id)"
          >
            <div class="group-cover">
              <img v-if="course.cover_image" :src="course.cover_image" :alt="course.name" class="group-cover-img" />
              <div v-else class="group-cover-placeholder">
                <svg width="28" height="28" viewBox="0 0 28 28" fill="none"><circle cx="14" cy="14" r="10" stroke="currentColor" stroke-width="1.5" opacity="0.5"/><path d="M11 10v8l6-4-6-4z" fill="currentColor" opacity="0.5"/></svg>
              </div>
              <div class="group-course-badge">{{ course.chapter_count }} 课时</div>
              <div v-if="course.is_enrolled" class="group-enrolled-badge">
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 6l2.5 2.5L9.5 3" stroke="#fff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </div>
            </div>
            <div class="group-body">
              <h3 class="group-card-name">{{ course.name }}</h3>
              <p v-if="course.description" class="group-card-desc">{{ course.description }}</p>
            </div>
            <div class="group-action">
              <el-button
                v-if="course.is_enrolled"
                type="warning"
                plain
                size="small"
                class="action-btn"
                :loading="unenrollingCourseId === course.id"
                @click.stop="handleUnenrollCourse(course)"
              >退选</el-button>
              <el-button
                v-else
                type="primary"
                size="small"
                class="action-btn"
                :loading="enrollingCourseId === course.id"
                @click.stop="handleEnrollCourse(course)"
              >选课</el-button>
            </div>
          </article>
        </div>
      </template>
      <el-empty v-else-if="!loading" description="暂无可选独立课程" />
    </section>

    <!-- 创建课程组对话框 -->
    <el-dialog v-model="showCreateGroupDialog" title="创建课程组" width="450px">
      <el-form :model="createGroupForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="createGroupForm.name" placeholder="请输入课程组名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createGroupForm.description" type="textarea" :rows="3" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateGroupDialog = false">取消</el-button>
        <el-button type="primary" :loading="creatingGroup" @click="handleCreateGroup">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getSelectableCourses,
  enrollGroup,
  unenrollGroup,
  enrollCourse,
  unenrollCourse,
} from '@/api/enrollments'
import { createCourseGroup, deleteCourseGroup } from '@/api/courseGroups'
import { useAuthStore } from '@/stores/auth'
import type { SelectableGroup, SelectableCourse } from '@/api/enrollments'

const router = useRouter()
const auth = useAuthStore()

const currentUserId = computed(() => auth.user?.id)

const loading = ref(false)
const groups = ref<SelectableGroup[]>([])
const standaloneCourses = ref<SelectableCourse[]>([])
const enrollingId = ref<string | null>(null)
const unenrollingId = ref<string | null>(null)
const enrollingCourseId = ref<string | null>(null)
const unenrollingCourseId = ref<string | null>(null)

const showCreateGroupDialog = ref(false)
const createGroupForm = ref({ name: '', description: '' })
const creatingGroup = ref(false)

const featuredGroups = computed(() => groups.value.slice(0, 3))

function goToGroup(groupId: string) {
  router.push(`/course-group/${groupId}`)
}

function goToCourse(courseId: string) {
  router.push(`/course/${courseId}`)
}

async function loadSelectable() {
  loading.value = true
  try {
    const data = await getSelectableCourses()
    groups.value = data.groups || []
    standaloneCourses.value = data.standalone_courses || []
  } catch { ElMessage.error('加载课程失败') }
  finally { loading.value = false }
}

// ── 课程组选课/退选 ──

async function handleEnroll(group: SelectableGroup) {
  enrollingId.value = group.id
  try {
    await enrollGroup(group.id)
    ElMessage.success(`已加入「${group.name}」，共 ${group.course_count} 门课程`)
    group.is_enrolled = true
    // 同步更新单独课程列表中该组内所有课程的 is_enrolled
    for (const course of standaloneCourses.value) {
      if (course.group_id === group.id) {
        course.is_enrolled = true
      }
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '选课失败')
  } finally { enrollingId.value = null }
}

async function handleUnenroll(group: SelectableGroup) {
  unenrollingId.value = group.id
  try {
    await unenrollGroup(group.id)
    ElMessage.success(`已退选「${group.name}」`)
    group.is_enrolled = false
    // 同步更新单独课程列表中该组内所有课程的 is_enrolled
    for (const course of standaloneCourses.value) {
      if (course.group_id === group.id) {
        course.is_enrolled = false
      }
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '退选失败')
  } finally { unenrollingId.value = null }
}

// ── 单课程选课/退选 ──

async function handleEnrollCourse(course: SelectableCourse) {
  enrollingCourseId.value = course.id
  try {
    await enrollCourse(course.id)
    ElMessage.success(`已选课「${course.name}」`)
    course.is_enrolled = true
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '选课失败')
  } finally { enrollingCourseId.value = null }
}

async function handleUnenrollCourse(course: SelectableCourse) {
  unenrollingCourseId.value = course.id
  try {
    await unenrollCourse(course.id)
    ElMessage.success(`已退选「${course.name}」`)
    course.is_enrolled = false
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '退选失败')
  } finally { unenrollingCourseId.value = null }
}

// ── 创建 / 删除课程组 ──

async function handleCreateGroup() {
  if (!createGroupForm.value.name.trim()) {
    ElMessage.warning('请输入课程组名称')
    return
  }
  creatingGroup.value = true
  try {
    await createCourseGroup({
      name: createGroupForm.value.name.trim(),
      description: createGroupForm.value.description.trim() || null,
    })
    ElMessage.success('课程组创建成功')
    showCreateGroupDialog.value = false
    createGroupForm.value = { name: '', description: '' }
    loadSelectable()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '创建失败')
  } finally { creatingGroup.value = false }
}

async function handleDeleteGroup(group: SelectableGroup) {
  try {
    await ElMessageBox.confirm(`确定要删除课程组「${group.name}」吗？相关课程不会被删除。`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteCourseGroup(group.id)
    ElMessage.success('课程组已删除')
    groups.value = groups.value.filter(g => g.id !== group.id)
  } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败') }
}

onMounted(loadSelectable)
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.page-desc { font-size: 13px; color: $text-secondary; margin-top: 2px; }

// ─── 轮播图 ──────────────────────────────────────────────
.carousel-section { margin-bottom: 28px; }
:deep(.el-carousel__indicator) { .el-carousel__button { background: $text-placeholder; height: 4px; border-radius: 2px; } }
:deep(.el-carousel__indicator.is-active) { .el-carousel__button { background: $primary-color; width: 24px; } }

.carousel-card {
  position: relative; width: 100%; height: 100%; border-radius: $border-radius-lg; overflow: hidden;
  cursor: pointer;
}

.carousel-bg {
  position: absolute; inset: 0; background-size: cover; background-position: center;
  filter: brightness(0.5);
}

.carousel-overlay {
  position: absolute; inset: 0;
  background: linear-gradient(135deg, rgba(20,20,19,0.75) 0%, rgba(20,20,19,0.3) 100%);
  display: flex; align-items: flex-end;
}

.carousel-content {
  padding: 24px 28px; color: #fff;
  .carousel-title { margin: 0 0 4px; font-size: 22px; font-family: $font-display; font-weight: $font-weight-bold; }
  .carousel-desc { margin: 0 0 6px; font-size: 13px; opacity: 0.8; }
  .carousel-sub { margin: 0 0 10px; font-size: 12px; opacity: 0.6; display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
}

// ─── 课程组网格 ────────────────────────────────────────────
.groups-wrap { min-height: 200px; }
.group-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 16px;
}

.group-card {
  @include glass(0.65, 12px); border-radius: $border-radius-lg;
  overflow: hidden; display: flex; flex-direction: column;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  cursor: pointer;
  &:hover {
    transform: translateY(-3px); box-shadow: $shadow-float;
    .group-cover-img { transform: scale(1.05); }
  }
}

.group-cover {
  height: 130px; position: relative; overflow: hidden;
  background: linear-gradient(180deg, rgba(201,100,66,0.06), transparent 60%);
  display: flex; align-items: center; justify-content: center;
  color: $text-placeholder;

  .group-cover-img {
    position: absolute; top: 0; left: 0; width: 100%; height: 100%;
    object-fit: cover; transition: transform $duration-slow $ease-spring;
  }

  .group-cover-placeholder {
    display: flex; align-items: center; justify-content: center;
    width: 100%; height: 100%; color: $text-placeholder;
  }

  .group-course-badge {
    position: absolute; bottom: 8px; left: 8px;
    background: rgba(20,20,19,0.7); color: #fff; font-size: 11px;
    padding: 2px 10px; border-radius: $border-radius-pill;
    font-variant-numeric: tabular-nums;
    backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
  }

  .group-enrolled-badge {
    position: absolute; top: 8px; right: 8px;
    width: 24px; height: 24px; border-radius: 50%;
    background: $success-color;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 2px 6px rgba(0,0,0,0.2);
  }
}

.group-body {
  flex: 1; padding: 12px 14px 8px;
}

.group-card-name {
  margin: 0 0 3px; font-size: 15px; font-weight: $font-weight-bold;
  color: $text-primary; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

.group-card-desc {
  margin: 0; font-size: 12px; color: $text-secondary; line-height: 1.5;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}

.group-action {
  padding: 0 14px 12px;
}

.action-btn { width: 100%; }

// ─── 分区区块 ──────────────────────────────────────────
.section-block {
  margin-bottom: 36px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.section-title {
  margin: 0;
  font-size: 17px;
  font-weight: $font-weight-bold;
  font-family: $font-display;
  color: $text-primary;
  display: flex;
  align-items: center;
}

.section-count {
  font-size: 12px;
  color: $text-secondary;
  margin-right: auto;
}

// ─── 文件夹网格 ──────────────────────────────────────────
.folder-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.folder-card {
  @include glass(0.65, 12px);
  border-radius: 0 $border-radius-lg $border-radius-lg $border-radius-lg;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: transform $duration-base $ease-spring, box-shadow $duration-base $ease-spring;
  cursor: pointer;
  position: relative;

  &:hover {
    transform: translateY(-3px);
    box-shadow: $shadow-float;
    .folder-cover-img { transform: scale(1.08); }
  }
}

// 文件夹标签
.folder-tab {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 14px 6px;
  background: var(--folder-tab-bg, rgba(201,100,66,0.10));
  border-bottom: 1px solid rgba(201,100,66,0.15);
  min-height: 36px;
}

.folder-tab-inner {
  display: flex;
  align-items: center;
  font-size: 14px;
  font-weight: $font-weight-bold;
  color: $text-primary;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.folder-enrolled-tag {
  flex-shrink: 0;
  font-size: 10px;
  color: $success-color;
  background: rgba($success-color, 0.10);
  padding: 1px 8px;
  border-radius: $border-radius-pill;
  font-weight: $font-weight-medium;
}

// 文件夹主体：露出课程封面
.folder-body {
  padding: 12px;
  flex: 1;
  display: flex;
  align-items: center;
}

.folder-covers {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  width: 100%;
}

.folder-cover-item {
  aspect-ratio: 16 / 9;
  border-radius: 6px;
  overflow: hidden;
  position: relative;
  background: rgba(0,0,0,0.04);

  &.is-overflow {
    opacity: 0.5;
  }
}

.folder-cover-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform $duration-slow $ease-spring;
}

.folder-cover-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: $text-placeholder;
}

.folder-cover-more {
  aspect-ratio: 16 / 9;
  border-radius: 6px;
  background: rgba(0,0,0,0.04);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  color: $text-secondary;
  font-weight: $font-weight-medium;
}

.folder-empty {
  grid-column: 1 / -1;
  text-align: center;
  padding: 16px;
  color: $text-placeholder;
  font-size: 13px;
}

// 文件夹底部
.folder-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 14px 10px;
  border-top: 1px solid var(--border-color, rgba(0,0,0,0.04));
}

.folder-count {
  font-size: 12px;
  color: $text-secondary;
  font-variant-numeric: tabular-nums;
}

.folder-actions {
  .action-btn { width: auto; min-width: 68px; }
}

// 创建者管理按钮
.folder-owner-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  padding: 2px 14px 8px;
}

@media (max-width: 768px) {
  .group-grid { grid-template-columns: 1fr; }
  .folder-grid { grid-template-columns: 1fr; }
}
</style>
