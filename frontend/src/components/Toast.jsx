import { AnimatePresence, motion } from 'framer-motion'
import { useUi } from '../store/ui'

export default function Toast() {
  const { toast, hideToast } = useUi()
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex justify-center">
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 12 }}
            className="pointer-events-auto flex w-full max-w-[460px] items-center justify-between gap-2.5 rounded-xl bg-[#1d1714] px-3.5 py-2.5 text-[#f3ece6] shadow-[0_8px_30px_#0006]"
          >
            <span>{toast.text}</span>
            {toast.undo && (
              <button
                className="btn min-h-9 border-[#4a3a2e] bg-transparent text-[#ffc21a]"
                onClick={() => {
                  toast.undo()
                  hideToast()
                }}
              >
                تراجع
              </button>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
