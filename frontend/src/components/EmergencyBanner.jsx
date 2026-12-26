import React from 'react';

export default function EmergencyBanner({ emergencyMessages, onDismiss }) {
  if (!emergencyMessages || emergencyMessages.length === 0) return null;

  return (
    <div className="bg-red-50 border-2 border-red-500 rounded-xl p-5 mb-6 shadow-md animate-pulse">
      <div className="flex items-start gap-4">
        <div className="bg-red-500 text-white rounded-full p-2 flex-shrink-0 mt-0.5">
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div className="flex-1">
          <h3 className="text-lg font-bold text-red-900 tracking-wide">
            CRITICAL MEDICAL ALERT: IMMEDIATE ATTENTION RECOMMENDED
          </h3>
          <p className="text-sm text-red-800 mt-1 font-medium">
            You reported high-priority warning symptoms that require immediate clinical evaluation:
          </p>
          <ul className="list-disc list-inside mt-2 text-sm text-red-900 font-semibold space-y-1">
            {emergencyMessages.map((msg, idx) => (
              <li key={idx}>{msg}</li>
            ))}
          </ul>
          <div className="mt-3 bg-red-100 rounded-lg p-3 text-sm text-red-900 font-bold border border-red-300">
            ACTION: Call emergency services (e.g. 911 / 1122) or report directly to the nearest hospital emergency room. Do not wait for an outpatient appointment.
          </div>
        </div>
      </div>
    </div>
  );
}
