export const SUPPORTED_VIDEO_FORMATS = ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm']

export const VIDEO_MIME_TYPES: Record<string, string> = {
  '.mp4': 'video/mp4',
  '.avi': 'video/x-msvideo',
  '.mkv': 'video/x-matroska',
  '.mov': 'video/quicktime',
  '.wmv': 'video/x-ms-wmv',
  '.flv': 'video/x-flv',
  '.webm': 'video/webm'
}

export function getVideoMimeType(filename: string): string {
  const ext = getFileExtension(filename)
  return VIDEO_MIME_TYPES[ext] || 'video/mp4'
}

export function isVideoFile(filename: string): boolean {
  return SUPPORTED_VIDEO_FORMATS.includes(getFileExtension(filename))
}

function getFileExtension(filename: string): string {
  const lastDot = filename.lastIndexOf('.')
  if (lastDot === -1) return ''
  return filename.substring(lastDot).toLowerCase()
}

export function extractFolderName(filePath: string): string {
  const normalized = filePath.replace(/\\/g, '/')
  const parts = normalized.split('/').filter(Boolean)
  if (parts.length >= 2) return parts[parts.length - 2]
  return '未分类'
}