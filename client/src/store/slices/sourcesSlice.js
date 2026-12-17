import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { apiClient } from '@/lib/apiClient'

export const fetchWorkspaceSources = createAsyncThunk(
  'sources/fetchByWorkspace',
  async (workspaceId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/workspaces/${workspaceId}/sources`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load sources.')
    }
  },
)

export const uploadPdfSource = createAsyncThunk(
  'sources/uploadPdf',
  async ({ workspaceId, file }, { rejectWithValue }) => {
    try {
      const formData = new FormData()
      formData.append('file', file)
      const res = await apiClient.post(`/workspaces/${workspaceId}/sources/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'PDF upload failed.')
    }
  },
)

export const ingestUrlSource = createAsyncThunk(
  'sources/ingestUrl',
  async ({ workspaceId, url, title }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/workspaces/${workspaceId}/sources/url`, {
        url,
        title: title || null,
      })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'URL ingestion failed.')
    }
  },
)

export const searchAcademicConnectors = createAsyncThunk(
  'sources/searchAcademic',
  async ({ q, provider = 'all', limit = 5 }, { rejectWithValue }) => {
    try {
      const res = await apiClient.get('/connectors/search', {
        params: { q, provider, limit },
      })
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Academic connector search failed.')
    }
  },
)

export const importAcademicSource = createAsyncThunk(
  'sources/importAcademic',
  async ({ workspaceId, item }, { rejectWithValue }) => {
    try {
      const res = await apiClient.post(`/workspaces/${workspaceId}/sources/import`, item)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Academic import failed.')
    }
  },
)

export const fetchSourceChunks = createAsyncThunk(
  'sources/fetchChunks',
  async (sourceId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/sources/${sourceId}/chunks`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to load source chunks.')
    }
  },
)

export const pollIngestionTask = createAsyncThunk(
  'sources/pollTask',
  async (taskId, { rejectWithValue }) => {
    try {
      const res = await apiClient.get(`/tasks/${taskId}`)
      return res.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to poll task.')
    }
  },
)

export const deleteSource = createAsyncThunk(
  'sources/delete',
  async (sourceId, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/sources/${sourceId}`)
      return sourceId
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Failed to delete source.')
    }
  },
)

const sourcesSlice = createSlice({
  name: 'sources',
  initialState: {
    items: [],
    chunks: [],
    chunksLoading: false,
    loading: false,
    ingesting: false,
    connectorResults: [],
    connectorSearching: false,
    importingId: null,
    tasksBySourceId: {},
    error: null,
  },
  reducers: {
    clearSourcesError(state) {
      state.error = null
    },
    clearSourceChunks(state) {
      state.chunks = []
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchWorkspaceSources.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchWorkspaceSources.fulfilled, (state, action) => {
        state.loading = false
        state.items = action.payload
      })
      .addCase(fetchWorkspaceSources.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload
      })
      .addCase(uploadPdfSource.pending, (state) => {
        state.ingesting = true
        state.error = null
      })
      .addCase(uploadPdfSource.fulfilled, (state, action) => {
        state.ingesting = false
        state.items = [action.payload.source, ...state.items]
        state.tasksBySourceId[action.payload.source.id] = action.payload.task
      })
      .addCase(uploadPdfSource.rejected, (state, action) => {
        state.ingesting = false
        state.error = action.payload
      })
      .addCase(ingestUrlSource.pending, (state) => {
        state.ingesting = true
        state.error = null
      })
      .addCase(ingestUrlSource.fulfilled, (state, action) => {
        state.ingesting = false
        state.items = [action.payload.source, ...state.items]
        state.tasksBySourceId[action.payload.source.id] = action.payload.task
      })
      .addCase(ingestUrlSource.rejected, (state, action) => {
        state.ingesting = false
        state.error = action.payload
      })
      .addCase(searchAcademicConnectors.pending, (state) => {
        state.connectorSearching = true
        state.error = null
      })
      .addCase(searchAcademicConnectors.fulfilled, (state, action) => {
        state.connectorSearching = false
        state.connectorResults = action.payload
      })
      .addCase(searchAcademicConnectors.rejected, (state, action) => {
        state.connectorSearching = false
        state.error = action.payload
      })
      .addCase(importAcademicSource.pending, (state, action) => {
        state.importingId = action.meta.arg.item.external_id
        state.error = null
      })
      .addCase(importAcademicSource.fulfilled, (state, action) => {
        state.importingId = null
        state.items = [action.payload.source, ...state.items]
        state.tasksBySourceId[action.payload.source.id] = action.payload.task
      })
      .addCase(importAcademicSource.rejected, (state, action) => {
        state.importingId = null
        state.error = action.payload
      })
      .addCase(fetchSourceChunks.pending, (state) => {
        state.chunksLoading = true
      })
      .addCase(fetchSourceChunks.fulfilled, (state, action) => {
        state.chunksLoading = false
        state.chunks = action.payload
      })
      .addCase(fetchSourceChunks.rejected, (state, action) => {
        state.chunksLoading = false
        state.error = action.payload
      })
      .addCase(pollIngestionTask.fulfilled, (state, action) => {
        state.tasksBySourceId[action.payload.source_id] = action.payload
      })
      .addCase(deleteSource.fulfilled, (state, action) => {
        state.items = state.items.filter((item) => item.id !== action.payload)
      })
  },
})

export const { clearSourcesError, clearSourceChunks } = sourcesSlice.actions
export default sourcesSlice.reducer
