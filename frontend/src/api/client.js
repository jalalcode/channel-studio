// One HTTP client that unwraps the API envelope {success, data, error, message}.
const BASE = import.meta.env.VITE_API_URL || ''

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  let res
  try {
    res = await fetch(BASE + path, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('offline', 'تعذّر الاتصال بالخادم. هل الـ backend يعمل؟', 0)
  }
  let json = null
  try {
    json = await res.json()
  } catch {
    throw new ApiError('bad_response', 'رد غير متوقع من الخادم', res.status)
  }
  if (!json.success) throw new ApiError(json.error, json.message || 'حدث خطأ', res.status)
  return { data: json.data, message: json.message }
}

export const mediaUrl = (path) => (path ? BASE + path : null)
export const fileUrl = (name) => `${BASE}/api/studio/files/${encodeURIComponent(name)}`
export const kindsExportUrl = (ids = []) => `${BASE}/api/studio/kinds/export${ids.length ? `?ids=${ids.map(encodeURIComponent).join(',')}` : ''}`
