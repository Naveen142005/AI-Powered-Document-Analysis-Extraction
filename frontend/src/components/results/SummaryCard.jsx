import React from 'react';
import { DocumentTextIcon, SparklesIcon } from '@heroicons/react/24/outline';

export default function SummaryCard({ summary, sentiment }) {
  const getSentimentColors = (val) => {
    switch (val?.toLowerCase()) {
      case 'positive': return 'bg-emerald-50 text-emerald-700 border-emerald-200 shadow-emerald-100';
      case 'negative': return 'bg-rose-50 text-rose-700 border-rose-200 shadow-rose-100';
      default: return 'bg-slate-50 text-slate-700 border-slate-200 shadow-slate-100';
    }
  };

  return (
    <div className="bg-white/80 backdrop-blur-xl p-8 rounded-[2rem] shadow-xl shadow-slate-200/40 border border-white/60 relative overflow-hidden transition-all duration-300 hover:shadow-2xl hover:-translate-y-1">
      {/* Sleek gradient top border */}
      <div className="absolute top-0 left-0 w-full h-1.5 bg-gradient-to-r from-indigo-500 via-blue-500 to-indigo-500"></div>
      
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3 text-indigo-600">
          <div className="p-2 bg-indigo-50 rounded-xl">
            <DocumentTextIcon className="h-6 w-6" />
          </div>
          <h3 className="text-xl font-extrabold text-slate-900 tracking-tight">Executive Summary</h3>
        </div>
        
        {sentiment && (
          <span className={`px-4 py-1.5 text-sm font-bold rounded-full border flex items-center gap-2 shadow-sm ${getSentimentColors(sentiment)}`}>
            <SparklesIcon className="h-4 w-4" />
            {sentiment}
          </span>
        )}
      </div>
      
      <p className="text-slate-700 leading-relaxed text-lg font-medium">
        {summary || "No summary available for this document."}
      </p>
    </div>
  );
}