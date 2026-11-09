import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle, XCircle, AlertTriangle, FileText, TrendingUp, Clock, Shield, ChevronDown, ChevronUp, List, Eye, DollarSign, User, Building } from 'lucide-react';

const ComplianceReport = ({ report }) => {
    const [showSwiftDetails, setShowSwiftDetails] = useState(true);
    const [showQuantitative, setShowQuantitative] = useState(true);
    const [showQualitative, setShowQualitative] = useState(true);

    if (!report) return null;

    const compliantCount = report.results.filter(r => r.compliant).length;
    const totalCount = report.results.length;
    const score = totalCount > 0 ? Math.round((compliantCount / totalCount) * 100) : 0;
    const detailed = report.detailed_compliance;

    // Calculate average confidence
    const avgConfidence = totalCount > 0
        ? Math.round(report.results.reduce((sum, r) => sum + r.confidence_score, 0) / totalCount * 100)
        : 0;

    const getScoreColor = (score) => {
        if (score >= 80) return 'text-green-400';
        if (score >= 50) return 'text-yellow-400';
        return 'text-red-400';
    };

    const getScoreBg = (score) => {
        if (score >= 80) return 'from-green-500/20 to-green-600/10';
        if (score >= 50) return 'from-yellow-500/20 to-yellow-600/10';
        return 'from-red-500/20 to-red-600/10';
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="w-full text-left space-y-6"
        >
            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.1 }}
                    className={`glass-panel p-6 flex flex-col items-center justify-center bg-gradient-to-br ${getScoreBg(score)}`}
                >
                    <Shield className={`w-8 h-8 mb-2 ${getScoreColor(score)}`} />
                    <span className="text-slate-400 text-xs uppercase tracking-wider mb-1">Compliance Score</span>
                    <div className={`text-4xl font-bold ${getScoreColor(score)}`}>
                        {score}%
                    </div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.2 }}
                    className="glass-panel p-6 flex flex-col items-center justify-center"
                >
                    <FileText className="w-8 h-8 mb-2 text-blue-400" />
                    <span className="text-slate-400 text-xs uppercase tracking-wider mb-1">Documents</span>
                    <div className="text-4xl font-bold text-blue-400">{totalCount}</div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.3 }}
                    className="glass-panel p-6 flex flex-col items-center justify-center"
                >
                    <TrendingUp className="w-8 h-8 mb-2 text-purple-400" />
                    <span className="text-slate-400 text-xs uppercase tracking-wider mb-1">Avg Confidence</span>
                    <div className="text-4xl font-bold text-purple-400">{avgConfidence}%</div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.4 }}
                    className="glass-panel p-6 flex flex-col items-center justify-center"
                >
                    <Clock className="w-8 h-8 mb-2 text-slate-400" />
                    <span className="text-slate-400 text-xs uppercase tracking-wider mb-1">Status</span>
                    <div className="text-lg font-bold text-white flex items-center gap-2">
                        {detailed?.overall_compliant ? (
                            <><CheckCircle className="w-5 h-5 text-green-400" /> Approved</>
                        ) : score >= 50 ? (
                            <><AlertTriangle className="w-5 h-5 text-yellow-400" /> Review</>
                        ) : (
                            <><XCircle className="w-5 h-5 text-red-400" /> Rejected</>
                        )}
                    </div>
                </motion.div>
            </div>

            {/* SWIFT Document Details */}
            {detailed && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.45 }}
                    className="glass-panel p-6"
                >
                    <button
                        onClick={() => setShowSwiftDetails(!showSwiftDetails)}
                        className="w-full flex items-center justify-between text-xl font-bold mb-4 border-b border-slate-700 pb-4"
                    >
                        <span className="flex items-center gap-2">
                            <FileText className="w-5 h-5 text-cyan-400" />
                            SWIFT MT700 Details
                        </span>
                        {showSwiftDetails ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                    </button>

                    <AnimatePresence>
                        {showSwiftDetails && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="overflow-hidden"
                            >
                                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
                                    {detailed.swift_reference && (
                                        <div className="bg-slate-800/50 rounded-lg p-4">
                                            <div className="text-xs text-slate-400 uppercase mb-1">Reference</div>
                                            <div className="text-white font-mono">{detailed.swift_reference}</div>
                                        </div>
                                    )}
                                    {detailed.applicant && (
                                        <div className="bg-slate-800/50 rounded-lg p-4">
                                            <div className="text-xs text-slate-400 uppercase mb-1 flex items-center gap-1">
                                                <User className="w-3 h-3" /> Applicant
                                            </div>
                                            <div className="text-white text-sm">{detailed.applicant}</div>
                                        </div>
                                    )}
                                    {detailed.beneficiary && (
                                        <div className="bg-slate-800/50 rounded-lg p-4">
                                            <div className="text-xs text-slate-400 uppercase mb-1 flex items-center gap-1">
                                                <Building className="w-3 h-3" /> Beneficiary
                                            </div>
                                            <div className="text-white text-sm">{detailed.beneficiary}</div>
                                        </div>
                                    )}
                                    {(detailed.currency || detailed.amount) && (
                                        <div className="bg-slate-800/50 rounded-lg p-4">
                                            <div className="text-xs text-slate-400 uppercase mb-1 flex items-center gap-1">
                                                <DollarSign className="w-3 h-3" /> Amount
                                            </div>
                                            <div className="text-white font-mono">
                                                {detailed.currency} {detailed.amount}
                                            </div>
                                        </div>
                                    )}
                                </div>

                                {/* Required Documents from :46A: */}
                                {detailed.required_documents && detailed.required_documents.length > 0 && (
                                    <div className="mt-4">
                                        <h4 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
                                            <List className="w-4 h-4 text-cyan-400" />
                                            Required Documents (Field :46A:)
                                        </h4>
                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                                            {detailed.required_documents.map((doc, idx) => (
                                                <div key={idx} className="bg-slate-800/30 rounded-lg p-3 border border-slate-700/50">
                                                    <div className="flex items-start gap-2">
                                                        <span className="text-cyan-400 font-mono text-xs bg-cyan-400/10 px-2 py-1 rounded">
                                                            {idx + 1}
                                                        </span>
                                                        <div className="flex-1">
                                                            <div className="text-white text-sm font-medium">{doc.document_type.replace(/_/g, ' ')}</div>
                                                            <div className="text-slate-400 text-xs mt-1">{doc.description}</div>
                                                            <div className="flex gap-2 mt-2">
                                                                {doc.original_required && (
                                                                    <span className="text-xs bg-blue-500/20 text-blue-300 px-2 py-0.5 rounded">Original</span>
                                                                )}
                                                                {doc.copy_required && (
                                                                    <span className="text-xs bg-slate-500/20 text-slate-300 px-2 py-0.5 rounded">Copy</span>
                                                                )}
                                                                {doc.quantity && (
                                                                    <span className="text-xs bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded">Qty: {doc.quantity}</span>
                                                                )}
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </motion.div>
                        )}
                    </AnimatePresence>
                </motion.div>
            )}

            {/* Quantitative Check Results */}
            {detailed && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.5 }}
                    className="glass-panel p-6"
                >
                    <button
                        onClick={() => setShowQuantitative(!showQuantitative)}
                        className="w-full flex items-center justify-between text-xl font-bold mb-4 border-b border-slate-700 pb-4"
                    >
                        <span className="flex items-center gap-2">
                            <Eye className="w-5 h-5 text-amber-400" />
                            Quantitative Check
                            {detailed.quantitative_passed ? (
                                <span className="text-xs bg-green-500/20 text-green-400 px-2 py-1 rounded-full ml-2">PASSED</span>
                            ) : (
                                <span className="text-xs bg-red-500/20 text-red-400 px-2 py-1 rounded-full ml-2">FAILED</span>
                            )}
                        </span>
                        {showQuantitative ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                    </button>

                    <AnimatePresence>
                        {showQuantitative && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="overflow-hidden"
                            >
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    {/* Matched Documents */}
                                    <div className="bg-green-500/10 border border-green-500/20 rounded-lg p-4">
                                        <h4 className="text-sm font-semibold text-green-400 mb-3 flex items-center gap-2">
                                            <CheckCircle className="w-4 h-4" />
                                            Matched ({detailed.matched_documents?.length || 0})
                                        </h4>
                                        <div className="space-y-3">
                                            {detailed.matched_documents?.length > 0 ? detailed.matched_documents.map((match, idx) => (
                                                <div key={idx} className="text-sm bg-green-500/5 rounded p-2 border border-green-500/10">
                                                    <div className="flex items-start gap-2">
                                                        <CheckCircle className="w-3 h-3 mt-1 flex-shrink-0 text-green-400" />
                                                        <div className="flex-1 min-w-0">
                                                            <div className="text-green-300 font-medium truncate" title={match.requirement_name}>
                                                                {match.requirement_name}
                                                            </div>
                                                            <div className="text-green-400/60 text-xs mt-1 flex items-center gap-1">
                                                                <FileText className="w-3 h-3" />
                                                                <span className="truncate" title={match.uploaded_file}>{match.uploaded_file}</span>
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            )) : <div className="text-slate-400 text-sm">No matches</div>}
                                        </div>
                                    </div>

                                    {/* Missing Documents */}
                                    <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4">
                                        <h4 className="text-sm font-semibold text-red-400 mb-3 flex items-center gap-2">
                                            <XCircle className="w-4 h-4" />
                                            Missing ({detailed.missing_documents?.length || 0})
                                        </h4>
                                        <div className="space-y-2">
                                            {detailed.missing_documents?.length > 0 ? detailed.missing_documents.map((doc, idx) => {
                                                // Extract short name (document type) from display name
                                                const shortName = doc.split('(')[0].trim();
                                                const description = doc.includes('(') ? doc.substring(doc.indexOf('(') + 1).replace(/\.\.\.$|\)$/g, '') : '';
                                                return (
                                                    <div
                                                        key={idx}
                                                        className="text-sm text-red-300 flex items-center gap-2 cursor-help group relative"
                                                        title={description}
                                                    >
                                                        <XCircle className="w-3 h-3 flex-shrink-0" />
                                                        <span className="truncate">{shortName}</span>
                                                        {description && (
                                                            <div className="hidden group-hover:block absolute left-0 top-full mt-1 z-10 bg-slate-900 border border-red-500/30 rounded-lg p-3 shadow-xl max-w-xs">
                                                                <p className="text-xs text-slate-300">{description}</p>
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            }) : <div className="text-slate-400 text-sm">None missing ✓</div>}
                                        </div>
                                    </div>

                                    {/* Unmatched Uploads */}
                                    <div className="bg-yellow-500/10 border border-yellow-500/20 rounded-lg p-4">
                                        <h4 className="text-sm font-semibold text-yellow-400 mb-3 flex items-center gap-2">
                                            <AlertTriangle className="w-4 h-4" />
                                            No Match Found ({detailed.unmatched_uploads?.length || 0})
                                        </h4>
                                        <p className="text-xs text-yellow-300/70 mb-3">
                                            These uploads did not match any required document from the SWIFT L/C
                                        </p>
                                        <div className="space-y-2">
                                            {detailed.unmatched_uploads?.length > 0 ? detailed.unmatched_uploads.map((doc, idx) => (
                                                <div key={idx} className="text-sm text-yellow-300 flex items-center gap-2 bg-yellow-500/5 p-2 rounded">
                                                    <AlertTriangle className="w-3 h-3 flex-shrink-0" />
                                                    <span className="truncate" title={doc}>{doc}</span>
                                                </div>
                                            )) : <div className="text-slate-400 text-sm">All uploads matched ✓</div>}
                                        </div>
                                    </div>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </motion.div>
            )}

            {/* Qualitative Check Results */}
            {detailed && detailed.qualitative_results && detailed.qualitative_results.length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.55 }}
                    className="glass-panel p-6"
                >
                    <button
                        onClick={() => setShowQualitative(!showQualitative)}
                        className="w-full flex items-center justify-between text-xl font-bold mb-4 border-b border-slate-700 pb-4"
                    >
                        <span className="flex items-center gap-2">
                            <FileText className="w-5 h-5 text-purple-400" />
                            Qualitative Check (Content Verification)
                        </span>
                        {showQualitative ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                    </button>

                    <AnimatePresence>
                        {showQualitative && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="overflow-hidden space-y-3"
                            >
                                {detailed.qualitative_results.map((qual, idx) => (
                                    <div key={idx} className={`rounded-lg p-4 border ${
                                        qual.match_score >= 0.8
                                            ? 'bg-green-500/10 border-green-500/20'
                                            : qual.match_score >= 0.5
                                            ? 'bg-yellow-500/10 border-yellow-500/20'
                                            : 'bg-red-500/10 border-red-500/20'
                                    }`}>
                                        <div className="flex items-start justify-between mb-2">
                                            <div>
                                                <h4 className="font-semibold text-white">{qual.document_name}</h4>
                                                <div className="text-xs text-slate-400">Type: {qual.document_type.replace(/_/g, ' ')}</div>
                                            </div>
                                            <div className="text-right">
                                                <div className={`text-lg font-bold ${
                                                    qual.match_score >= 0.8 ? 'text-green-400'
                                                    : qual.match_score >= 0.5 ? 'text-yellow-400'
                                                    : 'text-red-400'
                                                }`}>
                                                    {Math.round(qual.match_score * 100)}%
                                                </div>
                                                <div className="text-xs text-slate-400">match score</div>
                                            </div>
                                        </div>

                                        {/* Field Matches */}
                                        {qual.field_matches && Object.keys(qual.field_matches).length > 0 && (
                                            <div className="mt-3 pt-3 border-t border-slate-700/50">
                                                <div className="text-xs text-slate-400 mb-2">Field Matches:</div>
                                                <div className="flex flex-wrap gap-2">
                                                    {Object.entries(qual.field_matches).map(([field, matched]) => (
                                                        <span key={field} className={`text-xs px-2 py-1 rounded ${
                                                            matched ? 'bg-green-500/20 text-green-300' : 'bg-red-500/20 text-red-300'
                                                        }`}>
                                                            {matched ? '✓' : '✗'} {field}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}

                                        {/* Discrepancies */}
                                        {qual.discrepancies && qual.discrepancies.length > 0 && (
                                            <div className="mt-3 pt-3 border-t border-slate-700/50">
                                                <div className="text-xs text-red-400 mb-2">Discrepancies:</div>
                                                <ul className="list-disc list-inside text-xs text-red-300 space-y-1">
                                                    {qual.discrepancies.map((disc, dIdx) => (
                                                        <li key={dIdx}>{disc}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        )}

                                        {/* AI Classification Reasoning */}
                                        {qual.classification_reasoning && (
                                            <div className="mt-3 pt-3 border-t border-slate-700/50">
                                                <div className="text-xs text-purple-400 mb-2 flex items-center gap-1">
                                                    <span className="inline-block w-2 h-2 bg-purple-400 rounded-full animate-pulse"></span>
                                                    AI Classification Reasoning:
                                                </div>
                                                <p className="text-xs text-slate-300 italic">{qual.classification_reasoning}</p>
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </motion.div>
                        )}
                    </AnimatePresence>
                </motion.div>
            )}

            {/* Compliance Summary */}
            {detailed?.compliance_summary && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.6 }}
                    className={`glass-panel p-6 border-l-4 ${
                        detailed.overall_compliant ? 'border-green-500' : 'border-red-500'
                    }`}
                >
                    <h3 className="text-lg font-bold mb-3 flex items-center gap-2">
                        {detailed.overall_compliant ? (
                            <CheckCircle className="w-5 h-5 text-green-400" />
                        ) : (
                            <AlertTriangle className="w-5 h-5 text-red-400" />
                        )}
                        Compliance Summary
                    </h3>
                    <p className="text-slate-300">{detailed.compliance_summary}</p>
                </motion.div>
            )}

            {/* Legacy Detailed Results (if no detailed compliance) */}
            {!detailed && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.5 }}
                    className="glass-panel p-6"
                >
                    <h3 className="text-xl font-bold mb-6 border-b border-slate-700 pb-4 flex items-center gap-2">
                        <FileText className="w-5 h-5 text-blue-400" />
                        Document Analysis Details
                    </h3>
                    <div className="space-y-4">
                        {report.results.map((result, index) => (
                            <motion.div
                                key={index}
                                initial={{ opacity: 0, x: -20 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: 0.6 + index * 0.1 }}
                                className={`flex items-start gap-4 p-4 rounded-lg border ${
                                    result.compliant
                                        ? 'bg-green-500/5 border-green-500/20'
                                        : 'bg-red-500/5 border-red-500/20'
                                }`}
                            >
                                <div className="mt-1">
                                    {result.compliant ? (
                                        <div className="p-2 rounded-full bg-green-500/20">
                                            <CheckCircle className="w-5 h-5 text-green-400" />
                                        </div>
                                    ) : (
                                        <div className="p-2 rounded-full bg-red-500/20">
                                            <XCircle className="w-5 h-5 text-red-400" />
                                        </div>
                                    )}
                                </div>
                                <div className="flex-1">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="font-semibold text-lg text-white">{result.document_name}</h4>
                                        <div className="flex items-center gap-2">
                                            <span className={`text-xs font-medium px-2 py-1 rounded ${
                                                result.compliant ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                                            }`}>
                                                {result.compliant ? 'COMPLIANT' : 'NON-COMPLIANT'}
                                            </span>
                                            <span className="text-xs font-mono text-slate-500 bg-slate-800 px-2 py-1 rounded">
                                                {(result.confidence_score * 100).toFixed(0)}% confidence
                                            </span>
                                        </div>
                                    </div>
                                    <p className={`text-sm ${result.compliant ? 'text-slate-300' : 'text-red-300'}`}>
                                        {result.details}
                                    </p>
                                </div>
                            </motion.div>
                        ))}
                    </div>
                </motion.div>
            )}

            {/* Recommendations */}
            {score < 100 && report.results.filter(r => !r.compliant).length > 0 && (
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.8 }}
                    className="glass-panel p-6 border-l-4 border-yellow-500"
                >
                    <h3 className="text-lg font-bold mb-3 flex items-center gap-2 text-yellow-400">
                        <AlertTriangle className="w-5 h-5" />
                        Recommendations
                    </h3>
                    <ul className="list-disc list-inside text-slate-300 space-y-2 text-sm">
                        {report.results.filter(r => !r.compliant).map((result, index) => (
                            <li key={index}>
                                <span className="font-medium text-white">{result.document_name}</span>: {result.details}
                            </li>
                        ))}
                    </ul>
                </motion.div>
            )}
        </motion.div>
    );
};

export default ComplianceReport;
