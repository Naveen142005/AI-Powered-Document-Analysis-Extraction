import React from 'react';

export default function EntityList({ title, items, icon: Icon }) {
  const hasItems = items && items.length > 0;

  return (
    <div className="bg-white/80 backdrop-blur-xl p-7 rounded-[2rem] shadow-xl shadow-slate-200/40 border border-white/60 h-full flex flex-col transition-all duration-300 hover:-translate-y-1 hover:shadow-2xl hover:shadow-slate-200/60 group">
      
      <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-100/80">
        <div className="p-2 bg-indigo-50 rounded-xl text-indigo-600 group-hover:bg-indigo-600 group-hover:text-white transition-colors duration-300">
          {Icon && <Icon className="h-5 w-5" />}
        </div>
        <h3 className="text-lg font-bold text-slate-800 tracking-tight">{title}</h3>
        
        <span className="ml-auto bg-slate-100 text-slate-600 py-1 px-3 rounded-full text-xs font-bold shadow-inner">
          {hasItems ? items.length : 0}
        </span>
      </div>

      {!hasItems ? (
        <div className="flex-1 flex items-center justify-center py-10">
          <p className="text-sm text-slate-400 font-medium">No {title.toLowerCase()} detected</p>
        </div>
      ) : (
        <ul className="space-y-2.5 overflow-y-auto max-h-72 pr-2 custom-scrollbar">
          {items.map((item, i) => (
            <li 
              key={i} 
              className="px-4 py-3 text-sm font-medium text-slate-700 bg-white rounded-xl border border-slate-100 shadow-sm hover:border-indigo-300 hover:bg-indigo-50/50 transition-all duration-200 break-words"
            >
              {item}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}