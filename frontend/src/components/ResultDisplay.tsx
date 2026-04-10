import React from 'react';
import { CheckCircle, XCircle, AlertTriangle, Info } from 'lucide-react';

interface ResultDisplayProps {
  result: {
    is_fake: boolean;
    confidence: number;
    risk_level: 'low' | 'medium' | 'high';
    explanation: string;
  };
}

export const ResultDisplay: React.FC<ResultDisplayProps> = ({ result }) => {
  const getRiskColor = () => {
    switch (result.risk_level) {
      case 'low':
        return 'bg-green-100 text-green-800 border-green-300';
      case 'medium':
        return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      case 'high':
        return 'bg-red-100 text-red-800 border-red-300';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  const getIcon = () => {
    if (result.is_fake) {
      return <XCircle className="w-8 h-8 text-red-600" />;
    }
    return <CheckCircle className="w-8 h-8 text-green-600" />;
  };

  const confidencePercent = Math.round(result.confidence * 100);

  return (
    <div className="w-full">
      <div className="bg-white rounded-lg shadow-lg overflow-hidden">
        {/* Header */}
        <div className={`p-6 ${result.is_fake ? 'bg-red-50' : 'bg-green-50'}`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              {getIcon()}
              <div>
                <h3 className="text-2xl font-bold text-gray-900">
                  {result.is_fake ? 'Likely Fake' : 'Likely Real'}
                </h3>
                <p className="text-sm text-gray-600">
                  Risk Level: <span className={`font-semibold uppercase`}>{result.risk_level}</span>
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-600">Confidence</p>
              <p className="text-3xl font-bold text-gray-900">{confidencePercent}%</p>
            </div>
          </div>
        </div>

        {/* Confidence Bar */}
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-gray-700">Confidence Score</span>
            <span className="text-sm text-gray-600">{confidencePercent}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3">
            <div
              className={`h-3 rounded-full transition-all duration-500 ${
                result.is_fake ? 'bg-red-600' : 'bg-green-600'
              }`}
              style={{ width: `${confidencePercent}%` }}
            />
          </div>
        </div>

        {/* Risk Badge */}
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-5 h-5 text-yellow-600" />
            <span className="text-sm font-medium text-gray-700">Risk Assessment</span>
          </div>
          <div className="mt-2">
            <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium border ${getRiskColor()}`}>
              {result.risk_level.toUpperCase()} RISK
            </span>
          </div>
        </div>

        {/* Explanation */}
        <div className="px-6 py-4">
          <div className="flex items-center space-x-2 mb-2">
            <Info className="w-5 h-5 text-blue-600" />
            <span className="text-sm font-medium text-gray-700">Explanation</span>
          </div>
          <p className="text-sm text-gray-600 leading-relaxed">
            {result.explanation}
          </p>
        </div>
      </div>
    </div>
  );
};
