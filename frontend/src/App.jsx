import React, { useState } from 'react';
import ImageUpload from './components/ImageUpload';
import IntakeForm from './components/IntakeForm';
import ResultsView from './components/ResultsView';
import HistoryPanel from './components/HistoryPanel';
import PlacesFinder from './components/PlacesFinder';
import DisclaimerModal from './components/DisclaimerModal';

export default function App() {
  const [activeTab, setActiveTab] = useState('assess'); // 'assess', 'history', 'places'
  const [imageFile, setImageFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [formData, setFormData] = useState({
    patient_name: '',
    age_group: '',
    gender: '',
    symptoms: [],
    body_area: '',
    duration: '',
    recent_change: '',
    emergency_symptoms: []
  });
  const [assessment, setAssessment] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [disclaimerOpen, setDisclaimerOpen] = useState(false);

  const handleImageSelected = (file) => {
    setImageFile(file);
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    setError(null);
  };

  const handleClearImage = () => {
    setImageFile(null);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setPreviewUrl(null);
  };

  const handleSubmitAssessment = async (e) => {
    e.preventDefault();
    if (!imageFile) {
      setError("Please select or drop a skin image photograph.");
      return;
    }
    if (!formData.patient_name.trim()) {
      setError("Patient name is required for local report generation.");
      return;
    }

    setIsLoading(true);
    setError(null);

    const bodyFormData = new FormData();
    bodyFormData.append("image", imageFile);
    bodyFormData.append("patient_name", formData.patient_name.trim());
    if (formData.age_group) bodyFormData.append("age_group", formData.age_group);
    if (formData.gender) bodyFormData.append("gender", formData.gender);
    if (formData.symptoms) bodyFormData.append("symptoms", JSON.stringify(formData.symptoms));
    if (formData.body_area) bodyFormData.append("body_area", formData.body_area);
    if (formData.duration) bodyFormData.append("duration", formData.duration);
    if (formData.recent_change) bodyFormData.append("recent_change", formData.recent_change);
    if (formData.emergency_symptoms) bodyFormData.append("emergency_symptoms", JSON.stringify(formData.emergency_symptoms));

    try {
      const resp = await fetch("/api/assess", {
        method: "POST",
        body: bodyFormData
      });

      if (resp.ok) {
        const result = await resp.json();
        setAssessment(result);
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else {
        const errData = await resp.json().catch(() => ({ detail: "Assessment failed." }));
        setError(errData.detail || "Error evaluating assessment.");
      }
    } catch (err) {
      setError("Network or server connection error. Make sure FastAPI server is running.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleReset = () => {
    setAssessment(null);
    handleClearImage();
    setFormData({
      patient_name: '',
      age_group: '',
      gender: '',
      symptoms: [],
      body_area: '',
      duration: '',
      recent_change: '',
      emergency_symptoms: []
    });
    setError(null);
  };

  const handleDownloadPdf = () => {
    if (!assessment?.id) return;
    window.open(`/api/report/${assessment.id}/pdf`, '_blank');
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 font-sans pb-16">
      {/* Top Header */}
      <header className="bg-white/65 backdrop-blur-xl border-b border-white/80 sticky top-0 z-40 shadow-[0_18px_50px_rgba(15,23,42,0.08)]">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-slate-900 flex items-center justify-center text-white shadow-md">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
              </svg>
            </div>
            <div>
              <h1 className="text-base sm:text-lg font-black text-slate-900 leading-tight">
                SkinSense
              </h1>
              <p className="text-[11px] text-slate-500 font-medium">
                Personal Skin Health Companion
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setDisclaimerOpen(true)}
              className="text-xs text-sky-700 bg-sky-50 hover:bg-sky-100 font-bold px-3 py-1.5 rounded-lg border border-sky-200 transition flex items-center gap-1"
            >
              <svg className="w-4 h-4 text-sky-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span className="hidden sm:inline">Safety Notice</span>
            </button>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-6">
        <div className="bg-white/60 backdrop-blur-xl rounded-2xl p-2 flex border border-white/80 gap-1 sm:gap-4 text-xs sm:text-sm font-bold shadow-sm">
          <button
            onClick={() => setActiveTab('assess')}
            className={`pb-3 px-2 border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'assess'
                ? 'border-sky-600 text-sky-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Assessment Flow
          </button>

          <button
            onClick={() => setActiveTab('history')}
            className={`pb-3 px-2 border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'history'
                ? 'border-sky-600 text-sky-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            Local History
          </button>

          <button
            onClick={() => setActiveTab('places')}
            className={`pb-3 px-2 border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'places'
                ? 'border-sky-600 text-sky-600'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
            </svg>
            Specialist Finder
          </button>
        </div>
      </div>

      {/* Main Content Container */}
      <main className="max-w-5xl mx-auto px-4 sm:px-6 pt-6">
        {activeTab === 'assess' && !assessment && (
          <section className="mb-6 rounded-2xl bg-gradient-to-br from-sky-700 via-cyan-600 to-teal-500 p-6 sm:p-8 text-white shadow-lg shadow-sky-200/50">
            <div className="max-w-2xl">
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-cyan-100">Welcome to SkinSense</p>
              <h2 className="mt-2 text-2xl sm:text-3xl font-black tracking-tight">Understand your skin with confidence.</h2>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-cyan-50">Upload a clear photo, share a few details, and receive an educational visual assessment with practical next steps.</p>
              <div className="mt-5 flex flex-wrap gap-2 text-[11px] font-bold">
                <span className="rounded-full bg-white/15 px-3 py-1.5">Private on-device history</span>
                <span className="rounded-full bg-white/15 px-3 py-1.5">Safety-first guidance</span>
                <span className="rounded-full bg-white/15 px-3 py-1.5">Dermatologist finder</span>
              </div>
            </div>
          </section>
        )}
        {error && (
          <div className="bg-rose-50 border border-rose-300 rounded-xl p-4 mb-6 text-xs text-rose-800 font-semibold flex items-center gap-2">
            <svg className="w-5 h-5 text-rose-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>{error}</span>
          </div>
        )}

        {/* Tab 1: Assessment Flow */}
        {activeTab === 'assess' && (
          <>
            {assessment ? (
              <ResultsView
                assessment={assessment}
                onReset={handleReset}
                onFindSpecialists={() => setActiveTab('places')}
                onDownloadPdf={handleDownloadPdf}
              />
            ) : (
              <div className="space-y-6">
                <ImageUpload
                  imageFile={imageFile}
                  previewUrl={previewUrl}
                  onImageSelected={handleImageSelected}
                  onClearImage={handleClearImage}
                />

                {previewUrl && (
                  <IntakeForm
                    formData={formData}
                    onChange={setFormData}
                    onSubmit={handleSubmitAssessment}
                    isLoading={isLoading}
                    hasImage={!!imageFile}
                  />
                )}
              </div>
            )}
          </>
        )}

        {/* Tab 2: History */}
        {activeTab === 'history' && (
          <HistoryPanel onSelectRecord={(rec) => {
            setAssessment(rec);
            setActiveTab('assess');
          }} />
        )}

        {/* Tab 3: Places Finder */}
        {activeTab === 'places' && (
          <PlacesFinder />
        )}
      </main>

      {/* Safety & Educational Disclaimer Modal */}
      <DisclaimerModal
        isOpen={disclaimerOpen}
        onClose={() => setDisclaimerOpen(false)}
      />
    </div>
  );
}
