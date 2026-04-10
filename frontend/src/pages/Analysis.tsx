import React, { useState } from 'react';
import { FileUpload } from '../components/FileUpload';
import { CameraScan } from '../components/CameraScan';
import { ResultDisplay } from '../components/ResultDisplay';
import { Upload, Camera, Loader2, AlertCircle } from 'lucide-react';
import axios from 'axios';

interface AnalysisResult {
  is_fake: boolean;
  confidence: number;
  risk_level: 'low' | 'medium' | 'high';
  explanation: string;
}

export const Analysis: React.FC = () => {
  const [mode, setMode] = useState<'upload' | 'camera'>('upload');
  const [file, setFile] = useState<File | null>(null);
  const [fileType, setFileType] = useState<'image' | 'video' | 'audio'>('image');
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileSelect = (selectedFile: File, type: 'image' | 'video' | 'audio') => {
    setFile(selectedFile);
    setFileType(type);
    setResult(null);
    setError(null);
  };

  const handleCameraCapture = async (imageBlob: Blob) => {
    const imageFile = new File([imageBlob], 'camera_capture.jpg', { type: 'image/jpeg' });
    setFile(imageFile);
    setFileType('image');
    await analyzeFile(imageFile, 'image');
  };

  const analyzeFile = async (fileToAnalyze: File, type: 'image' | 'video' | 'audio') => {
    setIsScanning(true);
    setError(null);
    setResult(null);

    const formData = new FormData();
    
    if (type === 'image') {
      formData.append('image', fileToAnalyze);
    } else if (type === 'video') {
      formData.append('video', fileToAnalyze);
    } else if (type === 'audio') {
      formData.append('audio', fileToAnalyze);
    }
    
    formData.append('use_llm', 'true');

    try {
      // Use the full agent pipeline endpoint
      const response = await axios.post('/analyze/full', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        timeout: 60000, // 60 second timeout
      });

      const data = response.data;
      
      if (data.status === 'completed' && data.pipeline_result) {
        const actionResult = data.pipeline_result.action;
        const reasoningResult = data.pipeline_result.reasoning;
        
        setResult({
          is_fake: actionResult.is_fake,
          confidence: actionResult.confidence,
          risk_level: actionResult.risk_level,
          explanation: actionResult.recommendation || reasoningResult.explanation,
        });
      } else {
        throw new Error('Analysis failed');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Analysis failed. Please try again.');
      console.error('Analysis error:', err);
    } finally {
      setIsScanning(false);
    }
  };

  const handleAnalyze = () => {
    if (file) {
      analyzeFile(file, fileType);
    }
  };

  const handleReset = () => {
    setFile(null);
    setResult(null);
    setError(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-800">Deepfake Analysis</h1>
      </div>

      {/* Mode Selection */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex space-x-4">
          <button
            onClick={() => setMode('upload')}
            className={`flex items-center space-x-2 px-6 py-3 rounded-lg transition-colors ${
              mode === 'upload'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Upload className="w-5 h-5" />
            <span>Upload File</span>
          </button>
          <button
            onClick={() => setMode('camera')}
            className={`flex items-center space-x-2 px-6 py-3 rounded-lg transition-colors ${
              mode === 'camera'
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Camera className="w-5 h-5" />
            <span>Live Camera</span>
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Section */}
        <div className="space-y-4">
          {mode === 'upload' ? (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-800 mb-4">Upload File</h2>
              <FileUpload onFileSelect={handleFileSelect} />
              
              {file && !result && !isScanning && (
                <div className="mt-4">
                  <button
                    onClick={handleAnalyze}
                    className="w-full flex items-center justify-center space-x-2 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                  >
                    <span>Analyze</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-800 mb-4">Live Camera Scan</h2>
              <CameraScan onCapture={handleCameraCapture} isScanning={isScanning} />
            </div>
          )}

          {/* Loading State */}
          {isScanning && (
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex flex-col items-center justify-center space-y-4">
                <Loader2 className="w-12 h-12 text-blue-600 animate-spin" />
                <div className="text-center">
                  <p className="text-lg font-medium text-gray-900">Analyzing...</p>
                  <p className="text-sm text-gray-600">
                    Running agent pipeline: Perception → Analysis → Reasoning → Action
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Error State */}
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-6">
              <div className="flex items-start space-x-3">
                <AlertCircle className="w-6 h-6 text-red-600 flex-shrink-0 mt-0.5" />
                <div>
                  <h3 className="text-lg font-semibold text-red-900">Analysis Failed</h3>
                  <p className="text-sm text-red-700 mt-1">{error}</p>
                  <button
                    onClick={handleReset}
                    className="mt-3 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors text-sm"
                  >
                    Try Again
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Result Section */}
        <div className="space-y-4">
          {result ? (
            <>
              <ResultDisplay result={result} />
              <button
                onClick={handleReset}
                className="w-full px-6 py-3 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors"
              >
                Analyze Another File
              </button>
            </>
          ) : (
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex flex-col items-center justify-center h-64 text-center">
                <div className="bg-gray-100 rounded-full p-4 mb-4">
                  <Upload className="w-8 h-8 text-gray-400" />
                </div>
                <p className="text-gray-600">Upload a file or use camera scan to see results</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
