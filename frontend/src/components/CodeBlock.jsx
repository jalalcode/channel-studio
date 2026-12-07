import { Copy, Download } from 'lucide-react'
import { copyText } from '../lib/copy'
import { fileUrl } from '../api/client'

export default function CodeBlock({ title, text, file, ltrTitle = true, primary = false, children }) {
  return (
    <div>
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2.5">
        <h2 className="text-2xl font-bold" dir={ltrTitle ? 'ltr' : undefined}>{title}</h2>
        <div className="flex flex-wrap gap-2">
          <button className={`btn ${primary ? 'btn-pri' : ''}`} onClick={() => copyText(text || '')}>
            <Copy className="size-4" /> انسخ
          </button>
          {file && (
            <a className="btn no-underline" href={fileUrl(file)} download={file}>
              <Download className="size-4" /> نزّل
            </a>
          )}
        </div>
      </div>
      {children}
      <pre className="md-block">{text ?? '…'}</pre>
    </div>
  )
}
