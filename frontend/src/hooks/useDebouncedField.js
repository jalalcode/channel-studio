import { useEffect, useRef, useState } from 'react'

/** Local text state that saves after a pause, and follows server changes when idle. */
export function useDebouncedField(serverValue, save, delay = 600) {
  const [value, setValue] = useState(serverValue)
  const timer = useRef(null)
  const latest = useRef(save)
  useEffect(() => {
    latest.current = save
  })

  useEffect(() => {
    if (!timer.current) setValue(serverValue)
  }, [serverValue])

  useEffect(() => () => {
    if (timer.current) {
      clearTimeout(timer.current)
      timer.current = null
    }
  }, [])

  const onChange = (next) => {
    setValue(next)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      timer.current = null
      latest.current(next)
    }, delay)
  }
  return [value, onChange]
}
