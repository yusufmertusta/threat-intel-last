import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';

const ThemeContext = createContext(null);

// Saat bazlı otomatik tema hesaplama
// 07:00 - 19:00: Light Mode
// 19:00 - 07:00: Dark Mode
const getAutoTheme = () => {
    const hour = new Date().getHours();
    return (hour >= 7 && hour < 19) ? 'light' : 'dark';
};

// localStorage key
const THEME_STORAGE_KEY = 'armadillo-theme-preference';

export const ThemeProvider = ({ children }) => {
    // localStorage'dan tema tercihini oku, yoksa 'dark' kullan
    const [theme, setThemeState] = useState(() => {
        const stored = localStorage.getItem(THEME_STORAGE_KEY);
        if (stored && ['light', 'dark', 'auto'].includes(stored)) {
            return stored;
        }
        return 'dark'; // Varsayılan: dark mode
    });

    // Gerçekte uygulanan tema (auto seçili ise saate göre hesaplanır)
    const [effectiveTheme, setEffectiveTheme] = useState(() => {
        const stored = localStorage.getItem(THEME_STORAGE_KEY);
        if (stored === 'auto') {
            return getAutoTheme();
        }
        return stored === 'light' ? 'light' : 'dark';
    });

    // Tema değiştirme fonksiyonu
    const setTheme = useCallback((newTheme) => {
        if (['light', 'dark', 'auto'].includes(newTheme)) {
            setThemeState(newTheme);
            localStorage.setItem(THEME_STORAGE_KEY, newTheme);
        }
    }, []);

    // Effective tema hesaplama
    const updateEffectiveTheme = useCallback(() => {
        if (theme === 'auto') {
            setEffectiveTheme(getAutoTheme());
        } else {
            setEffectiveTheme(theme);
        }
    }, [theme]);

    // Tema değiştiğinde effective temayı güncelle
    useEffect(() => {
        updateEffectiveTheme();
    }, [theme, updateEffectiveTheme]);

    // Auto modunda her dakika kontrol et (saat değişikliği için)
    useEffect(() => {
        if (theme !== 'auto') return;

        // Her dakika kontrol et
        const interval = setInterval(() => {
            updateEffectiveTheme();
        }, 60000); // 60 saniye

        return () => clearInterval(interval);
    }, [theme, updateEffectiveTheme]);

    // DOM'a data-theme attribute ekle
    useEffect(() => {
        document.documentElement.setAttribute('data-theme', effectiveTheme);

        // Ant Design için body class'ı da ekle
        document.body.classList.remove('theme-light', 'theme-dark');
        document.body.classList.add(`theme-${effectiveTheme}`);
    }, [effectiveTheme]);

    // Sistem tercihi değişikliğini dinle (opsiyonel)
    useEffect(() => {
        if (theme !== 'auto') return;

        const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
        const handleChange = () => {
            updateEffectiveTheme();
        };

        mediaQuery.addEventListener('change', handleChange);
        return () => mediaQuery.removeEventListener('change', handleChange);
    }, [theme, updateEffectiveTheme]);

    return (
        <ThemeContext.Provider value={{
            theme,           // Kullanıcının seçimi: 'light' | 'dark' | 'auto'
            effectiveTheme,  // Gerçekte uygulanan: 'light' | 'dark'
            setTheme,        // Tema değiştirme fonksiyonu
            isDark: effectiveTheme === 'dark',
            isLight: effectiveTheme === 'light',
            isAuto: theme === 'auto'
        }}>
            {children}
        </ThemeContext.Provider>
    );
};

export const useTheme = () => {
    const context = useContext(ThemeContext);
    if (!context) {
        throw new Error('useTheme must be used within a ThemeProvider');
    }
    return context;
};

export default ThemeContext;
