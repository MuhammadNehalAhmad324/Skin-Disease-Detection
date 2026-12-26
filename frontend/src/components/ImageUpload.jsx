import React, { useRef } from 'react';

export default function ImageUpload({ imageFile, previewUrl, onImageSelected, onClearImage }) {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      onImageSelected(file);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith('image/')) {
      onImageSelected(file);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
      <h3 className="text-base font-bold text-slate-900 mb-2 flex items-center gap-2">
        <svg className="w-5 h-5 text-sky-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
        Step 1: Upload Skin Photograph
      </h3>
      <p className="text-xs text-slate-500 mb-4">
        Capture a clear, well-focused, well-lit close-up of the affected skin area (JPEG, PNG, WebP up to 10MB).
      </p>

      {!previewUrl ? (
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-slate-300 hover:border-sky-500 hover:bg-sky-50/50 rounded-xl p-8 text-center cursor-pointer transition flex flex-col items-center justify-center gap-3"
        >
          <div className="p-4 bg-sky-50 text-sky-600 rounded-full">
            <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-700">Click or Drag & Drop photo here</p>
            <p className="text-xs text-slate-400 mt-1">JPEG, PNG, WebP supported (Max 10MB)</p>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="hidden"
            onChange={handleFileChange}
          />
        </div>
      ) : (
        <div className="flex flex-col sm:flex-row items-center gap-6 bg-slate-50 border border-slate-200 rounded-xl p-4">
          <div className="relative group w-48 h-48 rounded-lg overflow-hidden border border-slate-300 shadow-inner bg-slate-900 flex-shrink-0">
            <img
              src={previewUrl}
              alt="Uploaded skin lesion preview"
              className="w-full h-full object-cover"
            />
          </div>
          <div className="flex-1 space-y-2 text-left">
            <div className="text-xs text-emerald-600 font-bold flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping"></span>
              Image Decoded Successfully
            </div>
            <p className="text-sm font-semibold text-slate-800 break-all">{imageFile?.name}</p>
            <p className="text-xs text-slate-500">
              Size: {imageFile ? (imageFile.size / 1024).toFixed(1) : 0} KB  |  Type: {imageFile?.type || 'Image'}
            </p>
            <div className="pt-2">
              <button
                type="button"
                onClick={onClearImage}
                className="px-3 py-1.5 bg-white border border-rose-300 text-rose-600 hover:bg-rose-50 text-xs font-semibold rounded-lg transition"
              >
                Change Photograph
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
