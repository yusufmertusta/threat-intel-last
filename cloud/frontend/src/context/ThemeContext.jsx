import React, { createContext, useContext, useState, useEffect } from 'react';

const ThemeContext = createContext();

const getAutoTheme = () => {
    const hour = new Date().getHours();
    return (hour >= 7 && hour < 19) ? 'light' : 'dark';
};

export const ThemeProvider = ({ children }) => {
    const [theme, setThemeState] = useState(() => {
        return localStorage.getItem('armadillo-theme-preference') || 'dark';
    });

    const [effectiveTheme, setEffectiveTheme] = useState(() => {
        const saved = localStorage.getItem('armadillo-theme-preference') || 'dark';
        return saved === 'auto' ? getAutoTheme() : saved;
    });

    const setTheme = (newTheme) => {
        setThemeState(newTheme);
        localStorage.setItem('armadillo-theme-preference', newTheme);
    };

    useEffect(() => {
        if (theme === 'auto') {
            setEffectiveTheme(getAutoTheme());
            const interval = setInterval(() => {
                setEffectiveTheme(getAutoTheme());
            }, 60000);
            return () => clearInterval(interval);
        } else {
            setEffectiveTheme(theme);
        }
    }, [theme]);

    useEffect(() => {
        document.documentElement.setAttribute('data-theme', effectiveTheme);
        document.body.classList.remove('theme-light', 'theme-dark');
        document.body.classList.add(`theme-${effectiveTheme}`);
    }, [effectiveTheme]);

    const value = {
        theme,
        effectiveTheme,
        setTheme,
        isDark: effectiveTheme === 'dark',
        isLight: effectiveTheme === 'light',
        isAuto: theme === 'auto',
    };

    return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
};

export const useTheme = () => useContext(ThemeContext);
