import React, { useState } from "react";
import { Upload, FileText, CheckCircle2, AlertCircle, RefreshCw } from "lucide-react";

export const DocumentIngester: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [stats, setStats] = useState<{ fileName: string; chunks: number; total: number } | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setSuccessMsg(null);
      setErrorMsg(null);
      setStats(null);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    setStats(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/rag/upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Failed to upload document");
      }

      const data = await response.json();
      const details = data.details || {};
      
      setSuccessMsg(`Successfully uploaded and ingested ${file.name}!`);
      setStats({
        fileName: details.file_name || file.name,
        chunks: details.chunks_count || 0,
        total: details.total_vectors || 0,
      });
      setFile(null);
      
      // Clear input manually
      const fileInput = document.getElementById("file-upload") as HTMLInputElement;
      if (fileInput) fileInput.value = "";

    } catch (err: any) {
      console.error(err);
      setErrorMsg(err.message || "An error occurred during file ingestion.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-brand-surface border border-brand-card/50 rounded-2xl p-6 shadow-xl backdrop-blur-md">
      <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
        <Upload className="w-5 h-5 text-brand-cyan" />
        Knowledge Base Ingestion
      </h2>
      <p className="text-sm text-gray-400 mb-6">
        Upload PDF, DOCX, TXT, or Markdown documents to feed custom enterprise context to the Retrieval Agent.
      </p>

      <form onSubmit={handleUpload} className="space-y-4">
        <div className="border-2 border-dashed border-gray-700 hover:border-brand-cyan/50 rounded-xl p-6 text-center cursor-pointer transition-all bg-brand-dark/30 relative">
          <input
            type="file"
            id="file-upload"
            accept=".pdf,.docx,.txt,.md"
            onChange={handleFileChange}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            disabled={uploading}
          />
          <div className="flex flex-col items-center justify-center space-y-2">
            <div className="p-3 bg-brand-card/50 rounded-lg text-brand-cyan">
              <FileText className="w-8 h-8" />
            </div>
            {file ? (
              <span className="text-sm text-white font-medium break-all px-4">{file.name}</span>
            ) : (
              <>
                <span className="text-sm text-gray-300 font-medium">Click to upload file</span>
                <span className="text-xs text-gray-500">PDF, DOCX, TXT, MD up to 20MB</span>
              </>
            )}
          </div>
        </div>

        <button
          type="submit"
          disabled={!file || uploading}
          className="w-full flex items-center justify-center gap-2 py-3 px-4 bg-gradient-to-r from-brand-cyan to-brand-blue hover:from-brand-cyan/95 hover:to-brand-blue/95 disabled:opacity-40 disabled:pointer-events-none text-white font-semibold rounded-xl transition-all shadow-lg shadow-brand-cyan/10"
        >
          {uploading ? (
            <>
              <RefreshCw className="w-5 h-5 animate-spin" />
              Processing & Chunking...
            </>
          ) : (
            <>
              <Upload className="w-5 h-5" />
              Ingest Document
            </>
          )}
        </button>
      </form>

      {/* Status Messages */}
      {successMsg && (
        <div className="mt-4 p-4 bg-emerald-950/40 border border-emerald-800/50 rounded-xl flex items-start gap-3">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
          <div className="text-sm">
            <p className="text-emerald-300 font-medium">{successMsg}</p>
            {stats && (
              <div className="mt-2 text-emerald-400/80 space-y-1 text-xs">
                <div>• Chunks Segmented: <span className="font-semibold text-white">{stats.chunks}</span></div>
                <div>• Total Database Vectors: <span className="font-semibold text-white">{stats.total}</span></div>
              </div>
            )}
          </div>
        </div>
      )}

      {errorMsg && (
        <div className="mt-4 p-4 bg-rose-950/40 border border-rose-800/50 rounded-xl flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <span className="text-sm text-rose-300 font-medium">{errorMsg}</span>
        </div>
      )}
    </div>
  );
};
