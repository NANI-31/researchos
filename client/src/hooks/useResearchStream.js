import { useEffect, useRef } from 'react'
import { useDispatch } from 'react-redux'
import { streamSseGet } from '@/lib/sseClient'
import { fetchRunDetail, updateRunFromStream } from '@/store/slices/researchSlice'

export function useResearchStream(runId, status) {
  const dispatch = useDispatch()
  const abortRef = useRef(null)

  const isTerminal = status === 'completed' || status === 'failed'

  useEffect(() => {
    if (!runId || isTerminal) return undefined

    const controller = new AbortController()
    abortRef.current = controller
    let cancelled = false

    const startStream = async () => {
      try {
        await streamSseGet(`/runs/${runId}/stream`, {
          signal: controller.signal,
          onEvent: (eventName, data) => {
            if (cancelled) return
            if (eventName === 'stage' || eventName === 'done' || eventName === 'error') {
              dispatch(updateRunFromStream(data))
            }
            if (eventName === 'done' || eventName === 'error') {
              dispatch(fetchRunDetail(runId))
            }
          },
        })
      } catch (err) {
        if (!cancelled && err.name !== 'AbortError') {
          dispatch(fetchRunDetail(runId))
        }
      }
    }

    startStream()

    const fallbackTimer = window.setInterval(() => {
      if (!cancelled) {
        dispatch(fetchRunDetail(runId))
      }
    }, 3500)

    return () => {
      cancelled = true
      window.clearInterval(fallbackTimer)
      controller.abort()
      abortRef.current = null
    }
  }, [dispatch, isTerminal, runId])
}
