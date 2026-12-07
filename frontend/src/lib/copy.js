import { useUi } from '../store/ui'

export async function copyText(text) {
  const { showToast } = useUi.getState()
  try {
    await navigator.clipboard.writeText(text)
    showToast('تم النسخ')
  } catch {
    showToast('النسخ غير متاح هنا، حدّد النص وانسخه يدويًا')
  }
}
