'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Keyboard, X } from 'lucide-react';

interface LogicKeyboardProps {
  onInsert: (symbol: string) => void;
  isOpen?: boolean;
  onToggle?: () => void;
}

const keyboardLayout = {
  connectives: [
    { symbol: '¬', name: 'Negation', keys: ['~', '!'], latex: '\\neg' },
    { symbol: '∧', name: 'Conjunction', keys: ['&', '^'], latex: '\\land' },
    { symbol: '∨', name: 'Disjunction', keys: ['|', 'v'], latex: '\\lor' },
    { symbol: '→', name: 'Conditional', keys: ['->', '>'], latex: '\\rightarrow' },
    { symbol: '↔', name: 'Biconditional', keys: ['<->', '='], latex: '\\leftrightarrow' },
  ],
  quantifiers: [
    { symbol: '∀', name: 'Universal', keys: ['A', 'All'], latex: '\\forall' },
    { symbol: '∃', name: 'Existential', keys: ['E', 'Ex'], latex: '\\exists' },
  ],
  other: [
    { symbol: '⊤', name: 'True', keys: ['T', '1'], latex: '\\top' },
    { symbol: '⊥', name: 'False', keys: ['F', '0'], latex: '\\bot' },
    { symbol: '⊢', name: 'Proves', keys: ['|-'], latex: '\\vdash' },
    { symbol: '⊨', name: 'Models', keys: ['|='], latex: '\\vDash' },
    { symbol: '≡', name: 'Equivalent', keys: ['==='], latex: '\\equiv' },
  ],
  brackets: [
    { symbol: '(', name: 'Left Paren', keys: ['('] },
    { symbol: ')', name: 'Right Paren', keys: [')'] },
    { symbol: '[', name: 'Left Bracket', keys: ['['] },
    { symbol: ']', name: 'Right Bracket', keys: [']'] },
  ],
  variables: [
    { symbol: 'x', name: 'Variable x' },
    { symbol: 'y', name: 'Variable y' },
    { symbol: 'z', name: 'Variable z' },
  ],
  constants: [
    { symbol: 'a', name: 'Constant a' },
    { symbol: 'b', name: 'Constant b' },
    { symbol: 'c', name: 'Constant c' },
  ],
  propositions: ['P', 'Q', 'R', 'S', 'A', 'B', 'C', 'D'].map(p => ({
    symbol: p,
    name: `Proposition ${p}`,
  })),
};

export function LogicKeyboard({ onInsert, isOpen = true, onToggle }: LogicKeyboardProps) {
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);

  const KeyButton = ({
    symbol,
    name,
    size = 'normal',
  }: {
    symbol: string;
    name: string;
    size?: 'small' | 'normal' | 'large';
  }) => {
    const sizeClasses = {
      small: 'w-10 h-10 text-lg',
      normal: 'w-12 h-12 text-xl',
      large: 'w-14 h-14 text-2xl',
    };

    return (
      <motion.button
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => onInsert(symbol)}
        onMouseEnter={() => setHoveredKey(name)}
        onMouseLeave={() => setHoveredKey(null)}
        className={`
          logic-key ${sizeClasses[size]}
          font-logic
        `}
        title={name}
      >
        {symbol}
      </motion.button>
    );
  };

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="fixed bottom-4 right-4 p-4 rounded-full bg-primary-500 text-white shadow-lg hover:bg-primary-600 transition-colors z-50"
        title="Open Logic Keyboard"
      >
        <Keyboard className="w-6 h-6" />
      </button>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 20 }}
      className="glass-card rounded-2xl p-4 shadow-xl"
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-gray-700 dark:text-gray-200 flex items-center gap-2">
          <Keyboard className="w-4 h-4" />
          Logic Keyboard
        </h3>
        {onToggle && (
          <button
            onClick={onToggle}
            className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Tooltip */}
      <div className="h-6 mb-2 text-sm text-gray-500 dark:text-gray-400">
        {hoveredKey || 'Hover over a key for info'}
      </div>

      <div className="space-y-4">
        {/* Connectives */}
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
            Connectives
          </div>
          <div className="flex flex-wrap gap-2">
            {keyboardLayout.connectives.map((key) => (
              <KeyButton
                key={key.symbol}
                symbol={key.symbol}
                name={key.name}
                size="large"
              />
            ))}
          </div>
        </div>

        {/* Quantifiers */}
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
            Quantifiers
          </div>
          <div className="flex flex-wrap gap-2">
            {keyboardLayout.quantifiers.map((key) => (
              <KeyButton
                key={key.symbol}
                symbol={key.symbol}
                name={key.name}
                size="large"
              />
            ))}
          </div>
        </div>

        {/* Other Symbols */}
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
            Other
          </div>
          <div className="flex flex-wrap gap-2">
            {keyboardLayout.other.map((key) => (
              <KeyButton
                key={key.symbol}
                symbol={key.symbol}
                name={key.name}
              />
            ))}
          </div>
        </div>

        {/* Brackets */}
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
            Brackets
          </div>
          <div className="flex flex-wrap gap-2">
            {keyboardLayout.brackets.map((key) => (
              <KeyButton
                key={key.symbol}
                symbol={key.symbol}
                name={key.name}
                size="small"
              />
            ))}
          </div>
        </div>

        {/* Variables & Constants */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
              Variables
            </div>
            <div className="flex flex-wrap gap-2">
              {keyboardLayout.variables.map((key) => (
                <KeyButton
                  key={key.symbol}
                  symbol={key.symbol}
                  name={key.name}
                  size="small"
                />
              ))}
            </div>
          </div>
          <div>
            <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
              Constants
            </div>
            <div className="flex flex-wrap gap-2">
              {keyboardLayout.constants.map((key) => (
                <KeyButton
                  key={key.symbol}
                  symbol={key.symbol}
                  name={key.name}
                  size="small"
                />
              ))}
            </div>
          </div>
        </div>

        {/* Propositions */}
        <div>
          <div className="text-xs text-gray-500 dark:text-gray-400 mb-2 uppercase tracking-wider">
            Propositions
          </div>
          <div className="flex flex-wrap gap-2">
            {keyboardLayout.propositions.map((key) => (
              <KeyButton
                key={key.symbol}
                symbol={key.symbol}
                name={key.name}
                size="small"
              />
            ))}
          </div>
        </div>
      </div>
    </motion.div>
  );
}

// Inline keyboard for embedding in forms
export function InlineLogicKeyboard({ onInsert }: { onInsert: (symbol: string) => void }) {
  const quickSymbols = ['¬', '∧', '∨', '→', '↔', '∀', '∃', '(', ')'];

  return (
    <div className="flex flex-wrap gap-1 p-2 bg-gray-50 dark:bg-gray-800/50 rounded-lg">
      {quickSymbols.map((symbol) => (
        <button
          key={symbol}
          onClick={() => onInsert(symbol)}
          className="w-8 h-8 rounded flex items-center justify-center font-logic text-lg
                     bg-white dark:bg-gray-700 border border-gray-200 dark:border-gray-600
                     hover:bg-primary-50 dark:hover:bg-primary-900/30 hover:border-primary-500
                     transition-colors"
        >
          {symbol}
        </button>
      ))}
    </div>
  );
}
