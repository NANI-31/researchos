import { configureStore } from '@reduxjs/toolkit'
import authReducer from '@/store/slices/authSlice'
import reportsReducer from '@/store/slices/reportsSlice'
import researchReducer from '@/store/slices/researchSlice'
import sourcesReducer from '@/store/slices/sourcesSlice'
import workspacesReducer from '@/store/slices/workspacesSlice'

export const store = configureStore({
  reducer: {
    auth: authReducer,
    workspaces: workspacesReducer,
    sources: sourcesReducer,
    research: researchReducer,
    reports: reportsReducer,
  },
})
