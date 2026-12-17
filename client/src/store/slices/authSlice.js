import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import {
  apiClient,
  readStoredSession,
  setAuthToken,
  writeStoredSession,
} from '@/lib/apiClient'

const savedSession = readStoredSession()
if (savedSession?.tokens?.access_token) {
  setAuthToken(savedSession.tokens.access_token)
}

export const registerOrg = createAsyncThunk(
  'auth/registerOrg',
  async (payload, { rejectWithValue }) => {
    try {
      const response = await apiClient.post('/auth/register', payload)
      writeStoredSession(response.data)
      setAuthToken(response.data?.tokens?.access_token)
      return response.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Registration failed.')
    }
  },
)

export const loginUser = createAsyncThunk(
  'auth/loginUser',
  async (payload, { rejectWithValue }) => {
    try {
      const response = await apiClient.post('/auth/login', payload)
      writeStoredSession(response.data)
      setAuthToken(response.data?.tokens?.access_token)
      return response.data
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || 'Invalid email or password.')
    }
  },
)

export const fetchCurrentSession = createAsyncThunk(
  'auth/fetchCurrentSession',
  async (_, { rejectWithValue }) => {
    try {
      const response = await apiClient.get('/auth/me')
      const stored = readStoredSession()
      if (stored) {
        writeStoredSession({
          ...stored,
          user: response.data.user,
          organization: response.data.organization,
        })
      }
      return response.data
    } catch (err) {
      writeStoredSession(null)
      setAuthToken(null)
      return rejectWithValue(err.response?.data?.detail || 'Session expired.')
    }
  },
)

export const logoutUser = createAsyncThunk('auth/logoutUser', async () => {
  try {
    await apiClient.post('/auth/logout')
  } catch {
    // Clear local session even if server call fails
  } finally {
    writeStoredSession(null)
    setAuthToken(null)
  }
})

const authSlice = createSlice({
  name: 'auth',
  initialState: {
    user: savedSession?.user || null,
    organization: savedSession?.organization || null,
    accessToken: savedSession?.tokens?.access_token || null,
    status: 'idle',
    error: null,
  },
  reducers: {
    clearAuthError(state) {
      state.error = null
    },
    forceLogout(state) {
      state.user = null
      state.organization = null
      state.accessToken = null
      state.status = 'idle'
      state.error = null
      writeStoredSession(null)
      setAuthToken(null)
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(registerOrg.pending, (state) => {
        state.status = 'loading'
        state.error = null
      })
      .addCase(registerOrg.fulfilled, (state, action) => {
        state.status = 'authenticated'
        state.user = action.payload.user
        state.organization = action.payload.organization
        state.accessToken = action.payload.tokens.access_token
      })
      .addCase(registerOrg.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.payload
      })
      .addCase(loginUser.pending, (state) => {
        state.status = 'loading'
        state.error = null
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.status = 'authenticated'
        state.user = action.payload.user
        state.organization = action.payload.organization
        state.accessToken = action.payload.tokens.access_token
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.payload
      })
      .addCase(fetchCurrentSession.fulfilled, (state, action) => {
        state.status = 'authenticated'
        state.user = action.payload.user
        state.organization = action.payload.organization
      })
      .addCase(fetchCurrentSession.rejected, (state) => {
        state.user = null
        state.organization = null
        state.accessToken = null
        state.status = 'idle'
      })
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null
        state.organization = null
        state.accessToken = null
        state.status = 'idle'
        state.error = null
      })
  },
})

export const { clearAuthError, forceLogout } = authSlice.actions
export default authSlice.reducer
