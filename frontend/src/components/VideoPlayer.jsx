import { mediaUrl } from '../api/client'

export default function VideoPlayer({ video, compact = false }) {
  if (!video.video_url) return null
  return (
    <div className={`mx-auto my-3 overflow-hidden rounded-2xl border border-line bg-black ${compact ? 'max-w-[220px]' : 'max-w-[300px]'}`}>
      <video
        key={video.video_url}
        src={`${mediaUrl(video.video_url)}#t=0.1`}
        controls
        playsInline
        preload="metadata"
        className="block aspect-[9/16] w-full"
      />
    </div>
  )
}
