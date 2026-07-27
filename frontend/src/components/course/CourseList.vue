<template>
  <div class="course-list">
    <!-- 搜索和筛选工具栏 -->
    <div class="course-toolbar">
      <el-input
        v-model="searchKeyword"
        class="search-input"
        placeholder="搜索课程名称..."
        :prefix-icon="Search"
        clearable
        @input="handleSearch"
      />
      <el-select
        v-model="selectedFolder"
        class="folder-select"
        placeholder="全部文件夹"
        clearable
        @change="handleFolderChange"
      >
        <el-option label="全部文件夹" value="" />
        <el-option
          v-for="folder in folders"
          :key="folder"
          :label="folder"
          :value="folder"
        />
      </el-select>
      <el-button type="primary" @click="$emit('select-folder')">
        <el-icon><FolderOpened /></el-icon>
        选择文件夹
      </el-button>
      <el-button @click="$emit('scan')">
        <el-icon><Refresh /></el-icon>
        刷新扫描
      </el-button>
    </div>

    <!-- 课程网格 -->
    <div v-loading="loading" class="course-grid-wrapper">
      <div v-if="courses.length > 0" class="course-grid">
        <CourseCard
          v-for="course in courses"
          :key="course.id"
          :course="course"
        />
      </div>

      <!-- 空状态 -->
      <el-empty v-else-if="!loading" description="暂无课程，请先扫描视频文件夹">
        <el-button type="primary" @click="$emit('scan')">
          <el-icon><Refresh /></el-icon>
          扫描课程
        </el-button>
      </el-empty>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="12"
          :total="total"
          layout="prev, pager, next"
          background
          @current-change="handlePageChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { Search, Refresh, FolderOpened } from '@element-plus/icons-vue'
import type { Course } from '@/types'
import { useCourseStore } from '@/stores/course'
import CourseCard from './CourseCard.vue'

defineEmits<{
  scan: []
  'select-folder': []
}>()

const courseStore = useCourseStore()

const searchKeyword = ref('')
const selectedFolder = ref('')
let searchTimer: ReturnType<typeof setTimeout> | null = null

// 从store获取数据
const courses = computed(() => courseStore.courses)
const loading = computed(() => courseStore.loading)
const total = computed(() => courseStore.total)
const currentPage = computed({
  get: () => courseStore.page,
  set: (val: number) => courseStore.setPage(val)
})

// 从课程中提取科目和分类列表（暂时禁用文件夹筛选）
const folders = computed(() => {
  return []
})

// 搜索防抖
const handleSearch = () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    courseStore.setSearch(searchKeyword.value || null)
  }, 300)
}

const handleFolderChange = (val: string) => {
  courseStore.setFolder(val || null)
}

const handlePageChange = (page: number) => {
  courseStore.setPage(page)
}

onMounted(() => {
  courseStore.fetchCourses()
})
</script>

<style scoped lang="scss">
.course-list {
  width: 100%;
}

.course-toolbar {
  display: flex;
  gap: 16px;
  margin-bottom: 24px;

  .search-input {
    flex: 1;
    max-width: 400px;
  }

  .folder-select {
    width: 200px;
  }
}

.course-grid-wrapper {
  min-height: 200px;
}

.course-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;

  @media (min-width: 1280px) {
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 32px;
  padding-bottom: 20px;
}
</style>
