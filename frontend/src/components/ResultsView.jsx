import React from 'react';
import EmergencyBanner from './EmergencyBanner';
import ChatAssistant from './ChatAssistant';

export default function ResultsView({
  assessment,
  onReset,
  onFindSpecialists,
  onDownloadPdf
}) {
  if (!assessment) return null;

  const {
    id,
    patient_name,
    predicted_class_display,
    model_confidence,
    confidence_label,
    risk_level,
    is_abstained,
    abstention_reason,
    emergency_triggered,
    emergency_messages,
    care_advice,
    disclaimer,
    image_url,
    all_class_probabilities
  } = assessment;

  const riskBadgeStyles = {
    High: "bg-red-100 text-red-800 border-red-300",
    Medium: "bg-amber-100 text-amber-800 border-amber-300",
    Low: "bg-emerald-100 text-emerald-800 border-emerald-300"
  };

  const riskBarColors = {
    High: "bg-red-500",
    Medium: "bg-amber-500",
    Low: "bg-emerald-500"
  };

  return (
    <div className="space-y-6">
      {/* Emergency Red-Flag Banner (Top Visual Priority) */}
      {emergency_triggered && (
        <EmergencyBanner emergencyMessages={emergency_messages} />
      )}

      {/* Main Results Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-slate-100 gap-3">
          <div>
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Assessment Result</span>
            <h2 className="text-xl font-bold text-slate-900 mt-0.5">Educational Pattern Evaluation</h2>
          </div>
          <div className="flex items-center gap-2">
            <span className={`px-3 py-1 rounded-full text-xs font-bold border uppercase tracking-wider ${riskBadgeStyles[risk_level] || 'bg-slate-100 text-slate-800'}`}>
              {risk_level} Risk Category
            </span>
            <button
              onClick={onReset}
              className="text-xs text-slate-500 hover:text-slate-800 font-semibold px-2 py-1 rounded-lg border border-slate-200 hover:bg-slate-50 transition"
            >
              New Scan
            </button>
          </div>
        </div>

        {/* Prediction Details Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 my-6 items-center">
          {/* Image Thumbnail */}
          <div className="flex flex-col items-center">
            <div className="w-44 h-44 rounded-xl overflow-hidden border border-slate-200 shadow-inner bg-slate-900">
              <img
                src={image_url}
                alt="Analyzed skin lesion"
                className="w-full h-full object-cover"
              />
            </div>
            <p className="text-[11px] text-slate-400 mt-1.5 font-medium">Recorded for {patient_name}</p>
          </div>

          {/* Core Prediction & Metrics */}
          <div className="md:col-span-2 space-y-4">
            <div>
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Predicted Visual Pattern</p>
              <h3 className="text-2xl font-black text-slate-900 mt-0.5">
                {predicted_class_display}
              </h3>
            </div>

            {/* Confidence Metric */}
            <div className="bg-slate-50 rounded-xl p-3.5 border border-slate-100 space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="font-bold text-slate-700">Model Confidence:</span>
                <span className="font-extrabold text-slate-900">{(model_confidence * 100).toFixed(1)}% ({confidence_label})</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2.5 overflow-hidden">
                <div
                  className={`h-2.5 rounded-full ${riskBarColors[risk_level] || 'bg-sky-500'}`}
                  style={{ width: `${Math.min(100, Math.max(10, model_confidence * 100))}%` }}
                ></div>
              </div>
              <p className="text-[11px] text-slate-500 italic">
                * Note: Model confidence is a mathematical classification score on training data, NOT a guarantee of disease certainty.
              </p>
            </div>

            {/* Abstention Banner if triggered */}
            {is_abstained && (
              <div className="bg-amber-50 border border-amber-300 rounded-xl p-3.5 text-xs text-amber-900 flex items-start gap-2.5">
                <svg className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <div>
                  <span className="font-bold">Model Abstained from Definitive Classification: </span>
                  {abstention_reason}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Care Guidance Box */}
        <div className={`rounded-xl p-4.5 border ${
          risk_level === 'High'
            ? 'bg-red-50/60 border-red-200'
            : (risk_level === 'Medium' ? 'bg-amber-50/60 border-amber-200' : 'bg-emerald-50/60 border-emerald-200')
        }`}>
          <h4 className="text-xs font-bold uppercase tracking-wider mb-1 flex items-center gap-1.5 text-slate-800">
            <svg className="w-4 h-4 text-sky-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
            </svg>
            Clinical Care Recommendation & Next Steps
          </h4>
          <p className="text-sm text-slate-700 leading-relaxed font-medium">
            {care_advice}
          </p>
        </div>

        {/* Action Buttons: PDF & Specialist Finder */}
        <div className="flex flex-col sm:flex-row gap-3 pt-6 mt-6 border-t border-slate-100">
          <button
            onClick={onDownloadPdf}
            className="flex-1 py-3 px-4 bg-sky-600 hover:bg-sky-700 text-white font-bold text-sm rounded-xl shadow transition flex items-center justify-center gap-2"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            Download Care Advice Report (PDF)
          </button>

          <button
            onClick={onFindSpecialists}
            className="flex-1 py-3 px-4 bg-slate-800 hover:bg-slate-900 text-white font-bold text-sm rounded-xl shadow transition flex items-center justify-center gap-2"
          >
            <svg className="w-5 h-5 text-sky-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            Find Nearby Dermatologists
          </button>
        </div>

        {/* Mandatory Disclaimer footer */}
        <div className="mt-5 pt-3 border-t border-slate-100 text-[11px] text-slate-400 italic text-center">
          {disclaimer}
        </div>
      </div>

      {/* Interactive Gemini Assistant Box */}
      <ChatAssistant
        assessmentId={id}
        predictedClass={predicted_class_display}
        confidenceLabel={confidence_label}
        riskLevel={risk_level}
        intakeSummary={`Patient reported: symptoms=${assessment.intake_data?.symptoms?.join(', ') || 'none'}, duration=${assessment.intake_data?.duration || 'unspecified'}`}
      />
    </div>
  );
}
