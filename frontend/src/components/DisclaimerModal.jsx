import React from 'react';

export default function DisclaimerModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-2xl border border-slate-200 animate-fadeIn">
        <div className="flex items-center gap-3 text-sky-600 mb-4">
          <div className="p-3 bg-sky-50 rounded-xl">
            <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900">Educational Assessment Prototype</h2>
            <p className="text-xs text-slate-500 font-medium">Important Safety Notice & Privacy Disclosures</p>
          </div>
        </div>

        <div className="space-y-3 text-sm text-slate-600 leading-relaxed max-h-[60vh] overflow-y-auto pr-2">
          <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 text-amber-900">
            <p className="font-semibold text-xs uppercase tracking-wider mb-1">Not a Medical Diagnosis or Prescription</p>
            <p className="text-xs">
              This application is an educational prototype developed for a machine learning demonstration. It does <b>NOT</b> diagnose skin diseases, prescribe treatments, or guarantee clinical accuracy. The model can make incorrect predictions.
            </p>
          </div>

          <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-slate-700">
            <p className="font-semibold text-xs uppercase tracking-wider mb-1">Emergency Warning Protocol</p>
            <p className="text-xs">
              If you experience difficulty breathing, sudden facial/throat swelling, spreading redness with high fever, or heavy bleeding, seek emergency medical care immediately at an emergency room or call 911 / 1122.
            </p>
          </div>

          <div className="bg-sky-50 border border-sky-200 rounded-xl p-3 text-sky-900">
            <p className="font-semibold text-xs uppercase tracking-wider mb-1">Local Privacy & Data Minimization</p>
            <p className="text-xs">
              Your patient name and uploaded photograph are stored exclusively on this local computer. They are <b>NEVER</b> sent to external AI servers. When follow-up chat is used, only non-identifying health parameters and the predicted pattern category are queried.
            </p>
          </div>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            onClick={onClose}
            className="px-6 py-2.5 bg-sky-600 hover:bg-sky-700 text-white font-semibold text-sm rounded-xl transition shadow-md hover:shadow-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
          >
            I Understand & Agree
          </button>
        </div>
      </div>
    </div>
  );
}
