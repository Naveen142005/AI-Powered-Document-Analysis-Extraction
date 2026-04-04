import React, { useState, useRef, useEffect } from 'react';
import FileUploader from './components/upload/FileUploader';
import SummaryCard from './components/results/SummaryCard';
import EntityList from './components/results/EntityList';
import Alert from './components/ui/Alert';
import { TagIcon } from '@heroicons/react/24/outline';

export default function App() {
  const [isLoading, setIsLoading] = useState(false);
  const [isTakingLonger, setIsTakingLonger] = useState(false); // NEW STATE
  const [progress, setProgress] = useState(0); 
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  
  const resultsRef = useRef(null);

  useEffect(() => {
    let timer;
    if (isLoading) {
      setProgress(0);
      timer = setInterval(() => {
        setProgress((oldProgress) => {
          if (oldProgress >= 95) return 95;
          const increment = oldProgress < 50 ? 15 : oldProgress < 80 ? 5 : 2;
          return Math.min(oldProgress + increment, 95);
        });
      }, 500); 
    }
    return () => clearInterval(timer);
  }, [isLoading]);

  useEffect(() => {
    if (result && !isLoading && resultsRef.current) {
      setTimeout(() => {
        resultsRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
    }
  }, [result, isLoading]);

  const toBase64 = (file) => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
  });

  const handleFileSelect = async (file) => {
    if (!file) { setResult(null); setError(null); return; }
    
    setIsLoading(true); 
    setIsTakingLonger(false); // Reset patience message
    setError(null); 
    setResult(null);

    // ⏲️ Start the 25-second patience timer
    const patienceTimer = setTimeout(() => {
      setIsTakingLonger(true);
    }, 25000);

    try {
      const base64Full = await toBase64(file);
      const base64Data = base64Full.split(',')[1];

      let fileType = "pdf";
      if (file.type.includes("image")) fileType = "image";
      if (file.name.endsWith(".docx")) fileType = "docx";

      const response = await fetch("https://ai-powered-document-analysis-extraction-1-oy7j.onrender.com/api/document-analyze", {
        method: "POST",
        headers: { 
          "Content-Type": "application/json", 
          "x-api-key": import.meta.env.VITE_BACKEND_API_KEY 
        },
        body: JSON.stringify({ fileName: file.name, fileType, fileBase64: base64Data })
      });

      const data = await response.json();
      if (data.status === "error") throw new Error(data.error_message);
      
      setResult(data);
      setProgress(100);
      
      setTimeout(() => {
        setIsLoading(false);
      }, 400);

    } catch (err) {
      setError(err.message || "Failed to connect to the analysis engine.");
      setIsLoading(false);
    } finally {
      // 🛑 Clean up the timer regardless of success or failure
      clearTimeout(patienceTimer);
      setIsTakingLonger(false);
    }
  };

  return (
    <div className="min-h-screen p-4 md:p-8 flex flex-col items-center bg-[#fafcff] relative overflow-hidden font-sans text-slate-800">
      
      <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-indigo-200 rounded-full mix-blend-multiply filter blur-[80px] opacity-50 animate-pulse"></div>
      <div className="absolute top-[20%] right-[-10%] w-[400px] h-[400px] bg-blue-200 rounded-full mix-blend-multiply filter blur-[80px] opacity-50 animate-pulse" style={{ animationDelay: '2s' }}></div>

      <header className="text-center mb-12 mt-12 max-w-3xl z-10 animate-fade-in relative">
        <div className="inline-block mb-4 px-4 py-1.5 rounded-full border border-indigo-100 bg-indigo-50/50 text-indigo-600 text-sm font-semibold shadow-sm backdrop-blur-sm">
          Built by Naveen Kumar M
        </div>
        <h1 className="text-5xl md:text-6xl font-extrabold tracking-tight mb-6 bg-clip-text text-transparent bg-gradient-to-r from-indigo-600 via-blue-600 to-indigo-800 drop-shadow-sm">
          AI Document Intelligence
        </h1>
        <p className="text-slate-500 text-lg md:text-xl font-medium max-w-2xl mx-auto leading-relaxed">
          Securely extract insights, entities, and summaries from your documents instantly using advanced vision models.
        </p>
      </header>

      <main className="w-full max-w-5xl flex flex-col items-center z-10">
        
        <section className="w-full max-w-2xl mb-12">
          <FileUploader onFileSelect={handleFileSelect} isLoading={isLoading} />
        </section>

        {error && <div className="w-full max-w-2xl mb-8"><Alert type="error" message={error} /></div>}

        {isLoading && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-md animate-fade-in">
            <div className="bg-white/90 backdrop-blur-xl p-10 md:p-14 rounded-[2.5rem] shadow-2xl border border-white flex flex-col w-full max-w-md transform transition-all duration-300">
              
              <div className="flex justify-between items-end mb-4">
                <h3 className="text-xl font-extrabold text-slate-800 tracking-tight">Extracting Intelligence</h3>
                <span className="text-indigo-600 font-bold text-lg">{progress}%</span>
              </div>

              <div className="w-full bg-slate-100 rounded-full h-3 mb-6 overflow-hidden shadow-inner border border-slate-200/50">
                <div 
                  className="bg-gradient-to-r from-blue-500 to-indigo-600 h-3 rounded-full transition-all duration-300 ease-out relative"
                  style={{ width: `${progress}%` }}
                >
                  <div className="absolute top-0 left-0 right-0 bottom-0 bg-white/20 rounded-full animate-pulse"></div>
                </div>
              </div>

              <p className="text-slate-500 font-medium text-sm text-center">
                {isTakingLonger ? (
                   <span className="text-amber-600 animate-pulse font-semibold">
                     Server is waking up. Almost there...
                   </span>
                ) : (
                  progress < 40 ? "Reading document layout..." : 
                  progress < 80 ? "Running pipelines..." : 
                  "LLM synthesizing entities..."
                )}
              </p>

            </div>
          </div>
        )}

        {result && !isLoading && (
          <section ref={resultsRef} className="w-full grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-slide-up pb-16 pt-4">
            <div className="md:col-span-full">
              <SummaryCard summary={result.summary} sentiment={result.sentiment} />
            </div>
            {Object.entries(result.entities || {}).map(([categoryName, items], index) => (
              <EntityList 
                key={index} 
                title={categoryName} 
                items={items} 
                icon={TagIcon} 
              />
            ))}
          </section>
        )}
      </main>
    </div>
  );
} 