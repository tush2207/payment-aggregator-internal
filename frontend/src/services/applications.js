import ApiUrls from '&src/services/apiUrls';
import { getMethod, postMethod, putMethod, deleteMethod } from '&src/services/axiosConfig';

const applicationServices = {
  //  Get all applications
  getAllApplications: async ({ zoneId, page, search, status, stage, category, createdAt, financialYear, month, startDate, endDate, pageSize, branchId, regionId, exportType, userRole, config } = {}) => {
    try {
      const response = await getMethod(ApiUrls.GET_ALL_APPLICATIONS(zoneId, page, search, status, category, createdAt, financialYear, month, startDate, endDate, pageSize, branchId, regionId, exportType, userRole, stage), config);

      if (response && response.data) {
        const mapApp = (app) => {
          if (!app) return app;
          return {
            ...app,
            isProjectionAdded: Boolean(app.isProjectionAdded) || app.status === "projectionadded",
            isAggregatorAdded: Boolean(app.isAggregatorAdded) || app.status === "quoterequested",
            isMarkUpAddedCO: Boolean(app.isMarkUpAddedCO) || app.status === "markupadded",
            isQuoteAcceptRO: Boolean(app.isQuoteAcceptRO) || app.status === "quoteaccepted",
            isFinalApproved: Boolean(app.isFinalApproved) || app.status === "finalapproved"
          };
        };

        if (Array.isArray(response.data.data)) {
          response.data.data = response.data.data.map(mapApp);
        } else if (Array.isArray(response.data)) {
          response.data = response.data.map(mapApp);
        }
      }
      return response;
    } catch (error) {
      console.error(`Error in ${ApiUrls.GET_ALL_APPLICATIONS}:`, error);
      throw error;
    }
  },

  //  Get application by ID
  getApplicationById: async (applicationId, config) => {
    try {
      const response = await getMethod(ApiUrls.GET_APPLICATION_BY_ID(applicationId), config);
      if (response && response.data) {
        const mapApp = (app) => {
          if (!app) return app;
          return {
            ...app,
            isProjectionAdded: Boolean(app.isProjectionAdded) || app.status === "projectionadded",
            isAggregatorAdded: Boolean(app.isAggregatorAdded) || app.status === "quoterequested",
            isMarkUpAddedCO: Boolean(app.isMarkUpAddedCO) || app.status === "markupadded",
            isQuoteAcceptRO: Boolean(app.isQuoteAcceptRO) || app.status === "quoteaccepted",
            isFinalApproved: Boolean(app.isFinalApproved) || app.status === "finalapproved"
          };
        };

        if (response.data.data) {
          response.data.data = mapApp(response.data.data);
        } else {
          response.data = mapApp(response.data);
        }
      }
      return response;
    } catch (error) {
      console.error(`Error in ${ApiUrls.GET_APPLICATION_BY_ID(applicationId)}:`, error);
      throw error;
    }
  },

  //  Add new application
  addApplication: async (data, config) => {
    try {
      return await postMethod(ApiUrls.ADD_APPLICATION, data, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.ADD_APPLICATION}:`, error);
      throw error;
    }
  },

  //  Update application
  updateApplication: async (applicationId, data, config) => {
    try {
      return await putMethod(ApiUrls.UPDATE_APPLICATION(applicationId), data, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.UPDATE_APPLICATION(applicationId)}:`, error);
      throw error;
    }
  },

  //  Delete application
  deleteApplication: async (applicationId, config) => {
    try {
      return await deleteMethod(ApiUrls.DELETE_APPLICATION(applicationId), config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.DELETE_APPLICATION(applicationId)}:`, error);
      throw error;
    }
  },

  //  Upload file
  uploadFile: async (file, config) => {
    try {
      const formData = file;
      return await postMethod(ApiUrls.UPLOAD_FILE, formData, {
        ...config,
        headers: { "Content-Type": "multipart/form-data" },
      });
    } catch (error) {
      console.error(`Error in ${ApiUrls.UPLOAD_FILE}:`, error);
      throw error;
    }
  },

  //  Shared helper for query/ticket attachment uploads
  uploadAttachmentFile: async (file, config) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await applicationServices.uploadFile(formData, config);
    const fileId = res?.data?.fileId || res?.data?.data?.fileId || null;
    const url =
      res?.data?.url ||
      res?.data?.fileUrl ||
      (fileId ? `/api/files/download/${fileId}` : null);
    return { fileId, name: file.name, url, size: file.size };
  },

  //  Download file
  downloadFile: async (filename, config) => {
    try {
      const response = await getMethod(ApiUrls.DOWNLOAD_FILE(filename), {
        ...config,
        responseType: "blob",
      });
      return response;
    } catch (error) {
      console.error(`Error in ${ApiUrls.DOWNLOAD_FILE(filename)}:`, error);
      throw error;
    }
  },

  //  Delete file
  deleteFile: async (fileId, config) => {
    try {
      return await deleteMethod(ApiUrls.DELETE_FILE(fileId), config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.DELETE_FILE(fileId)}:`, error);
      throw error;
    }
  },

  generatePO: async (applicationId, aggregatorId, data, config = {}) => {
    try {
      console.log(applicationId, aggregatorId, data, config, 'generatePO');
      const mergedConfig = {
        ...(typeof config === 'object' ? config : {}),
        responseType: "blob",
      };
      const response = await getMethod(ApiUrls.GENERATE_PO(applicationId, aggregatorId), mergedConfig);
      return response;
    } catch (error) {
      console.error(`Error in ${ApiUrls.GENERATE_PO(applicationId, aggregatorId)}:`, error);
      throw error;
    }
  },

  //  Get stage counts and KPI metrics
  getStageMetrics: async (params = {}, config) => {
    try {
      const queryParams = new URLSearchParams();
      if (params.zoneId) queryParams.append('zoneId', params.zoneId);
      if (params.branchId) queryParams.append('branchId', params.branchId);
      if (params.regionId) queryParams.append('regionId', params.regionId);
      if (params.userRole) queryParams.append('userRole', params.userRole);
      if (params.financialYear && params.financialYear !== 'all') queryParams.append('financialYear', params.financialYear);
      if (params.month !== undefined && params.month !== null && params.month !== 'all') queryParams.append('month', params.month);
      if (params.startDate) queryParams.append('startDate', params.startDate);
      if (params.endDate) queryParams.append('endDate', params.endDate);
      if (params.search && params.search.trim()) queryParams.append('search', params.search.trim());

      const q = queryParams.toString();
      const url = q ? `${ApiUrls.GET_STAGE_METRICS}?${q}` : ApiUrls.GET_STAGE_METRICS;
      return await getMethod(url, config);
    } catch (error) {
      console.error('Error in getStageMetrics:', error);
      throw error;
    }
  },

  //  Download Editable Sanction Letter (.docx)
  generateSanctionLetter: async (applicationId, config) => {
    try {
      const response = await getMethod(ApiUrls.GENERATE_SANCTION_LETTER(applicationId), {
        ...config,
        responseType: "blob",
      });
      return response;
    } catch (error) {
      console.error(`Error in ${ApiUrls.GENERATE_SANCTION_LETTER(applicationId)}:`, error);
      throw error;
    }
  },

  //  Resend PO Email to Finalized Aggregator
  resendPOEmail: async (applicationId, config) => {
    try {
      return await postMethod(ApiUrls.RESEND_PO_EMAIL(applicationId), {}, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.RESEND_PO_EMAIL(applicationId)}:`, error);
      throw error;
    }
  },

  //  Mark single notification as read
  markNotificationRead: async (notifId, config) => {
    try {
      return await putMethod(ApiUrls.MARK_NOTIFICATION_READ(notifId), {}, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.MARK_NOTIFICATION_READ(notifId)}:`, error);
    }
  },

  //  Mark all notifications as read
  markAllNotificationsRead: async (params, config) => {
    try {
      return await postMethod(ApiUrls.MARK_ALL_NOTIFICATIONS_READ, {}, { params, ...config });
    } catch (error) {
      console.error(`Error in ${ApiUrls.MARK_ALL_NOTIFICATIONS_READ}:`, error);
    }
  },

  //  Request quote negotiation
  requestNegotiation: async (applicationId, data, config) => {
    try {
      return await postMethod(ApiUrls.REQUEST_QUOTE_NEGOTIATION(applicationId), data, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.REQUEST_QUOTE_NEGOTIATION(applicationId)}:`, error);
      throw error;
    }
  },

  // ---------------- QA & Testing Database Management ----------------
  getQATablesSummary: async (config) => {
    try {
      return await getMethod(ApiUrls.QA_TABLES_SUMMARY, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.QA_TABLES_SUMMARY}:`, error);
      throw error;
    }
  },

  truncateQATable: async (tableName, config) => {
    try {
      return await deleteMethod(ApiUrls.QA_TRUNCATE_TABLE(tableName), config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.QA_TRUNCATE_TABLE(tableName)}:`, error);
      throw error;
    }
  },

  wipeAllQAApplications: async (config) => {
    try {
      return await deleteMethod(ApiUrls.QA_WIPE_ALL_APPLICATIONS, config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.QA_WIPE_ALL_APPLICATIONS}:`, error);
      throw error;
    }
  },

  forceDeleteQAApplication: async (applicationId, config) => {
    try {
      return await deleteMethod(ApiUrls.QA_FORCE_DELETE_APPLICATION(applicationId), config);
    } catch (error) {
      console.error(`Error in ${ApiUrls.QA_FORCE_DELETE_APPLICATION(applicationId)}:`, error);
      throw error;
    }
  },

};

export default applicationServices;

