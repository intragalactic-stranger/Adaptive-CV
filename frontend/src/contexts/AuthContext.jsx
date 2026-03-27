import React, { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext(null);

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
};

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [isAuthenticated, setIsAuthenticated] = useState(false);

    useEffect(() => {
        checkAuth();
    }, []);

    const checkAuth = async () => {
        try {
            const res = await fetch('http://localhost:8000/auth/me', {
                credentials: 'include'
            });
            
            if (res.ok) {
                const userData = await res.json();
                setUser(userData);
                setIsAuthenticated(true);
            } else {
                setUser(null);
                setIsAuthenticated(false);
            }
        } catch (error) {
            console.error('Auth check failed:', error);
            setUser(null);
            setIsAuthenticated(false);
        } finally {
            setLoading(false);
        }
    };

    const loginWithMicrosoft = async () => {
        try {
            const res = await fetch('http://localhost:8000/auth/login/microsoft');
            const data = await res.json();
            window.location.href = data.auth_url;
        } catch (error) {
            console.error('Microsoft login failed:', error);
            throw error;
        }
    };

    const loginWithGoogle = async () => {
        try {
            const res = await fetch('http://localhost:8000/auth/login/google');
            const data = await res.json();
            window.location.href = data.auth_url;
        } catch (error) {
            console.error('Google login failed:', error);
            throw error;
        }
    };

    const logout = async () => {
        try {
            await fetch('http://localhost:8000/auth/logout', {
                method: 'POST',
                credentials: 'include'
            });
            
            setUser(null);
            setIsAuthenticated(false);
        } catch (error) {
            console.error('Logout failed:', error);
            throw error;
        }
    };

    const value = {
        user,
        loading,
        isAuthenticated,
        loginWithMicrosoft,
        loginWithGoogle,
        logout,
        checkAuth
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};
