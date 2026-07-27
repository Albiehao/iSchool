/**
 * 视线看屏检测 — 多距离校准版 + 自动距离识别
 */
export type GazeState = 'watching' | 'away' | 'noface' | 'off'

export interface GazeDebug {
  noseX: number; noseY: number; inZone: boolean
  faceDetected: boolean; state: GazeState; outFrames: number
  faceSize?: number       // 当前人脸大小比（用于调试）
  currentMode?: string    // 当前使用的校准模式
}

export interface FocusStats {
  totalSec: number; watchSec: number; awaySec: number; focusPct: number
}

/** 自学习偏移量 — 当用户点击"我在听课"时逐步扩展检测区域 */
interface LearningOffset {
  left: number
  right: number
  top: number
  bottom: number
  count: number
}

const LEARNING_OFFSET_KEY = 'gaze_learning_offsets'
const LEARNING_EXPAND_PX = 30       // 每次自学习扩展 30px
const LEARNING_MAX_PX = 200         // 最大扩展 200px
const NOSE_EMA_ALPHA = 0.25         // 鼻尖 EMA 平滑系数（越小越平滑）

/** 自适应阈值：远距离帧数要求更低（小动作易误判） */
const AWAY_FRAME_THRESHOLDS: Record<CalibrationMode, number> = {
  near: 14, medium: 10, far: 7,
}

export interface GazeCallbacks {
  onGazeChange: (state: GazeState) => void
  onAway: () => void
  onBack: () => void
  onDebug?: (info: GazeDebug) => void
  onFocusStats?: (stats: FocusStats) => void
  /** 校准模式自动切换时回调 */
  onCalibrationModeChange?: (mode: CalibrationMode) => void
}

/** 校准距离模式 */
export type CalibrationMode = 'near' | 'medium' | 'far'

export const CALIBRATION_MODES: CalibrationMode[] = ['near', 'medium', 'far']

export const CALIBRATION_MODE_LABELS: Record<CalibrationMode, string> = {
  near: '近距离',
  medium: '中距离',
  far: '远距离',
}

/** 每种距离的说明 */
export const CALIBRATION_MODE_HINTS: Record<CalibrationMode, string> = {
  near: '请靠近屏幕（约 30cm），保持正常看屏幕姿势',
  medium: '请保持正常坐姿（约 50-70cm）',
  far: '请坐远一些（约 1m 以上），保持正常看屏幕姿势',
}

/** 校准数据类型 */
export interface CalibrationData {
  centerX: number   // 用户注视屏幕时的鼻尖 X 平均值
  centerY: number   // 用户注视屏幕时的鼻尖 Y 平均值
  marginLeft: number
  marginRight: number
  marginTop: number
  marginBottom: number
  calibratedAt: number
  faceSize?: number // 校准时的平均人脸宽度比（用于自动距离识别）
}

/** 三距离校准存储结构 */
export interface CalibrationStore {
  near: CalibrationData | null
  medium: CalibrationData | null
  far: CalibrationData | null
  activeMode: CalibrationMode
}

const STORAGE_KEY = 'gaze_calibrations'
const LEGACY_KEY = 'gaze_calibration'

let running = false
let video: HTMLVideoElement | null = null
let canvas: HTMLCanvasElement | null = null
let ctx: CanvasRenderingContext2D | null = null
let faceModel: any = null
let animId = 0
let outFrames = 0
let awayTimer: ReturnType<typeof setTimeout> | null = null
let awayNotified = false
let state: GazeState = 'off'
let logCount = 0
let focusWatchSec = 0
let focusAwaySec = 0
let focusStartTime = 0
let focusLastTick = 0
let _calModeCallback: ((mode: CalibrationMode) => void) | null = null
let webgazerLoadPromise: Promise<any> | null = null

function loadWebgazer(): Promise<any> {
  const existing = (window as any).webgazer
  if (existing) return Promise.resolve(existing)
  if (webgazerLoadPromise) return webgazerLoadPromise

  webgazerLoadPromise = new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = '/lib/webgazer.js'
    script.async = true
    script.onload = () => resolve((window as any).webgazer)
    script.onerror = () => reject(new Error('Failed to load gaze detection runtime'))
    document.head.appendChild(script)
  })
  return webgazerLoadPromise
}

// 鼻尖 EMA 平滑
let _emaNoseX = 0
let _emaNoseY = 0

// 当前使用的校准数据
let _calibration: CalibrationData | null = null
/** 当前检测到的鼻尖位置（用于校准采样） */
let _lastNosePos = { x: 0, y: 0 }
/** 当前人脸宽度比（人脸宽度 / 画布宽度，越近越大） */
let _lastFaceSize = 0
/** 自动模式切换帧计数器 */
let _autoSwitchFrames = 0
const AUTO_SWITCH_THRESHOLD = 90  // 连续约 1.5 秒（60fps）才切换，防止抖动

// ──────────────────── 存储管理 ────────────────────

function getDefaultStore(): CalibrationStore {
  return { near: null, medium: null, far: null, activeMode: 'medium' }
}

/** 从旧版单校准迁移 */
function migrateLegacyData(): void {
  try {
    const legacy = localStorage.getItem(LEGACY_KEY)
    if (legacy && !localStorage.getItem(STORAGE_KEY)) {
      const old = JSON.parse(legacy)
      const store = getDefaultStore()
      store.medium = old
      localStorage.setItem(STORAGE_KEY, JSON.stringify(store))
      localStorage.removeItem(LEGACY_KEY)
    }
  } catch { /*ignore*/ }
}

/** 获取完整校准存储 */
export function getCalibrationStore(): CalibrationStore {
  migrateLegacyData()
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      return {
        near: parsed.near ?? null,
        medium: parsed.medium ?? null,
        far: parsed.far ?? null,
        activeMode: parsed.activeMode ?? 'medium',
      }
    }
  } catch { /*ignore*/ }
  return getDefaultStore()
}

/** 保存完整校准存储 */
export function saveCalibrationStore(store: CalibrationStore): void {
  _calibration = store[store.activeMode] ?? null
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(store)) } catch {}
}

/** 获取指定距离的校准数据 */
export function getCalibrationForMode(mode: CalibrationMode): CalibrationData | null {
  return getCalibrationStore()[mode]
}

/** 获取当前激活距离的校准数据 */
export function getSavedCalibration(): CalibrationData | null {
  const store = getCalibrationStore()
  return store[store.activeMode] ?? null
}

/** 设置当前激活的距离模式 */
export function setActiveCalibrationMode(mode: CalibrationMode): void {
  const store = getCalibrationStore()
  store.activeMode = mode
  saveCalibrationStore(store)
}

/** 获取当前激活的距离模式 */
export function getActiveCalibrationMode(): CalibrationMode {
  return getCalibrationStore().activeMode
}

/** 保存指定距离的校准数据，并设为当前模式 */
export function saveCalibration(data: CalibrationData, mode?: CalibrationMode): void {
  const store = getCalibrationStore()
  const targetMode = mode ?? store.activeMode
  store[targetMode] = data
  store.activeMode = targetMode
  saveCalibrationStore(store)
}

/** 清除所有校准数据 */
export function clearCalibration(): void {
  _calibration = null
  try { localStorage.removeItem(STORAGE_KEY) } catch {}
}

/** 清除指定距离的校准数据 */
export function clearCalibrationForMode(mode: CalibrationMode): void {
  const store = getCalibrationStore()
  store[mode] = null
  saveCalibrationStore(store)
}

// ──────────────────── 公共工具 ────────────────────

/** 获取当前鼻尖坐标（用于校准采样） */
export function getCurrentNosePos(): { x: number; y: number } {
  return { ..._lastNosePos }
}

/** 获取当前人脸宽度比 */
export function getCurrentFaceSize(): number {
  return _lastFaceSize
}

/**
 * 采集指定时长的鼻尖坐标样本（返回所有原始样本）
 * @param durationMs 采集时长（默认 3000ms）
 */
export function collectSamples(durationMs = 3000): Promise<{ x: number; y: number }[]> {
  return new Promise((resolve, reject) => {
    const samples: { x: number; y: number }[] = []
    const interval = 100
    let elapsed = 0
    const timer = setInterval(() => {
      elapsed += interval
      const pos = getCurrentNosePos()
      if (pos.x > 0 && pos.y > 0) {
        samples.push({ x: pos.x, y: pos.y })
      }
      if (elapsed >= durationMs) {
        clearInterval(timer)
        if (samples.length < 5) {
          reject(new Error('样本不足，请确保面部正对摄像头'))
          return
        }
        resolve(samples)
      }
    }, interval)
  })
}

/**
 * 根据"看屏幕"和"不看屏幕"两组样本计算校准数据
 * @param watchingSamples 看屏幕时的鼻尖坐标样本
 * @param awaySamples 不看屏幕时的鼻尖坐标样本
 * @param vw 视口宽度
 * @param vh 视口高度
 * @param mode 校准距离模式
 */
export function computeCalibrationFromWatchingAway(
  watchingSamples: { x: number; y: number }[],
  awaySamples: { x: number; y: number }[],
  vw: number,
  vh: number,
  mode?: CalibrationMode,
): CalibrationData {
  const centerX = watchingSamples.reduce((s, p) => s + p.x, 0) / watchingSamples.length
  const centerY = watchingSamples.reduce((s, p) => s + p.y, 0) / watchingSamples.length

  const idealCX = vw / 2
  const idealCY = vh / 2

  const corrWatch = watchingSamples.map(p => ({
    x: p.x + idealCX - centerX,
    y: p.y + idealCY - centerY,
  }))

  const minCX = Math.min(...corrWatch.map(p => p.x))
  const maxCX = Math.max(...corrWatch.map(p => p.x))
  const minCY = Math.min(...corrWatch.map(p => p.y))
  const maxCY = Math.max(...corrWatch.map(p => p.y))

  const pad = 40
  let marginL = Math.max(20, minCX - pad)
  let marginR = Math.max(20, vw - maxCX - pad)
  let marginT = Math.max(20, minCY - pad)
  let marginB = Math.max(20, vh - maxCY - pad)

  if (awaySamples.length > 0) {
    const corrAway = awaySamples.map(p => ({
      x: p.x + idealCX - centerX,
      y: p.y + idealCY - centerY,
    }))

    const insideCount = corrAway.filter(p =>
      p.x >= marginL && p.x <= vw - marginR &&
      p.y >= marginT && p.y <= vh - marginB
    ).length

    if (insideCount > awaySamples.length * 0.2) {
      const minAX = Math.min(...corrAway.map(p => p.x))
      const maxAX = Math.max(...corrAway.map(p => p.x))
      const minAY = Math.min(...corrAway.map(p => p.y))
      const maxAY = Math.max(...corrAway.map(p => p.y))

      marginL = (minCX + minAX) / 2
      marginR = (vw - maxCX + vw - maxAX) / 2
      marginT = (minCY + minAY) / 2
      marginB = (vh - maxCY + vh - maxAY) / 2
    }
  }

  const data: CalibrationData = {
    centerX, centerY,
    marginLeft: Math.max(15, marginL),
    marginRight: Math.max(15, marginR),
    marginTop: Math.max(15, marginT),
    marginBottom: Math.max(15, marginB),
    calibratedAt: Date.now(),
    faceSize: _lastFaceSize > 0 ? _lastFaceSize : undefined,
  }
  saveCalibration(data, mode)
  return data
}

/** 将完整校准存储导出为 JSON 字符串（用于后端同步） */
export function exportCalibrationStore(): string {
  const store = getCalibrationStore()
  return JSON.stringify({ near: store.near, medium: store.medium, far: store.far })
}

/** 从 JSON 字符串导入校准存储（从后端同步） */
export function importCalibrationStore(json: string): boolean {
  try {
    const data = JSON.parse(json)
    if (!data || typeof data !== 'object') return false
    const store = getCalibrationStore()
    if (data.near) store.near = data.near
    if (data.medium) store.medium = data.medium
    if (data.far) store.far = data.far
    saveCalibrationStore(store)
    return true
  } catch { return false }
}

// ──────────────────── 自动距离检测 ────────────────────

/** 获取自学习偏移数据 */
function getLearningOffsets(): Record<string, LearningOffset> {
  try {
    const raw = localStorage.getItem(LEARNING_OFFSET_KEY)
    return raw ? JSON.parse(raw) : {}
  } catch { return {} }
}

/** 保存自学习偏移数据 */
function saveLearningOffsets(offsets: Record<string, LearningOffset>): void {
  try { localStorage.setItem(LEARNING_OFFSET_KEY, JSON.stringify(offsets)) } catch {}
}

/** 重置自学习数据 */
export function resetLearningOffsets(): void {
  try { localStorage.removeItem(LEARNING_OFFSET_KEY) } catch {}
}

/** 获取自学习总次数 */
export function getLearningTotalCount(): number {
  const offsets = getLearningOffsets()
  return Object.values(offsets).reduce((s, o) => s + o.count, 0)
}

/**
 * 用户点击"我在听课"时调用：将当前鼻尖位置纳入检测区域
 * 逐步扩展校准边距，让检测更贴合用户的真实行为
 */
export function reportSelfLearning(): boolean {
  const pos = getCurrentNosePos()
  if (!pos.x && !pos.y) return false

  const store = getCalibrationStore()
  const mode = store.activeMode
  const cal = store[mode]
  if (!cal) return false

  const idealCX = window.innerWidth / 2
  const idealCY = window.innerHeight / 2
  const cx = pos.x + idealCX - cal.centerX
  const cy = pos.y + idealCY - cal.centerY

  const offsets = getLearningOffsets()
  if (!offsets[mode]) offsets[mode] = { left: 0, right: 0, top: 0, bottom: 0, count: 0 }
  const off = offsets[mode]

  let changed = false

  // 如果鼻尖在当前有效区域的左侧，扩展左偏移
  const effectiveLeft = cal.marginLeft - off.left
  if (cx < effectiveLeft) {
    const need = Math.min(LEARNING_MAX_PX, effectiveLeft - cx + LEARNING_EXPAND_PX)
    if (need > off.left) { off.left = need; changed = true }
  }

  // 右侧
  const effectiveRight = cal.marginRight - off.right
  if (cx > window.innerWidth - effectiveRight) {
    const need = Math.min(LEARNING_MAX_PX, cx - (window.innerWidth - effectiveRight) + LEARNING_EXPAND_PX)
    if (need > off.right) { off.right = need; changed = true }
  }

  // 顶部
  const effectiveTop = cal.marginTop - off.top
  if (cy < effectiveTop) {
    const need = Math.min(LEARNING_MAX_PX, effectiveTop - cy + LEARNING_EXPAND_PX)
    if (need > off.top) { off.top = need; changed = true }
  }

  // 底部
  const effectiveBottom = cal.marginBottom - off.bottom
  if (cy > window.innerHeight - effectiveBottom) {
    const need = Math.min(LEARNING_MAX_PX, cy - (window.innerHeight - effectiveBottom) + LEARNING_EXPAND_PX)
    if (need > off.bottom) { off.bottom = need; changed = true }
  }

  if (changed) {
    off.count++
    offsets[mode] = off
    saveLearningOffsets(offsets)
    console.log(`[gaze] 自学习: mode=${mode} count=${off.count} L=${off.left} R=${off.right} T=${off.top} B=${off.bottom}`)
    // 立即将当前位置标记为"在看"，避免重复弹窗
    outFrames = 0
    _autoSwitchFrames = 0
  }

  return changed
}

/** 根据当前人脸宽度比自动选择最匹配的校准模式 */
function autoDetectCalibrationMode(): CalibrationMode | null {
  const store = getCalibrationStore()
  const available = CALIBRATION_MODES.filter(m => store[m]?.faceSize != null)
  if (available.length === 0) return null   // 没有带 faceSize 的校准

  // 找 faceSize 最接近当前值的模式
  let best = available[0]
  let bestDiff = Math.abs(_lastFaceSize - (store[best]!.faceSize ?? 0))
  for (let i = 1; i < available.length; i++) {
    const diff = Math.abs(_lastFaceSize - (store[available[i]]!.faceSize ?? 0))
    if (diff < bestDiff) {
      bestDiff = diff
      best = available[i]
    }
  }

  // 如果最佳模式与当前模式不同，累计帧数（防抖动）
  // 注意：此函数每10帧调用一次，所以要 +10 才能反映实际帧数
  if (best !== store.activeMode) {
    _autoSwitchFrames += 10
    if (_autoSwitchFrames >= AUTO_SWITCH_THRESHOLD) {
      _autoSwitchFrames = 0
      return best
    }
  } else {
    _autoSwitchFrames = 0
  }
  return null
}

// ──────────────────── 检测逻辑 ────────────────────

/** 判断鼻尖坐标是否在某组校准的看屏区域内（支持自学习偏移） */
function checkPosInCal(nx: number, ny: number, cal: CalibrationData, mode?: string): boolean {
  const idealCX = window.innerWidth / 2
  const idealCY = window.innerHeight / 2
  const cx = nx + idealCX - cal.centerX
  const cy = ny + idealCY - cal.centerY

  let mL = cal.marginLeft, mR = cal.marginRight
  let mT = cal.marginTop, mB = cal.marginBottom

  // 应用自学习偏移（如有）
  if (mode) {
    const offsets = getLearningOffsets()
    const off = offsets[mode]
    if (off) {
      mL = Math.max(15, mL - off.left)
      mR = Math.max(15, mR - off.right)
      mT = Math.max(15, mT - off.top)
      mB = Math.max(15, mB - off.bottom)
    }
  }

  return cx >= mL && cx <= window.innerWidth - mR &&
         cy >= mT && cy <= window.innerHeight - mB
}

function isInZone(nx: number, ny: number): boolean {
  // 1) 先试当前校准（最快路径）
  if (_calibration && checkPosInCal(nx, ny, _calibration, getActiveCalibrationMode())) return true

  // 2) 当前校准认为离开 → 试试其他距离的校准
  //    避免因距离切换导致的误判
  let hasAnyCal = _calibration != null
  const store = getCalibrationStore()
  for (const mode of CALIBRATION_MODES) {
    const cal = store[mode]
    if (cal) {
      hasAnyCal = true
      if (cal !== _calibration && checkPosInCal(nx, ny, cal, mode)) return true
    }
  }

  // 3) 有校准但都不匹配 → 真正离开
  if (hasAnyCal) return false

  // 4) 无任何校准 → 默认宽松逻辑
  const marginL = Math.min(80, window.innerWidth * 0.05)
  const marginR = Math.min(80, window.innerWidth * 0.05)
  const marginT = Math.min(200, window.innerHeight * 0.2)
  const marginB = Math.min(50, window.innerHeight * 0.03)
  return nx >= marginL && nx <= window.innerWidth - marginR &&
         ny >= marginT && ny <= window.innerHeight - marginB
}

export async function initGazeDetection(cb: GazeCallbacks): Promise<void> {
  if (running) return
  running = true
  logCount = 0
  _calModeCallback = cb.onCalibrationModeChange ?? null

  try {
    if (!navigator.mediaDevices?.getUserMedia) {
      console.log('[gaze] 浏览器不支持摄像头'); running = false; return
    }

    // 尽早触发模型加载（与摄像头枚举/视频初始化并行），减少主线程阻塞时间
    const wg = await loadWebgazer()
    if (!wg) { console.log('[gaze] webgazer not loaded'); running = false; return }
    const modelPromise = wg.getTracker().model

    const devices = await navigator.mediaDevices.enumerateDevices()
    const cams = devices.filter(d => d.kind === 'videoinput')
    console.log('[gaze] 摄像头数:', cams.length)
    if (cams.length === 0) { console.log('[gaze] 无摄像头'); running = false; return }

    let stream: MediaStream | null = null
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } })
    } catch (e) {
      console.log('[gaze] 标准 constraints 失败,尝试基本约束:', e)
      stream = await navigator.mediaDevices.getUserMedia({ video: true })
    }
    video = document.getElementById('gaze-cam-video') as HTMLVideoElement
    if (!video) {
      video = document.createElement('video')
      video.id = 'gaze-cam-video'
      video.setAttribute('playsinline', '')
      video.style.display = 'none'
    }
    video.srcObject = stream
    await video.play()

    canvas = document.createElement('canvas')
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    ctx = canvas.getContext('2d')

    // 此时模型加载可能已完成（与摄像头初始化并行），若未完成仍会等待但节省了大量时间
    faceModel = await modelPromise
    console.log('[gaze] model loaded')

    state = 'watching'; focusStartTime = Date.now(); focusLastTick = Date.now()
    focusWatchSec = 0; focusAwaySec = 0
    _calibration = getSavedCalibration()
    if (_calibration) console.log('[gaze] 已加载校准:', getActiveCalibrationMode(), _calibration)
    cb.onGazeChange('watching')
    const focusTimer = setInterval(() => {
      const now = Date.now()
      const delta = (now - focusLastTick) / 1000
      focusLastTick = now
      if (state === 'watching') focusWatchSec += delta
      else if (state === 'away' || state === 'noface') focusAwaySec += delta
      const total = focusWatchSec + focusAwaySec || 1
      cb.onFocusStats?.({ totalSec: Math.round((now - focusStartTime) / 1000), watchSec: Math.round(focusWatchSec), awaySec: Math.round(focusAwaySec), focusPct: Math.round(focusWatchSec / total * 100) })
    }, 2000)
    ;(window as any).__focusTimer = focusTimer
    loop(cb)
  } catch (e) {
    console.log('[gaze] init fail:', e)
    running = false
  }
}

async function loop(cb: GazeCallbacks) {
  if (!ctx || !canvas || !video || !faceModel) { running = false; return }

  try {
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    const predictions = await faceModel.estimateFaces(canvas)

    if (predictions.length > 0) {
      const mesh = predictions[0].scaledMesh || predictions[0].mesh
      if (mesh && mesh.length > 0) {
        const nose = mesh[1] || mesh[0]
        const rawNx = nose[0] * (window.innerWidth / canvas.width)
        const rawNy = nose[1] * (window.innerHeight / canvas.height)

        // EMA 平滑鼻尖坐标，减少抖动误判
        if (_emaNoseX === 0 && _emaNoseY === 0) {
          _emaNoseX = rawNx
          _emaNoseY = rawNy
        } else {
          _emaNoseX += (rawNx - _emaNoseX) * NOSE_EMA_ALPHA
          _emaNoseY += (rawNy - _emaNoseY) * NOSE_EMA_ALPHA
        }
        const nx = _emaNoseX
        const ny = _emaNoseY
        _lastNosePos = { x: rawNx, y: rawNy }  // 原始位置给校准采样用

        // 计算人脸宽度比（用于自动距离识别）
        const xs = mesh.map((p: number[]) => p[0])
        const faceW = Math.max(...xs) - Math.min(...xs)
        _lastFaceSize = faceW / canvas.width

        // 每 10 帧尝试自动检测校准模式
        if (logCount % 10 === 0) {
          const newMode = autoDetectCalibrationMode()
          if (newMode) {
            const store = getCalibrationStore()
            store.activeMode = newMode
            saveCalibrationStore(store)
            console.log('[gaze] 自动切换校准模式:', newMode, 'faceSize:', _lastFaceSize.toFixed(3))
            _calModeCallback?.(newMode)
          }
        }

        const inside = isInZone(nx, ny)

        logCount++
        if (logCount % 10 === 0) {
          cb.onDebug?.({
            noseX: Math.round(nx), noseY: Math.round(ny),
            inZone: inside, faceDetected: true, state, outFrames,
            faceSize: Math.round(_lastFaceSize * 1000) / 1000,
            currentMode: getActiveCalibrationMode(),
          })
        }

        if (inside) { outFrames = 0; setState('watching', cb) }
        else {
          outFrames++
          // 根据距离模式使用自适应阈值（远距离小动作多，更宽容）
          const mode = getActiveCalibrationMode()
          const threshold = AWAY_FRAME_THRESHOLDS[mode] || 10
          if (outFrames >= threshold) setState('away', cb)
        }
      }
    } else {
      outFrames++
      logCount++
      if (logCount % 10 === 0) cb.onDebug?.({ noseX:0, noseY:0, inZone:false, faceDetected:false, state, outFrames, faceSize: 0 })
      if (outFrames >= 10) setState('noface', cb)
    }
  } catch (e) { console.log('[gaze] loop err:', e) }

  animId = requestAnimationFrame(() => loop(cb))
}

function setState(s: GazeState, cb: GazeCallbacks) {
  if (s === state) return
  state = s; cb.onGazeChange(s)
  if (s === 'watching' || s === 'noface') {
    awayNotified = false
    if (awayTimer) { clearTimeout(awayTimer); awayTimer = null }
  } else if (s === 'away') {
    if (!awayNotified && !awayTimer) {
      awayTimer = setTimeout(() => { awayNotified = true; cb.onAway() }, 30000)
    }
  }
}

export function stopGazeDetection() {
  running = false; cancelAnimationFrame(animId)
  if (awayTimer) clearTimeout(awayTimer)
  if (video?.srcObject) (video.srcObject as MediaStream).getTracks().forEach(t => t.stop())
  try { clearInterval((window as any).__focusTimer) } catch {}
  video = null; canvas = null; ctx = null; faceModel = null
  outFrames = 0; state = 'off'
  focusWatchSec = 0; focusAwaySec = 0
  _calModeCallback = null
}
