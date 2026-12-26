import React, { useState, useEffect } from 'react';

export default function HistoryPanel({ onSelectRecord }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState(null);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const resp = await fetch("/api/history");
      if (resp.ok) {
        const data = await resp.json();
        setHistory(data);
      } else {
        setError("Failed to load local history records.");
      }
    } catch (e) {
      setError("Network error loading local history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleDelete = async (id) => {
    try {
      const resp = await fetch(`/api/history/${id}`, { method: "DELETE" });
      if (resp.ok) {
        setHistory(history.filter(item => item.id !== id));
        setDeleteConfirmId(null);
      } else {
        alert("Could not delete record.");
      }
    } catch (e) {
      alert("Error deleting record.");
    }
  };

  const riskBadgeStyles = {
    High: "bg-red-100 text-red-800 border-red-300",
    Medium: "bg-amber-100 text-amber-800 border-amber-300",
    Low: "bg-emerald-100 text-emerald-800 border-emerald-300"
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-100 gap-2">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <svg className="w-5 h-5 text-sky-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Locally Saved Assessments
          </h2>
          <p className="text-xs text-slate-500">
            Records stored securely on this computer only. You have full control to view or delete them anytime.
          </p>
        </div>
        <button
          onClick={fetchHistory}
          className="text-xs text-slate-600 hover:text-slate-900 font-semibold px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 transition self-start sm:self-auto flex items-center gap-1.5"
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Refresh
        </button>
      </div>

      {/* Privacy Notice Banner */}
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs text-slate-600 flex items-start gap-2">
        <svg className="w-4 h-4 text-slate-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <span>
          <b>Local Privacy Note:</b> These records are stored locally on this machine (in SQLite database and local folder). Other users with access to this user account may view these records. You can delete any individual record below.
        </span>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400 text-xs">
          Loading locally saved assessments...
        </div>
      ) : error ? (
        <div className="py-8 text-center text-rose-500 text-xs">{error}</div>
      ) : history.length === 0 ? (
        <div className="py-12 text-center text-slate-400 text-xs">
          No saved assessments found yet. Upload and assess an image to save your first record.
        </div>
      ) : (
        <div className="divide-y divide-slate-100">
          {history.map(item => (
            <div key={item.id} className="py-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <div className="w-14 h-14 rounded-lg overflow-hidden border border-slate-200 bg-slate-900 flex-shrink-0">
                  <img
                    src={item.image_url}
                    alt={item.predicted_class_display}
                    className="w-full h-full object-cover"
                  />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h4 className="text-sm font-bold text-slate-900">{item.patient_name}</h4>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase tracking-wider ${riskBadgeStyles[item.risk_level] || 'bg-slate-100 text-slate-800'}`}>
                      {item.risk_level} Risk
                    </span>
                    {item.emergency_triggered && (
                      <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-red-600 text-white uppercase">
                        Emergency
                      </span>
                    )}
                  </div>
                  <p className="text-xs font-semibold text-slate-700 mt-0.5">{item.predicted_class_display}</p>
                  <p className="text-[11px] text-slate-400">
                    Confidence: {(item.model_confidence * 100).toFixed(1)}%  |  {item.created_at}
                  </p>
                </div>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 self-end sm:self-center">
                <a
                  href={`/api/report/${item.id}/pdf`}
                  download
                  className="px-3 py-1.5 bg-sky-50 text-sky-700 hover:bg-sky-100 border border-sky-200 text-xs font-semibold rounded-lg transition flex items-center gap-1"
                >
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                  PDF
                </a>

                {deleteConfirmId === item.id ? (
                  <div className="flex items-center gap-1.5 bg-red-50 p-1 rounded-lg border border-red-200">
                    <span className="text-[11px] text-red-800 font-bold px-1">Delete?</span>
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="px-2 py-1 bg-red-600 hover:bg-red-700 text-white text-xs font-bold rounded"
                    >
                      Yes
                    </button>
                    <button
                      onClick={() => setDeleteConfirmId(null)}
                      className="px-2 py-1 bg-slate-200 hover:bg-slate-300 text-slate-700 text-xs font-semibold rounded"
                    >
                      No
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setDeleteConfirmId(item.id)}
                    className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
                    title="Delete record and image permanently"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
