import { useEffect, useState } from 'react'
import Header from './components/Header'
import Toast from './components/Toast'
import ProducePage from './pages/ProducePage'
import ChannelPage from './pages/ChannelPage'
import TeamPage from './pages/TeamPage'
import CostPage from './pages/CostPage'

const PAGES = { produce: ProducePage, channel: ChannelPage, team: TeamPage, cost: CostPage }
const fromHash = () => (location.hash.slice(1) in PAGES ? location.hash.slice(1) : 'produce')

export default function App() {
  const [view, setView] = useState(fromHash)
  useEffect(() => {
    const on = () => setView(fromHash())
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  const Page = PAGES[view]
  return (
    <>
      <Header view={view} />
      <main>
        <Page />
      </main>
      <Toast />
    </>
  )
}
