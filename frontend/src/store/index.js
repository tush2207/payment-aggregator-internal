import { configureStore } from "@reduxjs/toolkit";
import applicationFlowReducer from '&src/store/applicationFlowSlice';

export const store = configureStore({
  reducer: {
    applicationFlow: applicationFlowReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: false,
    }),
});

export default store;
