import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient } from '@/lib/apiClient'

export const fetchWorkspaces = createAsyncThunk(
  'workspaces/fetchAll',
  async (statusFilter = '', { rejectWithValue }) => {
    try {
      const params = statusFilter ? { status: statusFilter } : {}
      const res = await apiClient.get('/workspaces', { params })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load workspaces.')
    }
  },
)

export const createWorkspace = createAsyncThunk(
  'workspaces/create',
  async (payload, { rejectWithValue }) => {
    try {
      const res = await apiClient.post('/workspaces', payload)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to create workspace.')
    }
  },
)

export const fetchWorkspaceDetail = createAsyncThunk(
  'workspaces/fetchDetail',
  async (workspaceId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/workspaces/${workspaceId}`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Workspace not found.')
    }
  },
)

const workspacesSlice = createSlice({
  name: 'workspaces',
  initialState: {
    items: [],
    current: null,
    loading: false,
    creating: false,
    error: null,
  },
  reducers: {
    clearWorkspaceError(state) {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchWorkspaces.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchWorkspaces.fulfilled, (state, action) => {
        state.loading = false
        state.items = action.payload
      })
      .addCase(fetchWorkspaces.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(createWorkspace.pending, (state) => {
        state.creating = true
        state.error = null
      })
      .addCase(createWorkspace.fulfilled, (state, action) => {
        state.creating = false
        state.items = [action.payload, ...state.items]
      })
      .addCase(createWorkspace.rejected, (state, action) => {
        state.creating = false
        state.error = action.payload
      })
      .addCase(fetchWorkspaceDetail.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchWorkspaceDetail.fulfilled, (state, action) => {
        state.loading = false
        state.current = action.payload
      })
      .addCase(fetchWorkspaceDetail.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
  },
})

export const { clearWorkspaceError } = workspacesSlice.actions
export default workspacesSlice.reducer
