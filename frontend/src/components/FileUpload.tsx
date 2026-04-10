import React, { useState, useRef } from 'react';
import { Upload, X, FileVideo, FileImage, Music } from 'lucide-react';

interface FileUploadProps {
  onFileSelect: (file: File, type: 'image' | 'video' | 'audio') => void;
  acceptedTypes?: string;
}

export const FileUpload: React.FC<FileUploadProps> = ({ 
  onFileSelect, 
  acceptedTypes = 'image/*,video/*,audio/*' 
}) => {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  const handleFile = (file: File) => {
    setSelectedFile(file);
    
    const fileType = file.type;
    let type: 'image' | 'video' | 'audio' = 'image';
    
    if (fileType.startsWith('video/')) {
      type = 'video';
    } else if (fileType.startsWith('audio/')) {
      type = 'audio';
    }
    
    onFileSelect(file, type);
  };

  const removeFile = () => {
    setSelectedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const getFileIcon = () => {
    if (!selectedFile) return <Upload className="w-12 h-12 text-gray-400" />;
    
    const type = selectedFile.type;
    if (type.startsWith('video/')) return <FileVideo className="w-12 h-12 text-blue-500" />;
    if (type.startsWith('audio/')) return <Music className="w-12 h-12 text-purple-500" />;
    return <FileImage className="w-12 h-12 text-green-500" />;
  };

  return (
    <div className="w-full">
      <div
        className={`relative border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
          dragActive
            ? 'border-blue-500 bg-blue-50'
            : selectedFile
            ? 'border-green-500 bg-green-50'
            : 'border-gray-300 hover:border-gray-400'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          accept={acceptedTypes}
          onChange={handleChange}
        />
        
        <div className="flex flex-col items-center justify-center space-y-4">
          {getFileIcon()}
          
          {selectedFile ? (
            <div className="text-center">
              <p className="text-sm font-medium text-gray-900">{selectedFile.name}</p>
              <p className="text-xs text-gray-500">
                {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
              </p>
              <button
                onClick={removeFile}
                className="mt-2 flex items-center space-x-1 text-red-500 hover:text-red-600"
              >
                <X className="w-4 h-4" />
                <span className="text-sm">Remove</span>
              </button>
            </div>
          ) : (
            <div>
              <p className="text-sm text-gray-600 mb-2">
                Drag and drop your file here, or click to browse
              </p>
              <p className="text-xs text-gray-400">
                Supports images, videos, and audio files
              </p>
              <button
                onClick={() => fileInputRef.current?.click()}
                className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
              >
                Select File
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
