import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Scan, FileSearch, ShieldCheck, CheckCircle2, Loader2 } from 'lucide-react';

const steps = [
    { id: 'ocr', label: 'Text Extraction', description: 'Extracting text from PDFs...', icon: Scan },
    { id: 'classification', label: 'Document Analysis', description: 'Analyzing document structure...', icon: FileSearch },
    { id: 'compliance', label: 'Compliance Check', description: 'Checking against requirements...', icon: ShieldCheck },
];

const PipelineVisualizer = ({ status, currentStep }) => {
    const [activeStepIndex, setActiveStepIndex] = useState(0);

    useEffect(() => {
        if (status === 'processing') {
            // Animate through steps
            const interval = setInterval(() => {
                setActiveStepIndex((prev) => (prev < steps.length - 1 ? prev + 1 : prev));
            }, 2000);
            return () => clearInterval(interval);
        } else if (status === 'completed') {
            setActiveStepIndex(steps.length);
        }
    }, [status]);

    const getStepStatus = (index) => {
        if (status === 'completed') return 'completed';
        if (status === 'failed') return 'failed';
        if (index < activeStepIndex) return 'completed';
        if (index === activeStepIndex && status === 'processing') return 'active';
        return 'pending';
    };

    return (
        <div className="w-full py-8">
            <div className="flex flex-col md:flex-row items-center justify-between relative gap-6 md:gap-0">
                {/* Connecting Line - Desktop */}
                <div className="hidden md:block absolute top-8 left-[10%] w-[80%] h-1 bg-slate-700 -z-10 rounded-full overflow-hidden">
                    <motion.div
                        className="h-full bg-gradient-to-r from-blue-500 to-green-500"
                        initial={{ width: '0%' }}
                        animate={{
                            width: status === 'completed' ? '100%' : `${(activeStepIndex / (steps.length - 1)) * 100}%`
                        }}
                        transition={{ duration: 0.5 }}
                    />
                </div>

                {steps.map((step, index) => {
                    const StepIcon = step.icon;
                    const stepStatus = getStepStatus(index);
                    const isActive = stepStatus === 'active';
                    const isCompleted = stepStatus === 'completed';

                    return (
                        <motion.div
                            key={step.id}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.2 }}
                            className="flex flex-col items-center gap-3 z-10"
                        >
                            <motion.div
                                className={`w-16 h-16 rounded-full flex items-center justify-center border-4 transition-all duration-300 ${
                                    isCompleted
                                        ? 'bg-green-500 border-green-400 shadow-lg shadow-green-500/30'
                                        : isActive
                                            ? 'bg-blue-600 border-blue-400 shadow-lg shadow-blue-500/30'
                                            : 'bg-slate-800 border-slate-700'
                                }`}
                                animate={isActive ? {
                                    scale: [1, 1.05, 1],
                                    boxShadow: [
                                        '0 0 20px rgba(59, 130, 246, 0.3)',
                                        '0 0 40px rgba(59, 130, 246, 0.5)',
                                        '0 0 20px rgba(59, 130, 246, 0.3)'
                                    ]
                                } : {}}
                                transition={{ duration: 1.5, repeat: isActive ? Infinity : 0 }}
                            >
                                {isActive ? (
                                    <Loader2 className="w-8 h-8 text-white animate-spin" />
                                ) : isCompleted ? (
                                    <CheckCircle2 className="w-8 h-8 text-white" />
                                ) : (
                                    <StepIcon className="w-8 h-8 text-slate-500" />
                                )}
                            </motion.div>
                            <div className="text-center">
                                <span className={`font-medium block ${
                                    isCompleted ? 'text-green-400' : isActive ? 'text-blue-400' : 'text-slate-500'
                                }`}>
                                    {step.label}
                                </span>
                                {isActive && (
                                    <motion.span
                                        initial={{ opacity: 0 }}
                                        animate={{ opacity: 1 }}
                                        className="text-xs text-slate-400 block mt-1"
                                    >
                                        {step.description}
                                    </motion.span>
                                )}
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {status === 'processing' && (
                <motion.div
                    className="mt-10 text-center"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                >
                    <div className="inline-flex items-center gap-3 px-6 py-3 bg-blue-500/10 border border-blue-500/20 rounded-full">
                        <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />
                        <span className="text-blue-400 font-medium">
                            Processing your documents...
                        </span>
                    </div>
                </motion.div>
            )}

            {status === 'completed' && (
                <motion.div
                    className="mt-10 text-center"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                >
                    <div className="inline-flex items-center gap-3 px-6 py-3 bg-green-500/10 border border-green-500/20 rounded-full">
                        <CheckCircle2 className="w-5 h-5 text-green-400" />
                        <span className="text-green-400 font-medium">
                            Analysis Complete!
                        </span>
                    </div>
                </motion.div>
            )}
        </div>
    );
};

export default PipelineVisualizer;
