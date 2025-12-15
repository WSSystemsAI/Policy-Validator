'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowLeftRight, Languages, Sparkles, Copy, Check, Loader2 } from 'lucide-react';
import { InlineLogicKeyboard } from '@/components/logic-keyboard/LogicKeyboard';

type TranslationDirection = 'logic-to-english' | 'english-to-logic';
type LogicType = 'TFL' | 'FOL';

interface SymbolMeaning {
  symbol: string;
  meaning: string;
}

export default function TranslatorPage() {
  const [direction, setDirection] = useState<TranslationDirection>('logic-to-english');
  const [logicType, setLogicType] = useState<LogicType>('TFL');
  const [input, setInput] = useState('');
  const [output, setOutput] = useState('');
  const [symbolMeanings, setSymbolMeanings] = useState<SymbolMeaning[]>([
    { symbol: 'P', meaning: '' },
    { symbol: 'Q', meaning: '' },
  ]);
  const [isLoading, setIsLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleInsertSymbol = (symbol: string) => {
    setInput((prev) => prev + symbol);
  };

  const addSymbolMeaning = () => {
    const nextLetter = String.fromCharCode(65 + symbolMeanings.length); // A, B, C, ...
    setSymbolMeanings([...symbolMeanings, { symbol: nextLetter, meaning: '' }]);
  };

  const updateSymbolMeaning = (index: number, field: 'symbol' | 'meaning', value: string) => {
    const updated = [...symbolMeanings];
    updated[index][field] = value;
    setSymbolMeanings(updated);
  };

  const removeSymbolMeaning = (index: number) => {
    if (symbolMeanings.length > 1) {
      setSymbolMeanings(symbolMeanings.filter((_, i) => i !== index));
    }
  };

  const handleTranslate = async () => {
    if (!input.trim()) return;

    setIsLoading(true);
    setOutput('');

    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 1000));

      // Demo translations
      if (direction === 'logic-to-english') {
        const meanings = Object.fromEntries(
          symbolMeanings.filter((s) => s.meaning).map((s) => [s.symbol, s.meaning])
        );

        // Simple rule-based translation for demo
        let result = input;
        result = result.replace(/¬/g, 'it is not the case that ');
        result = result.replace(/∧/g, ' and ');
        result = result.replace(/∨/g, ' or ');
        result = result.replace(/→/g, ' implies ');
        result = result.replace(/↔/g, ' if and only if ');
        result = result.replace(/∀(\w)/g, 'for all $1, ');
        result = result.replace(/∃(\w)/g, 'there exists some $1 such that ');

        // Replace symbols with meanings
        for (const [symbol, meaning] of Object.entries(meanings)) {
          result = result.replace(new RegExp(symbol, 'g'), meaning || symbol);
        }

        setOutput(result);
      } else {
        // English to logic (AI-powered in production)
        const lowerInput = input.toLowerCase();

        if (lowerInput.includes('if') && lowerInput.includes('then')) {
          setOutput('P → Q');
        } else if (lowerInput.includes('and')) {
          setOutput('P ∧ Q');
        } else if (lowerInput.includes('or')) {
          setOutput('P ∨ Q');
        } else if (lowerInput.includes('not')) {
          setOutput('¬P');
        } else if (lowerInput.includes('if and only if') || lowerInput.includes('iff')) {
          setOutput('P ↔ Q');
        } else if (lowerInput.includes('all') || lowerInput.includes('every')) {
          setOutput('∀x(F(x) → G(x))');
        } else if (lowerInput.includes('some') || lowerInput.includes('exists')) {
          setOutput('∃x(F(x) ∧ G(x))');
        } else {
          setOutput('P');
        }
      }
    } catch (error) {
      console.error('Error:', error);
      setOutput('Translation error. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(output);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const swapDirection = () => {
    setDirection(direction === 'logic-to-english' ? 'english-to-logic' : 'logic-to-english');
    setInput(output);
    setOutput('');
  };

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 text-sm font-medium mb-4">
            <Languages className="w-4 h-4" />
            AI-Powered Translation
          </div>
          <h1 className="text-3xl font-bold mb-2">Logic Translator</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Translate between formal logic notation and natural English
          </p>
        </div>

        {/* Logic Type Selector */}
        <div className="flex justify-center gap-2 mb-6">
          {(['TFL', 'FOL'] as LogicType[]).map((type) => (
            <button
              key={type}
              onClick={() => setLogicType(type)}
              className={`
                px-4 py-2 rounded-lg font-medium transition-all
                ${logicType === type
                  ? 'bg-primary-500 text-white'
                  : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'
                }
              `}
            >
              {type}
            </button>
          ))}
        </div>

        {/* Main Translation Area */}
        <div className="glass-card rounded-2xl p-6 mb-6">
          {/* Direction Indicator */}
          <div className="flex items-center justify-center gap-4 mb-6">
            <span className={`font-medium ${direction === 'logic-to-english' ? 'text-primary-500' : 'text-gray-500'}`}>
              Logic
            </span>
            <button
              onClick={swapDirection}
              className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
              title="Swap direction"
            >
              <ArrowLeftRight className="w-5 h-5" />
            </button>
            <span className={`font-medium ${direction === 'english-to-logic' ? 'text-primary-500' : 'text-gray-500'}`}>
              English
            </span>
          </div>

          {/* Input */}
          <div className="mb-6">
            <label className="block text-sm font-medium mb-2 text-gray-700 dark:text-gray-200">
              {direction === 'logic-to-english' ? 'Logical Formula' : 'English Sentence'}
            </label>
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                direction === 'logic-to-english'
                  ? 'Enter a logical formula, e.g., (P → Q) ∧ ¬Q'
                  : 'Enter an English sentence, e.g., "If it rains, then the ground is wet"'
              }
              className="w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-800 font-logic text-lg resize-none
                       focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              rows={3}
            />

            {/* Logic Keyboard (only for logic input) */}
            {direction === 'logic-to-english' && (
              <div className="mt-3">
                <InlineLogicKeyboard onInsert={handleInsertSymbol} />
              </div>
            )}
          </div>

          {/* Symbol Meanings (for logic to english) */}
          {direction === 'logic-to-english' && (
            <div className="mb-6 p-4 bg-gray-50 dark:bg-gray-800/50 rounded-xl">
              <label className="block text-sm font-medium mb-3 text-gray-700 dark:text-gray-200">
                Symbol Meanings (Optional)
              </label>
              <div className="space-y-2">
                {symbolMeanings.map((sm, index) => (
                  <div key={index} className="flex gap-2 items-center">
                    <input
                      type="text"
                      value={sm.symbol}
                      onChange={(e) => updateSymbolMeaning(index, 'symbol', e.target.value)}
                      className="w-16 px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                               bg-white dark:bg-gray-900 text-center font-logic
                               focus:outline-none focus:ring-2 focus:ring-primary-500"
                      placeholder="P"
                    />
                    <span className="text-gray-400">=</span>
                    <input
                      type="text"
                      value={sm.meaning}
                      onChange={(e) => updateSymbolMeaning(index, 'meaning', e.target.value)}
                      className="flex-1 px-3 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                               bg-white dark:bg-gray-900
                               focus:outline-none focus:ring-2 focus:ring-primary-500"
                      placeholder="it is raining"
                    />
                    {symbolMeanings.length > 1 && (
                      <button
                        onClick={() => removeSymbolMeaning(index)}
                        className="text-gray-400 hover:text-red-500 transition-colors"
                      >
                        ×
                      </button>
                    )}
                  </div>
                ))}
              </div>
              <button
                onClick={addSymbolMeaning}
                className="mt-2 text-sm text-primary-500 hover:text-primary-600"
              >
                + Add symbol
              </button>
            </div>
          )}

          {/* Translate Button */}
          <button
            onClick={handleTranslate}
            disabled={!input.trim() || isLoading}
            className="w-full flex items-center justify-center gap-2 px-6 py-3 rounded-xl
                     bg-gradient-to-r from-green-500 to-emerald-500 text-white font-semibold
                     hover:from-green-600 hover:to-emerald-600 transition-all
                     disabled:opacity-50 disabled:cursor-not-allowed
                     shadow-lg shadow-green-500/25"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Translating...
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5" />
                Translate
              </>
            )}
          </button>

          {/* Output */}
          {output && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-6"
            >
              <label className="block text-sm font-medium mb-2 text-gray-700 dark:text-gray-200">
                {direction === 'logic-to-english' ? 'English Translation' : 'Logical Formula'}
              </label>
              <div className="relative">
                <div className={`
                  w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                  bg-gray-50 dark:bg-gray-800/50
                  ${direction === 'english-to-logic' ? 'font-logic text-xl' : 'text-lg'}
                `}>
                  {output}
                </div>
                <button
                  onClick={handleCopy}
                  className="absolute top-2 right-2 p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                  title="Copy to clipboard"
                >
                  {copied ? (
                    <Check className="w-4 h-4 text-green-500" />
                  ) : (
                    <Copy className="w-4 h-4 text-gray-500" />
                  )}
                </button>
              </div>
            </motion.div>
          )}
        </div>

        {/* Quick Reference */}
        <div className="glass-card rounded-2xl p-6">
          <h3 className="font-semibold mb-4">Translation Guide</h3>
          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <h4 className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">
                Connectives → English
              </h4>
              <div className="space-y-2 text-sm">
                <div><span className="font-logic">¬P</span> → "not P" / "it is not the case that P"</div>
                <div><span className="font-logic">P ∧ Q</span> → "P and Q"</div>
                <div><span className="font-logic">P ∨ Q</span> → "P or Q" / "either P or Q"</div>
                <div><span className="font-logic">P → Q</span> → "if P then Q"</div>
                <div><span className="font-logic">P ↔ Q</span> → "P if and only if Q"</div>
              </div>
            </div>
            <div>
              <h4 className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-2">
                English → Connectives
              </h4>
              <div className="space-y-2 text-sm">
                <div>"not", "it is false that" → <span className="font-logic">¬</span></div>
                <div>"and", "but", "although" → <span className="font-logic">∧</span></div>
                <div>"or", "either...or" → <span className="font-logic">∨</span></div>
                <div>"if...then", "only if" → <span className="font-logic">→</span></div>
                <div>"if and only if", "iff" → <span className="font-logic">↔</span></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
