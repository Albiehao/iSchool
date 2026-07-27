<template>
  <div class="video-player-wrapper">
    <div class="vp-player-area">
      <div ref="artContainer" class="artplayer-container" />

    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, shallowRef, onMounted, onUnmounted, watch } from 'vue'
import Artplayer from 'artplayer'
import { getVideoStreamUrl } from '@/api/courses'
import { getChapterVideoStreamUrl, getChapterHlsPlaylistUrl, getChapterSprite } from '@/api/chapters'

const props = defineProps<{
  courseId: string
  chapterId?: string
  initialPosition?: number
  totalDuration?: number
  useHlsSource?: boolean
}>()

const emit = defineEmits<{
  'progress-update': [position: number, duration: number, playedSeconds: number]
  'loaded': [duration: number]
  'time-update': [time: number]
}>()

// 动态加载 CC 定制版 hls.js（支持 32 字节 AES 密钥）
let _ccHlsLoading: Promise<void> | null = null

function loadCCHls(): Promise<void> {
  if ((window as any).Hls) return Promise.resolve()
  if (_ccHlsLoading) return _ccHlsLoading
  _ccHlsLoading = new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = 'https://p.bokecc.com/js/player/hls.js?v=3'
    script.async = true
    script.onload = () => resolve()
    script.onerror = () => {
      _ccHlsLoading = null
      reject(new Error('CC hls.js 加载失败'))
    }
    document.head.appendChild(script)
  })
  return _ccHlsLoading
}

const artContainer = ref<HTMLDivElement>()
let art: Artplayer | null = null
const artExposed = shallowRef<Artplayer | null>(null)
let progressTimer: number | null = null
let watchTimer: number | null = null
let playedSecondsSinceReport = 0
let hlsInstance: any = null
let hlsRetryCount = 0
const MAX_HLS_RETRIES = 3
let hlsRecoveryTimer: number | null = null
let hlsDestroyed = false  // 防止 destroy 后错误处理器继续运行

function destroyHls() {
  hlsDestroyed = true
  if (hlsInstance) {
    try { hlsInstance.destroy() } catch { /* ignore */ }
    hlsInstance = null
  }
}

/**
 * HLS 播放器自动恢复：密钥/视频地址失效时重新获取播放列表
 */
async function setupHlsWithRetry(videoElement: HTMLVideoElement, playlistUrl: string) {
  hlsDestroyed = false
  destroyHls()
  if (hlsRecoveryTimer) {
    clearTimeout(hlsRecoveryTimer)
    hlsRecoveryTimer = null
  }
  try {
    await loadCCHls()
    const CCHls = (window as any).Hls
    const hls = new CCHls({ enableSoftwareAES: true })
    hlsInstance = hls

    hls.on(CCHls.Events.ERROR, async (_event: any, data: any) => {
      // 防止 destroy 后错误处理器继续运行
      if (hlsDestroyed) return

      // 非致命错误：让 hls.js 自行恢复
      if (!data.fatal) {
        if (data.type === CCHls.ErrorTypes.NETWORK_ERROR) {
          hls.startLoad()
        } else if (data.type === CCHls.ErrorTypes.MEDIA_ERROR) {
          hls.recoverMediaError()
        } else if (data.type === CCHls.ErrorTypes.KEY_SYSTEM_ERROR) {
          hls.startLoad()
        }
        return
      }

      // 致命错误
      console.error('[CC HLS] fatal:', data.type, data.details)

      // 已达最大重试次数 → 彻底放弃（防止内存泄漏）
      if (hlsRetryCount >= MAX_HLS_RETRIES) {
        console.error('[CC HLS] 已达最大重试次数，彻底放弃恢复')
        // 销毁 hls 实例，停止所有内部重试，释放内存
        destroyHls()
        return
      }
      hlsRetryCount++
      const currentRetry = hlsRetryCount
      console.log(`[CC HLS] 尝试恢复 #${currentRetry}...`)

      // ★ 关键：立即销毁当前 hls 实例，停止其内部所有密钥/分片加载行为
      // 如果不销毁，hls 在等待重试期间会持续尝试加载，导致内存暴涨
      destroyHls()

      // 递增退避：1.5s, 3s, 6s
      const delay = 1500 * Math.pow(2, currentRetry - 1)
      hlsRecoveryTimer = window.setTimeout(async () => {
        const freshUrl =
          getChapterHlsPlaylistUrl(props.courseId, props.chapterId!) +
          '?_t=' + Date.now()
        try {
          await setupHlsWithRetry(videoElement, freshUrl)
          try {
            await videoElement.play()
          } catch (playErr: any) {
            if (playErr?.name === 'AbortError') {
              // play 被新加载中断，忽略
            } else {
              throw playErr
            }
          }
        } catch (e) {
          console.error('[CC HLS] 恢复失败:', e)
        }
      }, delay)
    })

    // 注意：MANIFEST_PARSED 不重置 retryCount！
    // 重置会导致无限重试循环（每次重拉流成功就归零）

    hls.loadSource(playlistUrl)
    hls.attachMedia(videoElement)
  } catch (e) {
    console.error('[CC HLS] 设置失败:', e)
  }
}

onMounted(() => {
  if (!artContainer.value) return

  // 先初始化播放器，不阻塞等待雪碧图
  const videoUrl = props.chapterId
    ? (props.useHlsSource && props.chapterId
        ? getChapterHlsPlaylistUrl(props.courseId, props.chapterId)
        : getChapterVideoStreamUrl(props.courseId, props.chapterId))
    : getVideoStreamUrl(props.courseId)

  art = new Artplayer({
    container: artContainer.value,
    url: videoUrl,
    // HLS 源才传入 type 和 customType，避免 ArtPlayer 5.4.0 报 type: undefined 错误
    ...(props.useHlsSource ? {
      type: 'm3u8',
      customType: {
        m3u8: async function(video: HTMLVideoElement, url: string) {
          await setupHlsWithRetry(video, url)
        }
      },
    } : {}),
    // 传占位配置让 Artplayer 创建缩略图插件，后续后台更新真实数据
    thumbnails: props.chapterId ? { url: '', number: 1, column: 1 } : undefined,
    volume: 0.7,
    isLive: false,
    muted: false,
    autoplay: false,
    pip: false,
    autoSize: false,
    autoMini: false,
    screenshot: false,
    setting: true,
    loop: false,
    flip: false,
    playbackRate: true,
    aspectRatio: false,
    fullscreen: true,
    fullscreenWeb: true,
    subtitleOffset: false,
    miniProgressBar: true,
    mutex: true,
    backdrop: true,
    playsInline: true,
    autoPlayback: false,
    airplay: false,
    theme: '#c96442',
    lang: navigator.language.toLowerCase() === 'zh-cn' ? 'zh-cn' : 'en',
    moreVideoAttr: {
      preload: 'metadata',
      crossOrigin: 'anonymous'
    }
  })

  artExposed.value = art

  // 后台加载雪碧图，不阻塞播放器
  if (props.chapterId) {
    getChapterSprite(props.chapterId).then(sprite => {
      if (sprite && art) {
        // Artplayer 的 Thumbnails 插件在 hover 时从 option 读取配置
        art.option.thumbnails = {
          url: sprite.url,
          number: sprite.number,
          column: sprite.column,
        }
      }
    })
  }

  // 视频元数据加载完成
  art.on('video:loadedmetadata', () => {
    if (!art) return

    // 用数据库已知时长覆盖播放器时长（碎片MP4流式时长会逐渐增加）
    const actualDuration = props.totalDuration && props.totalDuration > art.duration
      ? props.totalDuration
      : art.duration

    if (props.totalDuration && props.totalDuration > art.duration) {
      try {
        Object.defineProperty(art.video, 'duration', {
          get: () => props.totalDuration as number,
          configurable: true
        })
      } catch (_e) {
        // ignore
      }
    }

    emit('loaded', actualDuration)

    // 恢复播放位置
    if (props.initialPosition && props.initialPosition > 0) {
      art.currentTime = props.initialPosition
    }
  })


  // 实时时间更新（用于笔记界面计时器展示）
  art.on('video:timeupdate', () => {
    if (art && art.currentTime > 0) {
      emit('time-update', art.currentTime)
    }
  })

  // 每秒统计实际播放时间（壁钟时间，不受 seek 或倍速影响）
  watchTimer = window.setInterval(() => {
    if (art && art.currentTime > 0 && !art.video.paused) {
      playedSecondsSinceReport++
    }
  }, 1000)

  // 定期上报进度（每 30 秒保存一次），附带实际播放秒数
  progressTimer = window.setInterval(() => {
    if (art && art.currentTime > 0) {
      if (!art.video.paused) {
        emit('progress-update', art.currentTime, art.duration, playedSecondsSinceReport)
        playedSecondsSinceReport = 0
      }
    }
  }, 30000)
})

onUnmounted(() => {
  destroyHls()

  if (hlsRecoveryTimer) {
    clearTimeout(hlsRecoveryTimer)
    hlsRecoveryTimer = null
  }

  if (progressTimer) {
    clearInterval(progressTimer)
  }
  if (watchTimer) {
    clearInterval(watchTimer)
    watchTimer = null
  }

  // 保存最终进度（附带剩余实际播放秒数）
  if (art && art.currentTime > 0) {
    emit('progress-update', art.currentTime, art.duration, playedSecondsSinceReport)
  }

  // 销毁播放器
  if (art) {
    art.destroy(false)
    art = null
    artExposed.value = null
  }
})

// 当 courseId 或 chapterId 变化时切换视频源
watch(() => [props.courseId, props.chapterId], ([newId, newChapter], [oldId, oldChapter]) => {
  if (!art || !newId || (newId === oldId && newChapter === oldChapter)) return

  // 保存旧视频进度
  if (art.currentTime > 0 && art.duration > 0) {
    emit('progress-update', art.currentTime, art.duration, playedSecondsSinceReport)
    playedSecondsSinceReport = 0
  }

  if (props.useHlsSource && newChapter) {
    // HLS 源：自动恢复失效的 CDN token
    const playlistUrl = getChapterHlsPlaylistUrl(newId, newChapter)
    hlsRetryCount = 0
    setupHlsWithRetry(art.video as HTMLVideoElement, playlistUrl)
    art.play().catch((playErr: any) => {
      if (playErr?.name === 'AbortError') {
        // play 被新加载中断，视频就绪后 hls.js 会自动播放
      } else {
        console.error('[HLS] 播放失败:', playErr)
      }
    })
  } else {
    // 普通源：用 Artplayer 内置切换
    const newUrl = newChapter
      ? getChapterVideoStreamUrl(newId, newChapter)
      : getVideoStreamUrl(newId)
    if (typeof (art as any).switchUrl === 'function') {
      ;(art as any).switchUrl(newUrl)
    } else {
      art.url = newUrl
    }
  }
})

// 暴露方法给父组件
const seekTo = (time: number) => {
  if (art) {
    art.currentTime = time
  }
}

const pause = () => {
  if (art && art.playing) {
    art.pause()
  }
}

const play = () => {
  if (art && !art.playing) {
    art.play()
  }
}

const isPlaying = (): boolean => {
  return art?.playing ?? false
}

const togglePlay = () => {
  if (!art) return
  if (art.playing) {
    art.pause()
  } else {
    art.play()
  }
}

const getCurrentTime = (): number => {
  return art?.currentTime ?? 0
}

defineExpose({ seekTo, pause, play, isPlaying, togglePlay, getCurrentTime, art: artExposed })
</script>

<style scoped lang="scss">
@use '@/assets/styles/variables' as *;

.video-player-wrapper {
  width: 100%;
  height: 100%;
  min-height: 0;
  flex: 1 1 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  container-type: size;
  background: #0d0f0e;
  border: 1px solid rgba(255,255,255,.12);
  border-radius: $border-radius-lg;
  box-shadow: 0 12px 34px rgba(20,20,19,.14);
  overflow: hidden;
}

// 播放区域包装层：定位父级，尺寸跟随容器查询
.vp-player-area {
  position: relative;
  width: min(100cqw, calc(100cqh * 16 / 9));
  aspect-ratio: 16 / 9;
  background: #000;
  border-radius: $border-radius-base;
  overflow: hidden;
  flex-shrink: 0;
}

.artplayer-container {
  width: 100%;
  height: 100%;
}

:deep(.artplayer) {
  --art-theme: #c96442;
  border-radius: $border-radius-base;
  overflow: hidden;
}

:deep(.art-bottom) {
  border-radius: 0 0 $border-radius-base $border-radius-base;
}

:deep(.art-controls .art-control) {
  margin-inline: 2px;
  border-radius: 9px;
  transition: background-color .18s ease, transform .18s ease;
}

:deep(.art-controls .art-control:hover) {
  background: rgba(255,255,255,.14);
  backdrop-filter: blur(10px);
  transform: translateY(-1px);
}

:deep(.art-controls .art-control:active) {
  transform: translateY(0);
}

:deep(.art-control-volume .art-volume-panel),
:deep(.art-setting-panel),
:deep(.art-selector-list) {
  border: 1px solid rgba(255,255,255,.14);
  border-radius: 12px;
  background: rgba(20,20,19,.76);
  backdrop-filter: blur(18px);
  box-shadow: 0 12px 30px rgba(0,0,0,.22);
}

:deep(.art-progress-played),
:deep(.art-progress-indicator) {
  background-color: #c96442 !important;
}

:deep(.art-state) {
  border: 1px solid rgba(255,255,255,.18);
  border-radius: 50%;
  background: rgba(20,20,19,.48);
  backdrop-filter: blur(14px);
  box-shadow: 0 10px 28px rgba(0,0,0,.22);
}


</style>
