<template>
  <el-card
    class="course-card"
    :class="{ 'is-completed': course.progress?.is_completed }"
    @click="handleClick"
  >
    <div class="course-thumbnail">
      <img
        v-if="course.cover_image || course.thumbnail_path"
        :src="course.cover_image || course.thumbnail_path || undefined"
        :alt="course.name"
      />
      <div v-else class="thumbnail-placeholder">
        <el-icon :size="48"><VideoPlay /></el-icon>
      </div>
      <div class="course-duration">
        {{ formatDuration(course.total_duration ?? 0) }}
      </div>
      <div v-if="course.progress?.is_completed" class="completed-badge">
        <el-icon><CircleCheckFilled /></el-icon>
      </div>
    </div>

    <div class="course-info">
      <h3 class="course-name" :title="course.name">
        {{ course.name }}
      </h3>

      <div class="course-meta">
        <span v-if="course.chapter_count != null" class="chapter-count">{{ course.chapter_count }} 课时</span>
        <span v-if="course.chapter_count" class="chapter-label">
          <el-icon><Folder /></el-icon>
          {{ course.chapter_count }} 节
        </span>
      </div>

      <div class="course-progress">
        <el-progress
          :percentage="course.progress?.progress_percent || 0"
          :status="course.progress?.is_completed ? 'success' : ''"
          :stroke-width="6"
        />
        <span class="status-text">
          {{ getStatusText() }}
        </span>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { VideoPlay, CircleCheckFilled, Folder } from '@element-plus/icons-vue'
import type { Course } from '@/types'
import { formatDuration } from '@/utils/format'

const props = defineProps<{
  course: Course
}>()

const router = useRouter()

const handleClick = () => {
  router.push(`/course/${props.course.id}`)
}

const getStatusText = (): string => {
  const progress = props.course.progress
  if (!progress) return '未开始'
  if (progress.is_completed) return '已完成'
  return `${Math.round(progress.progress_percent)}%`
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.course-card {
  cursor: pointer;
  border-radius: $border-radius-lg !important;
  overflow: hidden;
  position: relative;
  border: 1px solid rgba(255, 255, 255, 0.55);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.7), rgba(250, 249, 245, 0.9)),
    rgba(250, 249, 245, 0.82);
  transition:
    border-color $duration-base $ease-spring,
    box-shadow $duration-base $ease-spring,
    transform $duration-base $ease-spring;
  height: 100%;
  box-shadow: $shadow-xs !important;
  @include tap-highlight;

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(201, 100, 66, 0.03), transparent 28%);
    opacity: 0;
    transition: opacity $duration-base $ease-spring;
    pointer-events: none;
  }

  :deep(.el-card__body) {
    padding: 0;
  }

  --el-card-bg-color: transparent;

  &:hover {
    transform: translateY(-2px);
    border-color: $border-color !important;
    box-shadow: $shadow-float !important;
    &::before {
      opacity: 1;
    }

    .course-thumbnail img {
      transform: scale(1.04);
    }

    .course-name {
      color: $primary-color;
    }
  }

  &:active {
    transform: translateY(0);
    box-shadow: $shadow-xs !important;
  }

  &.is-completed {
    border-color: rgba($success-color, 0.4) !important;
  }
}

.course-thumbnail {
  position: relative;
  aspect-ratio: 16 / 9;
  background:
    linear-gradient(180deg, rgba(201, 100, 66, 0.06), transparent 42%),
    $bg-muted;
  border-radius: $border-radius-lg $border-radius-lg 0 0;
  overflow: hidden;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform $duration-slow $ease-spring;
  }

  .thumbnail-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: $text-placeholder;
    background:
      linear-gradient(135deg, rgba(255, 255, 255, 0.88) 0%, rgba(240, 238, 230, 0.96) 100%),
      repeating-linear-gradient(
        45deg,
        transparent 0 8px,
        rgba(20, 20, 19, 0.02) 8px 9px
      );
  }

  .course-duration {
    position: absolute;
    bottom: 8px;
    right: 8px;
    background: rgba(20, 20, 19, 0.78);
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
    color: #fff;
    padding: 3px 8px;
    border-radius: $border-radius-sm;
    font-size: 11px;
    font-weight: $font-weight-medium;
    letter-spacing: 0.2px;
    font-variant-numeric: tabular-nums;
  }

  .completed-badge {
    position: absolute;
    top: 8px;
    right: 8px;
    width: 26px;
    height: 26px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 50%;
    background: $success-color;
    color: #fff;
    font-size: 16px;
    box-shadow: 0 2px 6px rgba(5, 150, 105, 0.4);
  }
}

.course-info {
  padding: 14px 16px 16px;
  position: relative;
}

.course-name {
  margin: 0 0 8px 0;
  font-size: 14.5px;
  font-weight: $font-weight-bold;
  line-height: 1.45;
  letter-spacing: -0.1px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: $text-primary;
  transition: color $duration-fast $ease-in-out;
}

.course-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  color: $text-secondary;
  font-size: 12px;
  margin-bottom: 10px;

  .file-size {
    font-variant-numeric: tabular-nums;
  }

  .folder-name {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    min-width: 0;
  }
}

.course-progress {
  display: flex;
  align-items: center;
  gap: 10px;

  .el-progress {
    flex: 1;
  }

  .status-text {
    font-size: 12px;
    color: $text-secondary;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
    font-weight: $font-weight-medium;
  }
}
</style>
