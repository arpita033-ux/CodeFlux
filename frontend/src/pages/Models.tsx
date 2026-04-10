import React, { useState, useEffect } from 'react';
import { Brain, Upload, Trash2, Eye } from 'lucide-react';

interface Model {
  name: string;
  path: string;
  format: string;
  size: number;
}

interface ModelsData {
  vision: Model[];
  audio: Model[];
  vlm: Model[];
  llm: Model[];
}

export const Models: React.FC = () => {
  const [models, setModels] = useState<ModelsData>({
    vision: [],
    audio: [],
    vlm: [],
    llm: []
  });
  const [loading, setLoading] = useState(true);
  const [selectedType, setSelectedType] = useState<keyof ModelsData>('vision');

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const response = await fetch('/models');
        const data = await response.json();
        setModels(data.models);
      } catch (error) {
        console.error('Failed to fetch models:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchModels();
  }, []);

  const formatFileSize = (bytes: number) => {
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    if (bytes === 0) return '0 Bytes';
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-800">AI Models</h1>
        <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors">
          <Upload className="w-4 h-4" />
          <span>Upload Model</span>
        </button>
      </div>

      {/* Model Type Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-8">
          {(['vision', 'audio', 'vlm', 'llm'] as const).map((type) => (
            <button
              key={type}
              onClick={() => setSelectedType(type)}
              className={`py-2 px-1 border-b-2 font-medium text-sm ${
                selectedType === type
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              {type.toUpperCase()} ({models[type].length})
            </button>
          ))}
        </nav>
      </div>

      {/* Models Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {models[selectedType].map((model) => (
          <div key={model.name} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow">
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <Brain className="w-8 h-8 text-blue-600" />
                <span className="text-xs font-medium text-gray-500 bg-gray-100 px-2 py-1 rounded">
                  {model.format.toUpperCase()}
                </span>
              </div>
              
              <h3 className="text-lg font-semibold text-gray-800 mb-2">{model.name}</h3>
              <p className="text-sm text-gray-600 mb-4">
                Size: {formatFileSize(model.size)}
              </p>
              
              <div className="flex items-center justify-between text-xs text-gray-500 mb-4">
                <span>{selectedType.toUpperCase()}</span>
                <span>{model.path.split('/').pop()}</span>
              </div>
              
              <div className="flex space-x-2">
                <button className="flex-1 flex items-center justify-center space-x-1 px-3 py-2 bg-blue-600 text-white text-sm rounded hover:bg-blue-700 transition-colors">
                  <Eye className="w-4 h-4" />
                  <span>View</span>
                </button>
                <button className="flex-1 flex items-center justify-center space-x-1 px-3 py-2 bg-red-600 text-white text-sm rounded hover:bg-red-700 transition-colors">
                  <Trash2 className="w-4 h-4" />
                  <span>Delete</span>
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {models[selectedType].length === 0 && (
        <div className="text-center py-12">
          <Brain className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">No {selectedType} models</h3>
          <p className="text-gray-600 mb-4">
            Upload your first {selectedType} model to get started
          </p>
          <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors mx-auto">
            <Upload className="w-4 h-4" />
            <span>Upload Model</span>
          </button>
        </div>
      )}

      {/* Upload Area */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-800">Upload New Model</h2>
        </div>
        <div className="p-6">
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-gray-400 transition-colors">
            <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <p className="text-lg font-medium text-gray-900 mb-2">Drop model files here</p>
            <p className="text-sm text-gray-600 mb-4">
              Supports ONNX, TensorFlow Lite, and PyTorch formats
            </p>
            <button className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors">
              Select Files
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
