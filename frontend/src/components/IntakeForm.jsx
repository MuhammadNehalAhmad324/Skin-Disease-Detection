import React from 'react';

const BODY_AREAS = [
  "Face / Head", "Neck", "Chest / Torso", "Back",
  "Arms / Hands", "Legs / Feet", "Genital / Groin area",
  "Generalized / All over", "Other / Not sure"
];

const SYMPTOM_OPTIONS = [
  { id: "itching", label: "Itching / Pruritus" },
  { id: "pain", label: "Pain / Tenderness" },
  { id: "burning", label: "Burning sensation" },
  { id: "bleeding", label: "Bleeding / Oozing" },
  { id: "scaling", label: "Scaling / Flaking" },
  { id: "none", label: "None of these" }
];

const EMERGENCY_RED_FLAGS = [
  { id: "trouble_breathing", label: "Trouble breathing or shortness of breath" },
  { id: "face_lip_swelling", label: "Swelling of lips, face, tongue, or throat" },
  { id: "rapid_spread_fever", label: "Rapidly spreading redness with fever or chills" },
  { id: "rash_near_eyes", label: "Rash or blister involving the eye area" },
  { id: "heavy_bleeding", label: "Heavy or uncontrollable bleeding" }
];

export default function IntakeForm({ formData, onChange, onSubmit, isLoading, hasImage }) {
  const handleTextChange = (field, value) => {
    onChange({ ...formData, [field]: value });
  };

  const handleSymptomToggle = (id) => {
    const current = formData.symptoms || [];
    let updated;
    if (id === 'none') {
      updated = current.includes('none') ? [] : ['none'];
    } else {
      updated = current.filter(x => x !== 'none');
      if (updated.includes(id)) {
        updated = updated.filter(x => x !== id);
      } else {
        updated.push(id);
      }
    }
    onChange({ ...formData, symptoms: updated });
  };

  const handleEmergencyToggle = (id) => {
    const current = formData.emergency_symptoms || [];
    const updated = current.includes(id)
      ? current.filter(x => x !== id)
      : [...current, id];
    onChange({ ...formData, emergency_symptoms: updated });
  };

  return (
    <form onSubmit={onSubmit} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
      <div className="border-b border-slate-100 pb-3">
        <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
          <svg className="w-5 h-5 text-sky-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          Step 2: Clinical Intake Context
        </h3>
        <p className="text-xs text-slate-500 mt-1">
          Provide contextual details directly beneath your image. Patient name is stored locally and never sent to external AI servers.
        </p>
      </div>

      {/* Row 1: Patient Name & Age Group */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Patient Name <span className="text-rose-500">*</span>
            <span className="text-[10px] font-normal text-slate-400 ml-1">(Saved locally only)</span>
          </label>
          <input
            type="text"
            required
            placeholder="e.g. John Doe"
            value={formData.patient_name || ''}
            onChange={(e) => handleTextChange('patient_name', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500"
          />
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Age Group <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
          </label>
          <select
            value={formData.age_group || ''}
            onChange={(e) => handleTextChange('age_group', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 bg-white"
          >
            <option value="">Select age group...</option>
            <option value="under_18">Under 18</option>
            <option value="18_29">18 – 29</option>
            <option value="30_44">30 – 44</option>
            <option value="45_59">45 – 59</option>
            <option value="60_plus">60+</option>
            <option value="prefer_not_to_say">Prefer not to say</option>
          </select>
        </div>
      </div>

      {/* Row 2: Gender & Body Area */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Gender <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
          </label>
          <select
            value={formData.gender || ''}
            onChange={(e) => handleTextChange('gender', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 bg-white"
          >
            <option value="">Select gender...</option>
            <option value="male">Male</option>
            <option value="female">Female</option>
            <option value="other">Other</option>
            <option value="prefer_not_to_say">Prefer not to say</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Affected Body Area <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
          </label>
          <select
            value={formData.body_area || ''}
            onChange={(e) => handleTextChange('body_area', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 bg-white"
          >
            <option value="">Select location on body...</option>
            {BODY_AREAS.map(area => (
              <option key={area} value={area}>{area}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Row 3: Duration & Recent Change */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Duration of Condition <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
          </label>
          <select
            value={formData.duration || ''}
            onChange={(e) => handleTextChange('duration', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 bg-white"
          >
            <option value="">How long has this been present?</option>
            <option value="days">Days</option>
            <option value="weeks">Weeks</option>
            <option value="months">Months</option>
            <option value="years">Years</option>
            <option value="not_sure">Not sure</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1">
            Recent Change or Spread <span className="text-[10px] font-normal text-slate-400">(Optional)</span>
          </label>
          <select
            value={formData.recent_change || ''}
            onChange={(e) => handleTextChange('recent_change', e.target.value)}
            className="w-full text-sm px-3.5 py-2.5 rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 bg-white"
          >
            <option value="">Has it spread or altered recently?</option>
            <option value="yes">Yes, spreading or changing</option>
            <option value="no">No, stable</option>
            <option value="not_sure">Not sure</option>
          </select>
        </div>
      </div>

      {/* Symptoms Multi-Select */}
      <div>
        <label className="block text-xs font-bold text-slate-700 mb-2">
          Reported Symptoms <span className="text-[10px] font-normal text-slate-400">(Select all that apply)</span>
        </label>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {SYMPTOM_OPTIONS.map(s => {
            const isChecked = (formData.symptoms || []).includes(s.id);
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => handleSymptomToggle(s.id)}
                className={`text-xs font-medium px-3 py-2 rounded-xl border text-left transition flex items-center justify-between ${
                  isChecked
                    ? 'bg-sky-50 border-sky-400 text-sky-800 font-semibold'
                    : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                }`}
              >
                <span>{s.label}</span>
                {isChecked && (
                  <svg className="w-4 h-4 text-sky-600" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Emergency Red-Flag Checks */}
      <div className="bg-red-50/70 border border-red-200 rounded-xl p-4">
        <label className="block text-xs font-bold text-red-900 mb-1 flex items-center gap-1.5">
          <svg className="w-4 h-4 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          Emergency Warning Checks
          <span className="text-[10px] font-normal text-red-700 ml-1">(Check if experiencing any right now)</span>
        </label>
        <div className="space-y-1.5 mt-2">
          {EMERGENCY_RED_FLAGS.map(rf => {
            const isChecked = (formData.emergency_symptoms || []).includes(rf.id);
            return (
              <label
                key={rf.id}
                className="flex items-center gap-2.5 text-xs text-red-950 cursor-pointer select-none py-0.5"
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  onChange={() => handleEmergencyToggle(rf.id)}
                  className="rounded border-red-300 text-red-600 focus:ring-red-500 h-4 w-4"
                />
                <span className={isChecked ? 'font-bold' : ''}>{rf.label}</span>
              </label>
            );
          })}
        </div>
      </div>

      {/* Submission CTA */}
      <div className="pt-2">
        <button
          type="submit"
          disabled={!hasImage || isLoading || !formData.patient_name}
          className={`w-full py-3.5 rounded-xl font-bold text-sm tracking-wide shadow-md transition flex items-center justify-center gap-2 ${
            !hasImage || isLoading || !formData.patient_name
              ? 'bg-slate-200 text-slate-400 cursor-not-allowed shadow-none'
              : 'bg-sky-600 hover:bg-sky-700 text-white hover:shadow-lg focus:ring-4 focus:ring-sky-200'
          }`}
        >
          {isLoading ? (
            <>
              <svg className="animate-spin h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
              </svg>
              <span>Analyzing Image & Context...</span>
            </>
          ) : (
            <>
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
              <span>Generate Educational Assessment</span>
            </>
          )}
        </button>
      </div>
    </form>
  );
}
