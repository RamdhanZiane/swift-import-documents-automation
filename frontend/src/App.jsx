import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import UploadZone from './components/UploadZone';
import PipelineVisualizer from './components/PipelineVisualizer';
import ComplianceReport from './components/ComplianceReport';
import { Shield, ChevronRight, RefreshCw, Zap, Cpu } from 'lucide-react';
import './App.css';

const API_URL = 'http://localhost:8000';

function App() {
  const [step, setStep] = useState(1); // 1: Upload SWIFT, 2: Upload Docs, 3: Analysis, 4: Report
  const [jobId, setJobId] = useState(null);
  const [swiftFile, setSwiftFile] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [pipelineStatus, setPipelineStatus] = useState('pending');
  const [report, setReport] = useState(null);
  const [ocrMode, setOcrMode] = useState('simple'); // 'simple' or 'advanced'

  const handleSwiftUpload = async (file) => {
    setSwiftFile(file);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${API_URL}/upload/swift`, {
        method: 'POST',
        body: formData,
      });
      const data = await response.json();
      setJobId(data.job_id);
      setTimeout(() => setStep(2), 500);
    } catch (error) {
      console.error('Error uploading SWIFT file:', error);
    }
  };

  const handleDocumentsUpload = async (files) => {
    const newDocs = Array.isArray(files) ? files : [files];
    setDocuments((prev) => [...prev, ...newDocs]);

    // In a real app, we might upload immediately or wait for a "Next" button
    // Here we upload immediately for simplicity
    const formData = new FormData();
    newDocs.forEach(file => formData.append('files', file));

    try {
      await fetch(`${API_URL}/upload/documents/${jobId}`, {
        method: 'POST',
        body: formData,
      });
    } catch (error) {
      console.error('Error uploading documents:', error);
    }
  };

  const startAnalysis = async () => {
    setStep(3);
    setPipelineStatus('processing');

    try {
      await fetch(`${API_URL}/analyze/${jobId}?ocr_mode=${ocrMode}`, {
        method: 'POST',
      });

      // Poll for status
      const pollInterval = setInterval(async () => {
        const statusRes = await fetch(`${API_URL}/status/${jobId}`);
        const status = await statusRes.json();
        setPipelineStatus(status);

        if (status === 'completed' || status === 'failed') {
          clearInterval(pollInterval);
          if (status === 'completed') {
            const reportRes = await fetch(`${API_URL}/report/${jobId}`);
            const reportData = await reportRes.json();
            setReport(reportData);
            setTimeout(() => setStep(4), 1000);
          }
        }
      }, 1000);
    } catch (error) {
      console.error('Error starting analysis:', error);
      setPipelineStatus('failed');
    }
  };

  const resetApp = () => {
    setStep(1);
    setJobId(null);
    setSwiftFile(null);
    setDocuments([]);
    setPipelineStatus('pending');
    setReport(null);
    setOcrMode('simple');
  };

  return (
    <div className="min-h-screen pb-20">
      <header className="py-8 mb-12 border-b border-white/10 bg-slate-900/50 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600 rounded-lg">
              <Shield className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
              SWIFT Auto-Compliance
            </h1>
          </div>
          {step > 1 && (
            <button
              onClick={resetApp}
              className="text-sm text-slate-400 hover:text-white flex items-center gap-2 transition-colors"
            >
              <RefreshCw className="w-4 h-4" /> Start Over
            </button>
          )}
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6">
        <AnimatePresence mode="wait">
          {step === 1 && (
            <motion.div
              key="step1"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="glass-panel text-center py-16"
            >
              <h2 className="text-3xl font-bold mb-4">Upload SWIFT Requirement</h2>
              <p className="text-slate-400 mb-8 max-w-lg mx-auto">
                Start by uploading the bank's requirement document. We'll parse it to understand the compliance criteria.
              </p>
              <div className="max-w-xl mx-auto">
                <UploadZone
                  onUpload={handleSwiftUpload}
                  accept=".txt,.pdf,.doc,.docx"
                  label="SWIFT Document"
                />
              </div>
            </motion.div>
          )}

          {step === 2 && (
            <motion.div
              key="step2"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="glass-panel text-center py-16"
            >
              <h2 className="text-3xl font-bold mb-4">Upload Client Documents</h2>
              <p className="text-slate-400 mb-8 max-w-lg mx-auto">
                Upload the PDF documents you want to verify against the SWIFT requirements.
              </p>
              <div className="max-w-xl mx-auto mb-8">
                <UploadZone
                  onUpload={handleDocumentsUpload}
                  accept=".pdf"
                  label="Client Documents"
                  multiple={true}
                />
              </div>

              {/* OCR Mode Selection */}
              <div className="max-w-md mx-auto mb-8">
                <label className="block text-left text-sm font-medium text-slate-300 mb-3">OCR Processing Mode</label>
                <div className="grid grid-cols-2 gap-3">
                  <button
                    onClick={() => setOcrMode('simple')}
                    className={`p-4 rounded-xl border-2 transition-all duration-200 flex flex-col items-center gap-2 ${
                      ocrMode === 'simple'
                        ? 'border-blue-500 bg-blue-500/10 text-white'
                        : 'border-slate-600 bg-slate-800/50 text-slate-400 hover:border-slate-500'
                    }`}
                  >
                    <Zap className={`w-6 h-6 ${ocrMode === 'simple' ? 'text-blue-400' : 'text-slate-500'}`} />
                    <span className="font-medium">Simple</span>
                    <span className="text-xs text-slate-500">Fast, for native PDFs</span>
                  </button>
                  <button
                    onClick={() => setOcrMode('advanced')}
                    className={`p-4 rounded-xl border-2 transition-all duration-200 flex flex-col items-center gap-2 ${
                      ocrMode === 'advanced'
                        ? 'border-purple-500 bg-purple-500/10 text-white'
                        : 'border-slate-600 bg-slate-800/50 text-slate-400 hover:border-slate-500'
                    }`}
                  >
                    <Cpu className={`w-6 h-6 ${ocrMode === 'advanced' ? 'text-purple-400' : 'text-slate-500'}`} />
                    <span className="font-medium">Advanced</span>
                    <span className="text-xs text-slate-500">PaddleOCR for scans</span>
                  </button>
                </div>
              </div>

              {documents.length > 0 && (
                <motion.button
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  onClick={startAnalysis}
                  className="btn-primary flex items-center gap-2 mx-auto text-lg px-8 py-3"
                >
                  Run Compliance Analysis <ChevronRight className="w-5 h-5" />
                </motion.button>
              )}
            </motion.div>
          )}

          {step === 3 && (
            <motion.div
              key="step3"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 1.05 }}
              className="glass-panel py-16"
            >
              <h2 className="text-3xl font-bold mb-8 text-center">Analyzing Documents</h2>
              <PipelineVisualizer status={pipelineStatus} />
            </motion.div>
          )}

          {step === 4 && (
            <motion.div
              key="step4"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <div className="flex items-center justify-between mb-8">
                <h2 className="text-3xl font-bold">Compliance Report</h2>
                <button onClick={resetApp} className="btn-primary">New Analysis</button>
              </div>
              <ComplianceReport report={report} />
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  );
}

export default App;
