import React, { useState, useEffect } from 'react';
import { Moon, Sun } from 'lucide-react';
import { LandingPage } from './components/landing';
import AuthView from './components/AuthView';
import DashboardView from './components/DashboardView';

function App() {
  const [currentView, setCurrentView] = useState('home');
  const [token, setToken] = useState(() => localStorage.getItem('token') || null);
  const [isDarkMode, setIsDarkMode] = useState(() => {
    return localStorage.getItem('theme') === 'dark' || 
      (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches);
  });

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('theme', 'light');
    }
  }, [isDarkMode]);

  const toggleDarkMode = () => setIsDarkMode(!isDarkMode);
  
  const handleLogin = (newToken) => {
    setToken(newToken);
    localStorage.setItem('token', newToken);
    setCurrentView('dashboard');
    window.scrollTo({ top: 0, behavior: 'instant' });
  };

  const handleLogout = () => {
    setToken(null);
    localStorage.removeItem('token');
    setCurrentView('home');
  };

  const navigateToDashboard = () => {
    window.scrollTo({ top: 0, behavior: 'instant' });
    if (token) {
      setCurrentView('dashboard');
    } else {
      setCurrentView('auth');
    }
  };

  const navigateToAuth = () => {
    window.scrollTo({ top: 0, behavior: 'instant' });
    setCurrentView('auth');
  };

  return (
    <div className="min-h-screen font-sans tracking-normal bg-slate-50 text-slate-800 dark:bg-navy-900 dark:text-slate-100 overflow-x-hidden transition-colors duration-300 ease-in-out relative">
      {/* Global Theme Toggle */}
      <button 
        onClick={toggleDarkMode} 
        className="fixed top-6 right-6 z-50 p-3 rounded-full bg-white dark:bg-slate-800 shadow-md border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:text-teal-600 dark:hover:text-teal-400 transition-all duration-300 hover:scale-105 active:scale-95"
        aria-label="Toggle dark mode"
      >
        {isDarkMode ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
      </button>

      {/* View Controller */}
      {currentView === 'home' && (
        <LandingPage onProceed={navigateToDashboard} onLogin={navigateToAuth} />
      )}
      {currentView === 'auth' && (
        <AuthView 
          onLoginSuccess={handleLogin}
          onBack={() => {
            window.scrollTo({ top: 0, behavior: 'instant' });
            setCurrentView('home');
          }}
        />
      )}
      {currentView === 'dashboard' && (
        <DashboardView 
          token={token}
          onLogout={handleLogout}
          onBack={() => {
            window.scrollTo({ top: 0, behavior: 'instant' });
            setCurrentView('home');
          }} 
        />
      )}
    </div>
  );
}

export default App;
