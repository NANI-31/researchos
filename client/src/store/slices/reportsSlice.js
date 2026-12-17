import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient } from '@/lib/apiClient'

export const fetchWorkspaceReports = createAsyncThunk(
  'reports/fetchByWorkspace',
  async (workspaceId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/workspaces/${workspaceId}/reports`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load reports.')
    }
  },
)

export const fetchReportDetail = createAsyncThunk(
  'reports/fetchDetail',
  async (reportId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/reports/${reportId}`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Report not found.')
    }
  },
)

export const verifyReport = createAsyncThunk(
  'reports/verify',
  async ({ reportId, status, note }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/reports/${reportId}/verify`, { status, note })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to verify report.')
    }
  },
)

const reportsSlice = createSlice({
  name: 'reports',
  initialState: {
    items: [],
    current: null,
    loading: false,
    verifying: false,
    error: null,
  },
  reducers: {
    clearReportError(state) {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchWorkspaceReports.fulfilled, (state, action) => {
        state.items = action.payload
      })
      .addCase(fetchReportDetail.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchReportDetail.fulfilled, (state, action) => {
        state.loading = false
        state.current = action.payload
      })
      .addCase(fetchReportDetail.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(verifyReport.pending, (state) => {
        state.verifying = true
        state.error = null
      })
      .addCase(verifyReport.fulfilled, (state, action) => {
        state.verifying = false
        if (!state.current) return
        state.current.verification_status = action.payload.verification_status
        state.current.versions = state.current.versions.map((v) =>
          v.id === action.payload.id ? action.payload : v,
        )
      })
      .addCase(verifyReport.rejected, (state, action) => {
        state.verifying = false
        state.error = action.payload
      })
  },
})

export const { clearReportError } = reportsSlice.actions
export default reportsSlice.reducer
