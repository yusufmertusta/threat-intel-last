import axios from 'axios';

// Create axios instances for On-Prem and Cloud APIs
// Using environment variables for production deployment

// On-Prem API (Default Port 9000)
const onPremApi = axios.create({
    baseURL: import.meta.env.VITE_ONPREM_API_URL || '',
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json',
    }
});

// Cloud API (Default Port 9001 -> 9000 for local)
const cloudApi = axios.create({
    baseURL: '/api', // Hardcoded to relative path to avoid env var issues
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json',
    }
});

// Add Request Interceptors to attach token
const addTokenInterceptor = (instance) => {
    instance.interceptors.request.use(
        (config) => {
            const token = localStorage.getItem('token');
            if (token) {
                config.headers['Authorization'] = `Bearer ${token}`;
            }
            return config;
        },
        (error) => Promise.reject(error)
    );
};

addTokenInterceptor(onPremApi);
addTokenInterceptor(cloudApi);

// Add Response Interceptor to handle 401s
const add401Interceptor = (instance) => {
    instance.interceptors.response.use(
        (response) => response,
        (error) => {
            if (error.response && error.response.status === 401) {
                // Clear token and redirect to login
                localStorage.removeItem('token');
                window.location.href = '/login';
            }
            return Promise.reject(error);
        }
    );
};

add401Interceptor(onPremApi);
add401Interceptor(cloudApi);

// --- On-Prem Services ---

export const OnPremService = {
    getStats: async () => {
        const response = await onPremApi.get('/dashboard/stats');
        return response.data;
    },

    getChartData: async (chartType) => {
        const response = await onPremApi.get(`/dashboard/charts/${chartType}`);
        return response.data;
    },

    getTopAttacks: async () => {
        const response = await onPremApi.get('/dashboard/top_attacks');
        return response.data;
    },

    getSettings: async () => {
        const response = await onPremApi.get('/settings');
        return response.data;
    },

    updateSettings: async (settings) => {
        const response = await onPremApi.post('/settings', settings);
        return response.data;
    },

    getCustomLists: async () => {
        const response = await onPremApi.get('/lists/custom');
        return response.data;
    },

    addCustomListItem: async (item) => {
        const response = await onPremApi.post('/lists/custom', item);
        return response.data;
    },

    deleteCustomListItem: async (itemId) => {
        const response = await onPremApi.delete(`/lists/custom/${itemId}`);
        return response.data;
    },

    getThreatLogs: async (params = {}) => {
        const response = await onPremApi.get('/logs/threats', { params });
        return response.data;
    },

    triggerSync: async () => {
        const response = await onPremApi.post('/sync');
        return response.data;
    },

    // Smart List Rules (ThreatLog filters)
    getThreatLogRules: async () => {
        const response = await onPremApi.get('/lists/rules');
        return response.data;
    },

    createThreatLogRule: async (ruleData) => {
        const response = await onPremApi.post('/lists/rules', ruleData);
        return response.data;
    },

    getThreatLogRuleWithLogs: async (ruleId) => {
        const response = await onPremApi.get(`/lists/rules/${ruleId}`);
        return response.data;
    },

    toggleThreatRuleBlocking: async (ruleId, isBlocking) => {
        const response = await onPremApi.put(`/lists/rules/${ruleId}/blocking`, null, {
            params: { is_blocking: isBlocking }
        });
        return response.data;
    },

    deleteThreatLogRule: async (ruleId) => {
        const response = await onPremApi.delete(`/lists/rules/${ruleId}`);
        return response.data;
    }
};

// --- Cloud Services ---

export const CloudService = {
    getStats: async () => {
        const response = await cloudApi.get('/dashboard/stats');
        return response.data;
    },

    getChartData: async (chartType) => {
        const response = await cloudApi.get(`/dashboard/charts/${chartType}`);
        return response.data;
    },

    getExportData: async () => {
        const response = await cloudApi.get('/intelligence/export');
        return response.data;
    },

    getFalsePositives: async () => {
        const response = await cloudApi.get('/false-positive');
        return response.data;
    },

    reportFalsePositive: async (report) => {
        const response = await cloudApi.post('/false-positive', report);
        return response.data;
    },

    updateFalsePositiveStatus: async (id, status, notes) => {
        const response = await cloudApi.put(`/false-positive/${id}/status`, null, {
            params: { status, admin_notes: notes }
        });
        return response.data;
    },

    getOSINTSources: async () => {
        const response = await cloudApi.get('/osint/sources');
        return response.data;
    },

    getCustomLists: async () => {
        const response = await cloudApi.get('/lists/custom');
        return response.data;
    },

    getEDLStatus: async () => {
        try {
            const response = await cloudApi.get('/edl/status');
            console.log("EDL Request URL:", response.config.url, "Base:", response.config.baseURL);
            return response.data;
        } catch (error) {
            console.error("EDL Request Failed:", error.config?.url, error);
            throw error;
        }
    },

    addCustomListItem: async (item) => {
        const response = await cloudApi.post('/lists/custom', item);
        return response.data;
    },

    deleteCustomListItem: async (itemId) => {
        const response = await cloudApi.delete(`/lists/custom/${itemId}`);
        return response.data;
    },

    approveCustomListItem: async (itemId) => {
        const response = await cloudApi.post(`/lists/custom/${itemId}/approve`);
        return response.data;
    },

    rejectCustomListItem: async (itemId) => {
        const response = await cloudApi.post(`/lists/custom/${itemId}/reject`);
        return response.data;
    },

    getIOCs: async (params = {}) => {
        const response = await cloudApi.get('/iocs', { params });
        return response.data;
    },

    deleteIOC: async (iocId) => {
        const response = await cloudApi.delete(`/iocs/${iocId}`);
        return response.data;
    },

    exportIOCsCSV: async (params = {}) => {
        const response = await cloudApi.get('/iocs/export/csv', {
            params,
            responseType: 'blob'
        });
        // Trigger download
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', 'iocs_export.csv');
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
    },

    exportIOCsJSON: async (params = {}) => {
        const response = await cloudApi.get('/iocs/export/json', {
            params,
            responseType: 'blob'
        });
        // Trigger download
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', 'iocs_export.json');
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
    },

    exportIOCsTXT: async (params = {}) => {
        const response = await cloudApi.get('/iocs/export/txt', {
            params,
            responseType: 'blob'
        });
        // Trigger download
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', 'iocs_export.txt');
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.URL.revokeObjectURL(url);
    },

    // Custom List Rules (Dynamic Smart Lists)
    getCustomListRules: async () => {
        const response = await cloudApi.get('/lists/rules');
        return response.data;
    },

    createCustomListRule: async (ruleData) => {
        const response = await cloudApi.post('/lists/rules', ruleData);
        return response.data;
    },

    getCustomListRuleWithIOCs: async (ruleId) => {
        const response = await cloudApi.get(`/lists/rules/${ruleId}`);
        return response.data;
    },

    toggleRuleBlocking: async (ruleId, isBlocking) => {
        const response = await cloudApi.put(`/lists/rules/${ruleId}/blocking`, null, {
            params: { is_blocking: isBlocking }
        });
        return response.data;
    },

    deleteCustomListRule: async (ruleId) => {
        const response = await cloudApi.delete(`/lists/rules/${ruleId}`);
        return response.data;
    },

    // IP Import
    importIPs: async (ips, listType, description) => {
        const response = await cloudApi.post('/lists/import', {
            ips,
            list_type: listType,
            description
        });
        return response.data;
    },

    importCustomListFile: async (formData) => {
        const response = await cloudApi.post('/lists/import/file', formData, {
            headers: {
                'Content-Type': undefined
            }
        });
        return response.data;
    },

    // Quarantine
    getQuarantinedIOCs: async (reviewed = false) => {
        const response = await cloudApi.get('/quarantine/', {
            params: { reviewed }
        });
        return response.data;
    },

    getQuarantineStats: async () => {
        const response = await cloudApi.get('/quarantine/stats');
        return response.data;
    },

    approveQuarantinedIOC: async (id) => {
        const response = await cloudApi.post(`/quarantine/${id}/approve`);
        return response.data;
    },

    rejectQuarantinedIOC: async (id) => {
        const response = await cloudApi.post(`/quarantine/${id}/reject`);
        return response.data;
    }
};

// Default export for direct axios access
export default {
    onPrem: onPremApi,
    cloud: cloudApi
};

// Direct function exports for OnPrem compatibility
export const getThreatLogs = async (params = {}) => {
    const response = await onPremApi.get('/logs/threats', { params });
    return response.data?.logs || response.data || [];
};

export const reportFalsePositive = async (report) => {
    const response = await onPremApi.post('/false-positive', report);
    return response.data;
};
