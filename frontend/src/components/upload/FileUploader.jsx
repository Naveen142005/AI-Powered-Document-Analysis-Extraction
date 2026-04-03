import React, { useState, useRef, useCallback } from 'react';
import { 
  CloudArrowUpIcon, 
  DocumentIcon, 
  PhotoIcon,
  XMarkIcon 
} from '@heroicons/react/24/outline';
import Alert from '../ui/Alert';

export default function FileUploader({ onFileSelect, isLoading }) {
  const [isDragging, setIsDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  // Allowed file types based on your FastAPI backend
  const ALLOWED_TYPES = {
    'application/pdf': 'PDF',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'DOCX',
    'image/jpeg': 'Image',
    'image/png': 'Image',
    'image/webp': 'Image'
  };

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isLoading) setIsDragging(true);
  }, [isLoading]);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const validateAndProcessFile = (file) => {
    setError(null);
    if (!file) return;

    // Edge case: File is too large (e.g., > 10MB)
    if (file.size > 10 * 1024 * 1024) {
      setError('File size must be less than 10MB.');
      return;
    }

    // Edge case: Invalid file type
    const isDocx = file.name.endsWith('.docx');
    if (!ALLOWED_TYPES[file.type] && !isDocx) {
      setError('Invalid file type. Please upload a PDF, DOCX, or Image.');
      return;
    }

    setSelectedFile(file);
    onFileSelect(file); // Send it up to the parent App component
  };

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    
    if (isLoading) return;

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      validateAndProcessFile(files[0]);
    }
  }, [isLoading]);

  const handleFileInput = (e) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      validateAndProcessFile(files[0]);
    }
  };

  const clearFile = () => {
    setSelectedFile(null);
    setError(null);
    onFileSelect(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  // Determine which icon to show for the selected file
  const getFileIcon = () => {
    if (!selectedFile) return <DocumentIcon className="h-8 w-8 text-primary-500" />;
    if (selectedFile.type.includes('image')) return <PhotoIcon className="h-8 w-8 text-primary-500" />;
    return <DocumentIcon className="h-8 w-8 text-primary-500" />;
  };

  // ... keep all the javascript logic above exactly the same ...
  return (
    <div className="w-full">
      {error && <div className="mb-4"><Alert type="error" message={error} /></div>}

      <div 
        className={`relative w-full rounded-[2rem] border-2 border-dashed transition-all duration-300 ease-out backdrop-blur-md overflow-hidden
          ${isLoading ? 'opacity-60 cursor-not-allowed bg-slate-50/50' : 'cursor-pointer hover:bg-white/80 hover:border-indigo-400 hover:shadow-[0_8px_30px_rgb(0,0,0,0.04)]'}
          ${isDragging ? 'border-indigo-500 bg-indigo-50/80 scale-[1.02] shadow-[0_0_40px_rgba(99,102,241,0.15)]' : 'border-slate-300 bg-white/60'}
          ${selectedFile ? 'border-indigo-300 bg-white/90 shadow-xl' : ''}
        `}
        onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}
        onClick={() => !isLoading && !selectedFile && fileInputRef.current?.click()}
        role="button" tabIndex={0}
      >
        <input type="file" ref={fileInputRef} onChange={handleFileInput} className="hidden" accept=".pdf,.docx,image/jpeg,image/png,image/webp" disabled={isLoading} />

        <div className="p-10 md:p-14 flex flex-col items-center justify-center text-center">
          {selectedFile ? (
            <div className="flex flex-col items-center animate-fade-in">
              <div className="h-20 w-20 bg-indigo-50 rounded-full flex items-center justify-center mb-5 shadow-inner border border-indigo-100">
                {getFileIcon()}
              </div>
              <p className="text-xl font-bold text-slate-800 mb-1">{selectedFile.name}</p>
              <p className="text-sm text-slate-500 mb-6 font-medium bg-slate-100 px-3 py-1 rounded-full">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
              {!isLoading && (
                <button onClick={(e) => { e.stopPropagation(); clearFile(); }} className="flex items-center gap-2 text-sm font-bold text-red-600 hover:text-white bg-red-50 hover:bg-red-500 px-6 py-2.5 rounded-full transition-all duration-200 shadow-sm">
                  <XMarkIcon className="h-4 w-4" /> Remove File
                </button>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center">
              <div className="h-20 w-20 bg-white rounded-full flex items-center justify-center mb-6 shadow-sm border border-slate-100">
                <CloudArrowUpIcon className={`h-10 w-10 transition-colors duration-300 ${isDragging ? 'text-indigo-600' : 'text-indigo-400'}`} />
              </div>
              <h3 className="text-2xl font-bold text-slate-800 mb-3">Click to upload or drag & drop</h3>
              <p className="text-base text-slate-500 font-medium">PDF, DOCX, PNG, or JPG. Maximum 10MB.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}