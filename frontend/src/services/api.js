
import axios from "axios";

// API base URL
// Uses the deployed backend URL when configured.
// Falls back to localhost during local development.
const api = axios.create({
    baseURL:
        import.meta.env.VITE_API_URL ||
        "http://127.0.0.1:8000",
});

// Compare localization algorithms
export const compareAlgorithms = async (networkData) => {
    const response = await api.post(
        "/localization/compare",
        networkData
    );

    return response.data;
};

// Download PDF or CSV report
export const downloadReport = async (format, payload) => {
    const response = await api.post(
        `/reports/${format}`,
        payload,
        {
            responseType: "blob",
        }
    );

    const blob = new Blob([response.data], {
        type:
            format === "pdf"
                ? "application/pdf"
                : "text/csv;charset=utf-8;",
    });

    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download =
        format === "pdf"
            ? "TwinLoc_Report.pdf"
            : "TwinLoc_Report.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.URL.revokeObjectURL(url);
};

export default api;
