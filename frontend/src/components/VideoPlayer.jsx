import { mediaUrl } from '../api/client'
import { useFormats } from './FormatPicker'

export default function VideoPlayer({ video, compact = false }) {
  const f = useFormats().byId[video.format]
  if (!video.video_url) return null
  const ratio = f ? f.width / f.height : 9 / 16
  // same height budget for every format: wide videos get wider players
  const maxW = Math.round((compact ? 390 : 530) * ratio)
  return (
    <div className="mx-auto my-3 overflow-hidden rounded-2xl border border-line bg-black" style={{ maxWidth: Math.min(maxW, 640) }}>
      <video
        key={video.video_url}
        src={`${mediaUrl(video.video_url)}#t=0.1`}
        controls
        playsInline
        preload="metadata"
        className="block w-full"
        style={{ aspectRatio: f ? `${f.width} / ${f.height}` : '9 / 16' }}
      />
    </div>
  )
}
