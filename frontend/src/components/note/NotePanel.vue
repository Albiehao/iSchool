<template>
  <div class="note-panel">
    <div class="panel-header">
      <h3>笔记与目录</h3>
      <div class="panel-tabs">
        <button class="tab-btn" :class="{ active: activeTab === 'notes' }" @click="activeTab = 'notes'">笔记</button>
        <button class="tab-btn" :class="{ active: activeTab === 'catalog' }" @click="activeTab = 'catalog'">目录</button>
      </div>
    </div>
    <div class="panel-body">
      <div v-if="activeTab === 'notes'" class="notes-content">
        <div class="note-input">
          <el-input v-model="noteContent" type="textarea" :rows="2" placeholder="添加笔记（当前时间戳自动记录）" />
          <el-button type="primary" size="small" :disabled="!noteContent.trim()" @click="addNote" round>添加</el-button>
        </div>
        <div class="notes-list">
          <div v-for="note in notes" :key="note.id" class="note-item">
            <div class="note-time" @click="$emit('seek', note.timestamp)">
              <svg width="10" height="10" viewBox="0 0 10 10" fill="none"><path d="M2 1.5l6 3.5-6 3.5v-7z" fill="currentColor"/></svg>
              {{ formatTime(note.timestamp) }}
            </div>
            <div class="note-text">{{ note.content }}</div>
            <div v-if="note.screenshot_path" class="note-screenshot"><img :src="getScreenshotUrl(note.id)" alt="截图" @error="($event as any).target.style.display='none'" /></div>
            <button class="note-delete" @click="deleteNote(note.id)" title="删除">✕</button>
          </div>
          <el-empty v-if="notes.length === 0" description="暂无笔记" />
        </div>
      </div>
      <div v-else class="catalog-content">
        <p class="placeholder-text">目录功能开发中...</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getNotes, createNote, deleteNote as apiDeleteNote, getScreenshotUrl } from '@/api/notes'
import type { CourseNote } from '@/types'

const props = defineProps<{ courseId: string; currentTime: number; chapterId?: string }>()
const emit = defineEmits<{ (e: 'seek', time: number): void }>()

const activeTab = ref('notes')
const notes = ref<CourseNote[]>([])
const noteContent = ref('')

async function loadNotes() {
  try { notes.value = await getNotes(props.courseId) } catch {}
}

onMounted(loadNotes)

async function refreshNotes() {
  await loadNotes()
}

defineExpose({ refreshNotes })

async function addNote() {
  if (!noteContent.value.trim()) return
  try { const note = await createNote(props.courseId, { course_id: props.courseId, timestamp: Math.floor(props.currentTime), content: noteContent.value }); notes.value.unshift(note); noteContent.value = '' }
  catch { ElMessage.error('添加笔记失败') }
}

async function deleteNote(noteId: string) {
  try { await apiDeleteNote(noteId); notes.value = notes.value.filter(n => n.id !== noteId) }
  catch { ElMessage.error('删除失败') }
}

function formatTime(s: number): string {
  if (!s || s <= 0) return '00:00'
  const m = Math.floor(s / 60); const sec = Math.floor(s % 60); return `${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`
}
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.note-panel { height: 100%; display: flex; flex-direction: column; }

.panel-header { padding: 16px; border-bottom: 1px solid $border-color; display: flex; justify-content: space-between; align-items: center;
  h3 { margin: 0; font-size: 14px; font-weight: $font-weight-bold; color: $text-primary; }
}

.panel-tabs { display: flex; gap: 2px; background: $bg-muted; border-radius: 6px; padding: 2px; }

.tab-btn {
  padding: 4px 10px; font-size: 12px; border: none; border-radius: 4px;
  background: transparent; color: $text-secondary; cursor: pointer;
  font-family: inherit; transition: all $duration-fast $ease-spring;
  &.active { background: $bg-white; color: $text-primary; }
  &:hover:not(.active) { color: $text-regular; }
}

.panel-body { flex: 1; overflow-y: auto; padding: 12px 16px; }
.notes-content { display: flex; flex-direction: column; gap: 12px; }
.note-input { display: flex; flex-direction: column; gap: 8px; }
.notes-list { display: flex; flex-direction: column; gap: 8px; }

.note-item {
  position: relative;
  padding: 10px 12px;
  background: $bg-elevated; border-radius: $border-radius-base;
  border: 1px solid $border-color;
  .note-time { font-size: 12px; color: $primary-color; cursor: pointer; font-family: $font-mono; margin-bottom: 4px; display: inline-flex; align-items: center; gap: 4px; &:hover { text-decoration: underline; } }
  .note-text { font-size: 13px; color: $text-primary; line-height: 1.5; padding-right: 20px; }
  .note-screenshot { margin-top: 8px; img { max-width: 100%; border-radius: $border-radius-sm; } }
  .note-delete { position: absolute; top: 8px; right: 8px; width: 20px; height: 20px; border-radius: 50%; border: none; background: transparent; color: $text-placeholder; font-size: 10px; cursor: pointer; display: grid; place-items: center; transition: all $duration-fast; &:hover { background: rgba($danger-color, 0.1); color: $danger-color; } }
}

.catalog-content { .placeholder-text { color: $text-secondary; text-align: center; padding: 48px 0; } }
</style>
