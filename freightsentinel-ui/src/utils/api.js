export const API_BASE_URL = "http://localhost:8000/api/v1";

export function getAuthToken() {
    return localStorage.getItem("fs_auth_token");
}

export function setAuthToken(token) {
    localStorage.setItem("fs_auth_token", token);
}

export function clearAuthToken() {
    localStorage.removeItem("fs_auth_token");
}

export async function fetchWithAuth(url, options = {}) {
    const token = getAuthToken();
    const headers = {
        "Content-Type": "application/json",
        ...options.headers,
    };
    
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}${url}`, {
        ...options,
        headers
    });

    if (response.status === 401) {
        clearAuthToken();
        // Force reload to login screen
        window.location.reload();
    }

    return response;
}
