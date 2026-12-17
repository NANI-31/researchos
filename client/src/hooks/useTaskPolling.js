import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchWorkspaceSources, pollIngestionTask } from '@/store/slices/sourcesSlice'

export function useTaskPolling(workspaceId, intervalMs = 1800) {
  const dispatch = useDispatch()
  const tasksBySourceId = useSelector((state) => state.sources.tasksBySourceId)

  const activeTaskIds = Object.values(tasksBySourceId)
    .filter((task) => task.status === 'queued' || task.status === 'running')
    .map((task) => task.id)

  const activeKey = activeTaskIds.join(',')

  useEffect(() => {
    if (!workspaceId || !activeKey) return undefined
    const ids = activeKey.split(',')

    const timer = window.setInterval(async () => {
      for (const taskId of ids) {
        const res = await dispatch(pollIngestionTask(taskId))
        const status = res.payload?.status
        if (status === 'completed' || status === 'failed') {
          dispatch(fetchWorkspaceSources(workspaceId))
        }
      }
    }, intervalMs)

    return () => window.clearInterval(timer)
  }, [activeKey, dispatch, intervalMs, workspaceId])
}
