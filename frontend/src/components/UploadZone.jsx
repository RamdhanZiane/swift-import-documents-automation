import React, { useCallback, useState } from 'react';
import { Upload, FileText, CheckCircle, AlertCircle } from 'lucide-react';
import { motion } from 'framer-motion';

const UploadZone = ({ onUpload, accept, label, multiple = false }) => {
    const [isDragging, setIsDragging] = useState(false);
    const [files, setFiles] = useState([]);

    const handleDragOver = (e) => {
        e.preventDefault();
        setIsDragging(true);
    };

    const handleDragLeave = () => {
        setIsDragging(false);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragging(false);
        const droppedFiles = Array.from(e.dataTransfer.files);
        handleFiles(droppedFiles);
    };

    const handleFileInput = (e) => {
        const selectedFiles = Array.from(e.target.files);
        handleFiles(selectedFiles);
    };

    const handleFiles = (newFiles) => {
        if (multiple) {
            setFiles((prev) => [...prev, ...newFiles]);
            onUpload(newFiles);
        } else {
            setFiles([newFiles[0]]);
            onUpload(newFiles[0]);
        }
    };

    return (
        <div className="w-full mb-6">
            <label className="block text-left text-sm font-medium text-gray-300 mb-2">{label}</label>
            <div
                className={`relative border-2 border-dashed rounded-xl p-8 transition-all duration-200 ease-in-out ${isDragging
                        ? 'border-blue-500 bg-blue-500/10'
                        : 'border-gray-600 hover:border-gray-500 bg-slate-800/50'
                    }`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
            >
                <input
                    type="file"
                    className="hidden"
                    onChange={handleFileInput}
                    accept={accept}
                    multiple={multiple}
                    id={`file-upload-${label}`}
                />
                <label
                    htmlFor={`file-upload-${label}`}
                    className="flex flex-col items-center justify-center cursor-pointer"
                >
                    <div className="p-4 rounded-full bg-slate-700/50 mb-4">
                        <Upload className="w-8 h-8 text-blue-400" />
                    </div>
                    <p className="text-lg font-medium text-white mb-1">
                        Click to upload or drag and drop
                    </p>
                    <p className="text-sm text-gray-400">
                        {multiple ? 'PDF files supported' : 'SWIFT requirement file supported'}
                    </p>
                </label>
            </div>

            {files.length > 0 && (
                <div className="mt-4 space-y-2">
                    {files.map((file, index) => (
                        <motion.div
                            key={index}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="flex items-center justify-between p-3 bg-slate-800/80 rounded-lg border border-slate-700"
                        >
                            <div className="flex items-center gap-3">
                                <FileText className="w-5 h-5 text-blue-400" />
                                <span className="text-sm text-gray-200">{file.name}</span>
                            </div>
                            <CheckCircle className="w-5 h-5 text-green-500" />
                        </motion.div>
                    ))}
                </div>
            )}
        </div>
    );
};

export default UploadZone;
