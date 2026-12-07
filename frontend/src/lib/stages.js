export const STATIONS = ['فكرة', 'سكربت', 'اعتماد', 'صوت', 'رندر', 'جدولة']
export const STAGE_NAMES = [...STATIONS, 'مجدول']
export const STAGE_COLOR = ['text-ember', 'text-ember', 'text-amber', 'text-violet', 'text-amber', 'text-teal', 'text-teal']
export const PLATFORMS = ['TikTok', 'YouTube Shorts', 'Instagram Reels']
export const today = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
