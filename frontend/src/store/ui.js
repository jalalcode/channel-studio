import { create } from 'zustand'

let toastTimer
export const useUi = create((set, get) => ({
  selectedId: null,
  filter: -1,
  kind: 'explainer', // template for new ideas
  format: 'vertical', // format for new ideas
  toast: null, // {text, undo?: fn}
  select: (id) => set({ selectedId: id }),
  setFilter: (f) => set({ filter: f }),
  setKind: (k) => set({ kind: k }),
  setFormat: (f) => set({ format: f }),
  showToast: (text, undo) => {
    clearTimeout(toastTimer)
    set({ toast: { text, undo } })
    toastTimer = setTimeout(() => get().hideToast(), undo ? 7000 : 2800)
  },
  hideToast: () => set({ toast: null }),
}))
