import React from 'react';
import { ExclamationTriangleIcon, InformationCircleIcon } from '@heroicons/react/24/solid';

export default function Alert({ type = 'info', message }) {
  if (!message) return null;

  const isError = type === 'error';
  
  return (
    <div 
      className={`p-4 rounded-lg border flex items-start gap-3 animate-fade-in ${
        isError 
          ? 'bg-red-50 border-red-200 text-red-800' 
          : 'bg-blue-50 border-blue-200 text-blue-800'
      }`}
      role="alert"
    >
      {isError ? (
        <ExclamationTriangleIcon className="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />
      ) : (
        <InformationCircleIcon className="h-5 w-5 text-blue-500 mt-0.5 flex-shrink-0" />
      )}
      <div className="text-sm font-medium leading-relaxed">
        {message}
      </div>
    </div>
  );
}