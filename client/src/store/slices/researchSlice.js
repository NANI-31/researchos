import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient } from '@/lib/apiClient'

export const searchWorkspaceEvidence = createAsyncThunk(
  'research/searchEvidence',
  async ({ workspaceId, payload }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/workspaces/${workspaceId}/search`, payload)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Semantic search failed.')
    }
  },
)

export const fetchWorkspaceRuns = createAsyncThunk(
  'research/fetchRuns',
  async (workspaceId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/workspaces/${workspaceId}/runs`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load research runs.')
    }
  },
)

export const startResearchRun = createAsyncThunk(
  'research/startRun',
  async ({ workspaceId, question, useLlm = true }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/workspaces/${workspaceId}/runs`, {
        question: question || null,
        use_llm: useLlm,
      })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to launch research run.')
    }
  },
)

export const fetchRunDetail = createAsyncThunk(
  'research/fetchRunDetail',
  async (runId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/runs/${runId}`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load research run.')
    }
  },
)

export const verifyClaim = createAsyncThunk(
  'research/verifyClaim',
  async ({ claimId, status, note }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/claims/${claimId}/verify`, { status, note })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to verify claim.')
    }
  },
)

export const resolveContradiction = createAsyncThunk(
  'research/resolveContradiction',
  async ({ contradictionId, resolutionStatus, note }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/contradictions/${contradictionId}/resolve`, {
        resolution_status: resolutionStatus,
        note,
      })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to resolve contradiction.')
    }
  },
)

const researchSlice = createSlice({
  name: 'research',
  initialState: {
    searchResult: null,
    searching: false,
    runs: [],
    currentRun: null,
    loadingRun: false,
    launching: false,
    error: null,
  },
  reducers: {
    clearSearchResults(state) {
      state.searchResult = null
    },
    clearResearchError(state) {
      state.error = null
    },
    updateRunFromStream(state, action) {
      const data = action.payload
      if (!data || !state.currentRun || state.currentRun.id !== data.run_id) return
      state.currentRun = {
        ...state.currentRun,
        status: data.status ?? state.currentRun.status,
        current_stage: data.current_stage ?? state.currentRun.current_stage,
        subtopics: data.subtopics ?? state.currentRun.subtopics,
        coverage_score: data.coverage_score ?? state.currentRun.coverage_score,
        report_id: data.report_id ?? state.currentRun.report_id,
        stage_timings_ms: data.stage_timings_ms ?? state.currentRun.stage_timings_ms,
        error_message: data.error_message ?? state.currentRun.error_message,
      }
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(searchWorkspaceEvidence.pending, (state) => {
        state.searching = true
        state.error = null
      })
      .addCase(searchWorkspaceEvidence.fulfilled, (state, action) => {
        state.searching = false
        state.searchResult = action.payload
      })
      .addCase(searchWorkspaceEvidence.rejected, (state, action) => {
        state.searching = false
        state.error = action.payload
      })
      .addCase(fetchWorkspaceRuns.fulfilled, (state, action) => {
        state.runs = action.payload
      })
      .addCase(startResearchRun.pending, (state) => {
        state.launching = true
        state.error = null
      })
      .addCase(startResearchRun.fulfilled, (state, action) => {
        state.launching = false
        state.runs = [action.payload, ...state.runs]
      })
      .addCase(startResearchRun.rejected, (state, action) => {
        state.launching = false
        state.error = action.payload
      })
      .addCase(fetchRunDetail.pending, (state) => {
        if (!state.currentRun) state.loadingRun = true
        state.error = null
      })
      .addCase(fetchRunDetail.fulfilled, (state, action) => {
        state.loadingRun = false
        state.currentRun = action.payload
      })
      .addCase(fetchRunDetail.rejected, (state, action) => {
        state.loadingRun = false
        state.error = action.payload
      })
      .addCase(verifyClaim.fulfilled, (state, action) => {
        if (!state.currentRun?.claims) return
        state.currentRun.claims = state.currentRun.claims.map((c) =>
          c.id === action.payload.id ? action.payload : c,
        )
      })
      .addCase(resolveContradiction.fulfilled, (state, action) => {
        if (!state.currentRun?.contradictions) return
        state.currentRun.contradictions = state.currentRun.contradictions.map((c) =>
          c.id === action.payload.id ? action.payload : c,
        )
      })
  },
})

export const { clearSearchResults, clearResearchError, updateRunFromStream } =
  researchSlice.actions
export default researchSlice.reducer
