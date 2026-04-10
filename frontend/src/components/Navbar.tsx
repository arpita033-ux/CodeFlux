import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Brain, Cpu, Database, Settings, Activity, Scan } from 'lucide-react';

export const Navbar: React.FC = () => {
  const location = useLocation();
  
  const navItems = [
    { path: '/', label: 'Dashboard', icon: Activity },
    { path: '/analysis', label: 'Analysis', icon: Scan },
    { path: '/models', label: 'Models', icon: Brain },
    { path: '/agents', label: 'Agents', icon: Cpu },
    { path: '/settings', label: 'Settings', icon: Settings },
  ];

  return (
    <nav className="bg-white shadow-lg border-b border-gray-200">
      <div className="container mx-auto px-4">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-2">
            <Database className="w-8 h-8 text-blue-600" />
            <span className="text-xl font-bold text-gray-800">Sentinel X Omega</span>
          </div>
          
          <div className="flex space-x-1">
            {navItems.map(({ path, label, icon: Icon }) => (
              <Link
                key={path}
                to={path}
                className={`flex items-center space-x-2 px-4 py-2 rounded-md transition-colors ${
                  location.pathname === path
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{label}</span>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </nav>
  );
};
