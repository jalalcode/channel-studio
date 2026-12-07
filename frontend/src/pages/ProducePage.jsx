import { useEffect } from 'react'
import { useVideos } from '../hooks/useApi'
import { useUi } from '../store/ui'
import Rail from '../components/Rail'
import VideoList from '../components/VideoList'
import VideoDetail from '../components/VideoDetail'

export default function ProducePage() {
  const { data: videos = [], isLoading, error } = useVideos()
  const { selectedId, select } = useUi()
  const current = videos.find((v) => v.id === selectedId)

  useEffect(() => {
    if (!current && videos.length) select(videos[0].id)
  }, [current, videos, select])

  return (
    <section>
      <Rail videos={videos} current={current} />
      <div className="px-[max(4vw,16px)] py-[clamp(20px,3vw,40px)]">
        <div className="mx-auto grid max-w-[1240px] items-start gap-[22px] min-[821px]:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          {error ? (
            <p className="card text-ember">{error.message}</p>
          ) : (
            <VideoList videos={videos} />
          )}
          {current ? (
            <VideoDetail key={current.id} video={current} videos={videos} />
          ) : (
            <div className="card text-mute">{isLoading ? 'يحمّل…' : 'اختر فيديو من القائمة أو أضف فكرة جديدة.'}</div>
          )}
        </div>
      </div>
    </section>
  )
}
