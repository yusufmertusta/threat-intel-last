import React, { createContext, useState, useContext, useEffect } from 'react';
import axios from 'axios';
import { OnPremService } from '../services/api'; // We might need a specific auth service

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(localStorage.getItem('token'));
    const [loading, setLoading] = useState(true);

    // Configure axios interceptor to add token
    useEffect(() => {
        if (token) {
            localStorage.setItem('token', token);
            // Note: You'll need to update api.js to use this token or set a global header here
            // For now, we'll assume api.js handles it or we set it globally
            // axios.defaults.headers.common['Authorization'] = `Bearer ${token}`; 
        } else {
            localStorage.removeItem('token');
            // delete axios.defaults.headers.common['Authorization'];
        }
        setLoading(false);
    }, [token]);

    const login = async (username, password) => {
        // Call the backend login endpoint
        // Use relative URL if no env var, so it works when served by backend
        const baseUrl = import.meta.env.VITE_API_URL || '';

        try {
            const params = new URLSearchParams();
            params.append('username', username);
            params.append('password', password);

            const response = await axios.post(`${baseUrl}/api/auth/token`, params, {
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
            });

            const { access_token } = response.data;
            setToken(access_token);
            setUser({ username }); // In a real app, decode the token to get user info
            return true;
        } catch (error) {
            console.error("Login error:", error);
            throw new Error(error.response?.data?.detail || 'Login failed');
        }
    };

    const logout = () => {
        setToken(null);
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, token, login, logout, loading }}>
            {!loading && children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext);
