'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calculator, Table2, GitBranch, Box, Play, Loader2,
  ChevronDown, Plus, Trash2, CheckCircle, XCircle, HelpCircle
} from 'lucide-react';
import { LogicKeyboard, InlineLogicKeyboard } from '@/components/logic-keyboard/LogicKeyboard';

type SolverMode = 'proof' | 'truth-table' | 'truth-tree' | 'model';

interface ProofLine {
  lineNumber: number;
  formula: string;
  justification: string;
  subproofLevel: number;
}

interface TruthTableRow {
  values: Record<string, boolean>;
  result: boolean;
}

export default function ProofCheckerPage() {
  const [mode, setMode] = useState<SolverMode>('proof');
  const [premises, setPremises] = useState<string[]>(['']);
  const [conclusion, setConclusion] = useState('');
  const [formula, setFormula] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [activeInput, setActiveInput] = useState<string | null>(null);
  const [showKeyboard, setShowKeyboard] = useState(true);

  const modes = [
    { id: 'proof', label: 'Proof Solver', icon: Calculator, description: 'Auto-solve with steps' },
    { id: 'truth-table', label: 'Truth Table', icon: Table2, description: 'Generate truth tables' },
    { id: 'truth-tree', label: 'Truth Tree', icon: GitBranch, description: 'Semantic tableaux' },
    { id: 'model', label: 'Model Checker', icon: Box, description: 'Check models (FOL)' },
  ];

  const handleInsertSymbol = (symbol: string) => {
    if (!activeInput) return;

    if (activeInput === 'conclusion') {
      setConclusion((prev) => prev + symbol);
    } else if (activeInput === 'formula') {
      setFormula((prev) => prev + symbol);
    } else if (activeInput.startsWith('premise-')) {
      const index = parseInt(activeInput.split('-')[1]);
      const newPremises = [...premises];
      newPremises[index] = (newPremises[index] || '') + symbol;
      setPremises(newPremises);
    }
  };

  const addPremise = () => {
    setPremises([...premises, '']);
  };

  const removePremise = (index: number) => {
    if (premises.length > 1) {
      setPremises(premises.filter((_, i) => i !== index));
    }
  };

  const handleSolve = async () => {
    setIsLoading(true);
    setResult(null);

    const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

    try {
      let response;

      if (mode === 'proof') {
        response = await fetch(`${API_BASE}/solve`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            premises: premises.filter((p) => p.trim()),
            conclusion,
            logic_type: 'TFL',
          }),
        });
        const data = await response.json();
        setResult({
          is_valid: data.is_valid,
          lines: data.lines?.map((line: any) => ({
            line_number: line.line_number,
            formula: line.formula,
            justification: line.justification,
            subproof_level: line.subproof_level || 0,
          })) || [],
          error_message: data.error_message,
        });
      } else if (mode === 'truth-table') {
        response = await fetch(`${API_BASE}/truth-table`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ formula: formula || conclusion }),
        });
        const data = await response.json();
        setResult({
          formula: data.formula,
          variables: data.variables,
          rows: data.rows,
          is_tautology: data.is_tautology,
          is_contradiction: data.is_contradiction,
          is_contingent: !data.is_tautology && !data.is_contradiction,
        });
      } else if (mode === 'truth-tree') {
        // Use validity check for tree mode (shows counterexample if invalid)
        response = await fetch(`${API_BASE}/validity`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            premises: premises.filter((p) => p.trim()),
            conclusion,
          }),
        });
        const data = await response.json();
        setResult({
          is_valid: data.is_valid,
          counterexample: data.counterexample,
          steps: data.is_valid
            ? ['All branches closed - argument is valid']
            : [`Counterexample found: ${Object.entries(data.counterexample || {}).map(([k, v]) => `${k}=${v}`).join(', ')}`],
        });
      }
    } catch (error) {
      console.error('Error:', error);
      // Fallback to demo mode if backend is not available
      setResult({
        is_valid: false,
        error_message: 'Backend not available. Start the server with: python test_server.py',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold mb-2">Logic Solver</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Solve proofs, generate truth tables, build trees, and check models
          </p>
        </div>

        {/* Mode Selector */}
        <div className="flex flex-wrap justify-center gap-2 mb-8">
          {modes.map((m) => (
            <button
              key={m.id}
              onClick={() => {
                setMode(m.id as SolverMode);
                setResult(null);
              }}
              className={`
                flex items-center gap-2 px-4 py-3 rounded-xl transition-all
                ${mode === m.id
                  ? 'bg-primary-500 text-white shadow-lg shadow-primary-500/25'
                  : 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 hover:border-primary-500'
                }
              `}
            >
              <m.icon className="w-5 h-5" />
              <div className="text-left">
                <div className="font-medium">{m.label}</div>
                <div className={`text-xs ${mode === m.id ? 'text-primary-100' : 'text-gray-500'}`}>
                  {m.description}
                </div>
              </div>
            </button>
          ))}
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Input Panel */}
          <div className="lg:col-span-2 space-y-6">
            <motion.div
              layout
              className="glass-card rounded-2xl p-6"
            >
              {/* Premises (for proof and tree modes) */}
              {(mode === 'proof' || mode === 'truth-tree') && (
                <div className="mb-6">
                  <label className="block text-sm font-medium mb-2 text-gray-700 dark:text-gray-200">
                    Premises
                  </label>
                  <div className="space-y-2">
                    {premises.map((premise, index) => (
                      <div key={index} className="flex gap-2">
                        <div className="flex-shrink-0 w-8 h-10 flex items-center justify-center text-sm text-gray-500">
                          {index + 1}.
                        </div>
                        <input
                          type="text"
                          value={premise}
                          onChange={(e) => {
                            const newPremises = [...premises];
                            newPremises[index] = e.target.value;
                            setPremises(newPremises);
                          }}
                          onFocus={() => setActiveInput(`premise-${index}`)}
                          className="flex-1 px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                                   bg-white dark:bg-gray-800 font-logic text-lg
                                   focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                          placeholder="Enter premise..."
                        />
                        {premises.length > 1 && (
                          <button
                            onClick={() => removePremise(index)}
                            className="p-2 text-gray-400 hover:text-red-500 transition-colors"
                          >
                            <Trash2 className="w-5 h-5" />
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                  <button
                    onClick={addPremise}
                    className="mt-2 flex items-center gap-1 text-sm text-primary-500 hover:text-primary-600"
                  >
                    <Plus className="w-4 h-4" />
                    Add premise
                  </button>
                </div>
              )}

              {/* Conclusion (for proof and tree modes) */}
              {(mode === 'proof' || mode === 'truth-tree') && (
                <div className="mb-6">
                  <label className="block text-sm font-medium mb-2 text-gray-700 dark:text-gray-200">
                    Conclusion
                  </label>
                  <div className="flex gap-2">
                    <div className="flex-shrink-0 w-8 h-10 flex items-center justify-center text-sm text-gray-500">
                      ∴
                    </div>
                    <input
                      type="text"
                      value={conclusion}
                      onChange={(e) => setConclusion(e.target.value)}
                      onFocus={() => setActiveInput('conclusion')}
                      className="flex-1 px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                               bg-white dark:bg-gray-800 font-logic text-lg
                               focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                      placeholder="Enter conclusion..."
                    />
                  </div>
                </div>
              )}

              {/* Formula (for truth table mode) */}
              {mode === 'truth-table' && (
                <div className="mb-6">
                  <label className="block text-sm font-medium mb-2 text-gray-700 dark:text-gray-200">
                    Formula
                  </label>
                  <input
                    type="text"
                    value={formula}
                    onChange={(e) => setFormula(e.target.value)}
                    onFocus={() => setActiveInput('formula')}
                    className="w-full px-4 py-3 rounded-lg border border-gray-200 dark:border-gray-700
                             bg-white dark:bg-gray-800 font-logic text-xl
                             focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    placeholder="Enter formula, e.g. (P → Q) ∧ ¬Q"
                  />
                </div>
              )}

              {/* Inline Keyboard */}
              <InlineLogicKeyboard onInsert={handleInsertSymbol} />

              {/* Solve Button */}
              <div className="mt-6">
                <button
                  onClick={handleSolve}
                  disabled={isLoading}
                  className="w-full flex items-center justify-center gap-2 px-6 py-3 rounded-xl
                           bg-gradient-to-r from-primary-500 to-accent-500 text-white font-semibold
                           hover:from-primary-600 hover:to-accent-600 transition-all
                           disabled:opacity-50 disabled:cursor-not-allowed
                           shadow-lg shadow-primary-500/25"
                >
                  {isLoading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Solving...
                    </>
                  ) : (
                    <>
                      <Play className="w-5 h-5" />
                      {mode === 'proof' ? 'Solve Proof' :
                       mode === 'truth-table' ? 'Generate Table' :
                       mode === 'truth-tree' ? 'Build Tree' : 'Check Model'}
                    </>
                  )}
                </button>
              </div>
            </motion.div>

            {/* Results */}
            <AnimatePresence>
              {result && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                  className="glass-card rounded-2xl p-6"
                >
                  {/* Proof Result */}
                  {mode === 'proof' && result.lines && (
                    <div>
                      <div className="flex items-center gap-2 mb-4">
                        {result.is_valid ? (
                          <CheckCircle className="w-6 h-6 text-success-500" />
                        ) : (
                          <XCircle className="w-6 h-6 text-error-500" />
                        )}
                        <h3 className="text-lg font-semibold">
                          {result.is_valid ? 'Valid Proof' : 'Invalid Proof'}
                        </h3>
                      </div>
                      <div className="bg-gray-50 dark:bg-gray-800/50 rounded-xl p-4">
                        {result.lines.map((line: ProofLine) => (
                          <div
                            key={line.lineNumber}
                            className="proof-line"
                            style={{ marginLeft: `${line.subproofLevel * 20}px` }}
                          >
                            <span className="proof-line-number">{line.lineNumber}.</span>
                            <span className="proof-line-formula">{line.formula}</span>
                            <span className="proof-line-justification">{line.justification}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Truth Table Result */}
                  {mode === 'truth-table' && result.rows && (
                    <div>
                      <h3 className="text-lg font-semibold mb-4">
                        Truth Table: {result.formula}
                      </h3>
                      <div className="overflow-x-auto">
                        <table className="truth-table">
                          <thead>
                            <tr>
                              {result.variables.map((v: string) => (
                                <th key={v}>{v}</th>
                              ))}
                              <th>{result.formula}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {result.rows.map((row: TruthTableRow, i: number) => (
                              <tr key={i}>
                                {result.variables.map((v: string) => (
                                  <td key={v} className={row.values[v] ? 'true' : 'false'}>
                                    {row.values[v] ? 'T' : 'F'}
                                  </td>
                                ))}
                                <td className={row.result ? 'true' : 'false'}>
                                  {row.result ? 'T' : 'F'}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <div className="mt-4 flex flex-wrap gap-2">
                        {result.is_tautology && (
                          <span className="px-3 py-1 bg-success-500/10 text-success-600 rounded-full text-sm">
                            Tautology
                          </span>
                        )}
                        {result.is_contradiction && (
                          <span className="px-3 py-1 bg-error-500/10 text-error-600 rounded-full text-sm">
                            Contradiction
                          </span>
                        )}
                        {result.is_contingent && (
                          <span className="px-3 py-1 bg-warning-500/10 text-warning-600 rounded-full text-sm">
                            Contingent
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Truth Tree Result */}
                  {mode === 'truth-tree' && result.steps && (
                    <div>
                      <div className="flex items-center gap-2 mb-4">
                        {result.is_valid ? (
                          <CheckCircle className="w-6 h-6 text-success-500" />
                        ) : (
                          <XCircle className="w-6 h-6 text-error-500" />
                        )}
                        <h3 className="text-lg font-semibold">
                          {result.is_valid ? 'Valid (All branches closed)' : 'Invalid (Open branch found)'}
                        </h3>
                      </div>
                      <div className="bg-gray-50 dark:bg-gray-800/50 rounded-xl p-4 font-mono text-sm">
                        {result.steps.map((step: string, i: number) => (
                          <div key={i} className="py-1">
                            {step}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Side Panel - Logic Keyboard */}
          <div className="hidden lg:block">
            <div className="sticky top-24">
              <LogicKeyboard
                onInsert={handleInsertSymbol}
                isOpen={showKeyboard}
                onToggle={() => setShowKeyboard(!showKeyboard)}
              />

              {/* Quick Reference */}
              <div className="mt-6 glass-card rounded-2xl p-4">
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  <HelpCircle className="w-4 h-4" />
                  Quick Reference
                </h3>
                <div className="text-sm space-y-2 text-gray-600 dark:text-gray-400">
                  <div><strong>∧I:</strong> From φ, ψ derive φ ∧ ψ</div>
                  <div><strong>∧E:</strong> From φ ∧ ψ derive φ or ψ</div>
                  <div><strong>→E:</strong> From φ → ψ, φ derive ψ</div>
                  <div><strong>MT:</strong> From φ → ψ, ¬ψ derive ¬φ</div>
                  <div><strong>DN:</strong> From ¬¬φ derive φ</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
