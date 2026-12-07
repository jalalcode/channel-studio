import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import { useUi } from '../store/ui'

export const useMeta = () =>
  useQuery({ queryKey: ['meta'], queryFn: () => api('/api/meta').then((r) => r.data), staleTime: Infinity })

export const useStudio = () =>
  useQuery({ queryKey: ['studio'], queryFn: () => api('/api/studio').then((r) => r.data) })

export const useTexts = () =>
  useQuery({ queryKey: ['texts'], queryFn: () => api('/api/studio/texts').then((r) => r.data) })

export function usePatchStudio() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (patch) => api('/api/studio', { method: 'PATCH', body: patch }).then((r) => r.data),
    onSuccess: (data) => {
      qc.setQueryData(['studio'], data)
      qc.invalidateQueries({ queryKey: ['texts'] })
      qc.invalidateQueries({ queryKey: ['kinds-edit'] })
    },
  })
}

export const useVideos = () =>
  useQuery({
    queryKey: ['videos'],
    queryFn: () => api('/api/videos').then((r) => r.data),
    // poll while a voice/render job runs so the progress bar moves
    refetchInterval: (q) => (q.state.data?.some((v) => v.job.status === 'running') ? 1000 : false),
  })

function replaceVideo(qc, video) {
  qc.setQueryData(['videos'], (old = []) => {
    const i = old.findIndex((v) => v.id === video.id)
    if (i < 0) return [video, ...old]
    const next = old.slice()
    next[i] = video
    return next
  })
}

/** Generic action on one video: POST /api/videos/:id/:action, or PATCH/DELETE. */
export function useVideoAction() {
  const qc = useQueryClient()
  const showToast = useUi((s) => s.showToast)
  return useMutation({
    mutationFn: ({ id, action, method = 'POST', body }) =>
      api(action ? `/api/videos/${id}/${action}` : `/api/videos/${id}`, { method, body }),
    onSuccess: ({ data, message }, vars) => {
      if (vars.method === 'DELETE') {
        qc.setQueryData(['videos'], (old = []) => old.filter((v) => v.id !== data.id))
      } else {
        replaceVideo(qc, data)
      }
      // script, voice, template or video changes can all change the shot design or its timings
      qc.invalidateQueries({ queryKey: ['storyboard', data.id] })
      if (vars.toast !== false && message && vars.method !== 'PATCH') showToast(message)
      qc.invalidateQueries({ queryKey: ['texts'] })
    },
    onError: (err) => showToast(err.message),
  })
}

export function useCreateVideo() {
  const qc = useQueryClient()
  const { select, setFilter, showToast } = useUi.getState()
  return useMutation({
    mutationFn: ({ title, kind, format, mode = 'motion', genre = 'history' }) =>
      api('/api/videos', { method: 'POST', body: { title, kind, format, mode, genre } }).then((r) => r.data),
    onSuccess: (v) => {
      replaceVideo(qc, v)
      select(v.id)
      setFilter(-1)
      qc.invalidateQueries({ queryKey: ['texts'] })
    },
    onError: (err) => showToast(err.message),
  })
}

export function useAiIdeas() {
  const qc = useQueryClient()
  const { select, setFilter, showToast } = useUi.getState()
  return useMutation({
    mutationFn: ({ kind, format } = {}) =>
      api(`/api/ai/ideas?${new URLSearchParams({ ...(kind && { kind }), ...(format && { format }) })}`, { method: 'POST' }),
    onSuccess: ({ data, message }) => {
      qc.setQueryData(['videos'], (old = []) => [...data, ...old])
      if (data[0]) select(data[0].id)
      setFilter(-1)
      showToast(message)
    },
    onError: (err) => showToast(err.message),
  })
}

export function useAiScript() {
  const qc = useQueryClient()
  const showToast = useUi.getState().showToast
  return useMutation({
    mutationFn: (id) => api(`/api/ai/videos/${id}/script`, { method: 'POST' }),
    onSuccess: ({ data, message }) => {
      replaceVideo(qc, data)
      showToast(message)
    },
    onError: (err) => showToast(err.message),
  })
}
