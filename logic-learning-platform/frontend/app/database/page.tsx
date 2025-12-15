'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Database, Search, BookOpen, FileText, Sigma, ChevronRight,
  Copy, Check, ExternalLink
} from 'lucide-react';

type TabType = 'definitions' | 'rules' | 'formulas' | 'symbols';

interface Definition {
  term: string;
  definition: string;
  category: string;
  related: string[];
  chapter?: string;
}

interface InferenceRule {
  name: string;
  abbreviation: string;
  type: string;
  premises: string;
  conclusion: string;
  description: string;
  example: { premises: string[]; conclusion: string };
}

interface LogicalFormula {
  name: string;
  formula: string;
  latex: string;
  category: string;
  description: string;
}

const definitions: Definition[] = [
  {
    term: "Argument",
    definition: "A set of sentences consisting of premises and a conclusion, where the premises are intended to support the conclusion.",
    category: "Basic",
    related: ["Validity", "Soundness", "Premise", "Conclusion"],
    chapter: "Ch. 1"
  },
  {
    term: "Valid Argument",
    definition: "An argument where it is impossible for all premises to be true and the conclusion false. The conclusion follows necessarily from the premises.",
    category: "Basic",
    related: ["Argument", "Soundness", "Logical Consequence"],
    chapter: "Ch. 1"
  },
  {
    term: "Sound Argument",
    definition: "An argument that is both valid AND has all true premises. A sound argument guarantees a true conclusion.",
    category: "Basic",
    related: ["Valid Argument", "Truth"],
    chapter: "Ch. 1"
  },
  {
    term: "Tautology",
    definition: "A sentence that is true under every possible interpretation. It is true regardless of the truth values of its atomic components.",
    category: "Semantics",
    related: ["Contradiction", "Contingent", "Truth Table"],
    chapter: "Ch. 3"
  },
  {
    term: "Contradiction",
    definition: "A sentence that is false under every possible interpretation. No assignment of truth values makes it true.",
    category: "Semantics",
    related: ["Tautology", "Contingent", "Truth Table"],
    chapter: "Ch. 3"
  },
  {
    term: "Contingent",
    definition: "A sentence that is neither a tautology nor a contradiction. Its truth value depends on the interpretation.",
    category: "Semantics",
    related: ["Tautology", "Contradiction"],
    chapter: "Ch. 3"
  },
  {
    term: "Logical Equivalence",
    definition: "Two sentences are logically equivalent iff they have the same truth value under every interpretation.",
    category: "Semantics",
    related: ["Biconditional", "Tautology"],
    chapter: "Ch. 3"
  },
  {
    term: "Domain",
    definition: "In FOL, the non-empty set of objects that quantifiers range over. The 'universe of discourse'.",
    category: "FOL",
    related: ["Quantifier", "Model", "Interpretation"],
    chapter: "Ch. 5"
  },
];

const inferenceRules: InferenceRule[] = [
  {
    name: "Modus Ponens",
    abbreviation: "→E / MP",
    type: "Basic",
    premises: "φ → ψ, φ",
    conclusion: "ψ",
    description: "From a conditional and its antecedent, derive the consequent.",
    example: { premises: ["P → Q", "P"], conclusion: "Q" }
  },
  {
    name: "Modus Tollens",
    abbreviation: "MT",
    type: "Derived",
    premises: "φ → ψ, ¬ψ",
    conclusion: "¬φ",
    description: "From a conditional and the negation of its consequent, derive the negation of the antecedent.",
    example: { premises: ["P → Q", "¬Q"], conclusion: "¬P" }
  },
  {
    name: "Conjunction Introduction",
    abbreviation: "∧I",
    type: "Basic",
    premises: "φ, ψ",
    conclusion: "φ ∧ ψ",
    description: "From two sentences, derive their conjunction.",
    example: { premises: ["P", "Q"], conclusion: "P ∧ Q" }
  },
  {
    name: "Conjunction Elimination",
    abbreviation: "∧E",
    type: "Basic",
    premises: "φ ∧ ψ",
    conclusion: "φ (or ψ)",
    description: "From a conjunction, derive either conjunct.",
    example: { premises: ["P ∧ Q"], conclusion: "P" }
  },
  {
    name: "Disjunction Introduction",
    abbreviation: "∨I",
    type: "Basic",
    premises: "φ",
    conclusion: "φ ∨ ψ",
    description: "From any sentence, derive a disjunction containing it.",
    example: { premises: ["P"], conclusion: "P ∨ Q" }
  },
  {
    name: "Disjunction Elimination",
    abbreviation: "∨E",
    type: "Basic",
    premises: "φ ∨ ψ, [φ → χ], [ψ → χ]",
    conclusion: "χ",
    description: "From a disjunction and subproofs showing both disjuncts lead to the same conclusion.",
    example: { premises: ["P ∨ Q", "P → R", "Q → R"], conclusion: "R" }
  },
  {
    name: "Conditional Introduction",
    abbreviation: "→I",
    type: "Basic",
    premises: "[φ ⊢ ψ]",
    conclusion: "φ → ψ",
    description: "From a subproof assuming φ and deriving ψ, discharge the assumption to get φ → ψ.",
    example: { premises: ["Assume P", "... derive Q"], conclusion: "P → Q" }
  },
  {
    name: "Negation Introduction",
    abbreviation: "¬I",
    type: "Basic",
    premises: "[φ ⊢ ⊥]",
    conclusion: "¬φ",
    description: "From a subproof assuming φ and deriving a contradiction, derive ¬φ.",
    example: { premises: ["Assume P", "... derive ⊥"], conclusion: "¬P" }
  },
  {
    name: "Negation Elimination",
    abbreviation: "¬E",
    type: "Basic",
    premises: "φ, ¬φ",
    conclusion: "⊥",
    description: "From a sentence and its negation, derive a contradiction.",
    example: { premises: ["P", "¬P"], conclusion: "⊥" }
  },
  {
    name: "Double Negation",
    abbreviation: "DN",
    type: "Derived",
    premises: "¬¬φ",
    conclusion: "φ",
    description: "From a double negation, derive the original sentence.",
    example: { premises: ["¬¬P"], conclusion: "P" }
  },
  {
    name: "Disjunctive Syllogism",
    abbreviation: "DS",
    type: "Derived",
    premises: "φ ∨ ψ, ¬φ",
    conclusion: "ψ",
    description: "From a disjunction and the negation of one disjunct, derive the other.",
    example: { premises: ["P ∨ Q", "¬P"], conclusion: "Q" }
  },
  {
    name: "Ex Falso Quodlibet",
    abbreviation: "⊥E / EFQ",
    type: "Basic",
    premises: "⊥",
    conclusion: "φ",
    description: "From a contradiction, derive any sentence.",
    example: { premises: ["⊥"], conclusion: "P" }
  },
  {
    name: "Universal Elimination",
    abbreviation: "∀E",
    type: "FOL",
    premises: "∀xφ(x)",
    conclusion: "φ(t)",
    description: "From a universal, derive any instance by substituting a term for the variable.",
    example: { premises: ["∀x(F(x) → G(x))"], conclusion: "F(a) → G(a)" }
  },
  {
    name: "Existential Introduction",
    abbreviation: "∃I",
    type: "FOL",
    premises: "φ(t)",
    conclusion: "∃xφ(x)",
    description: "From an instance, derive an existential by replacing a term with a variable.",
    example: { premises: ["F(a)"], conclusion: "∃xF(x)" }
  },
];

const formulas: LogicalFormula[] = [
  {
    name: "De Morgan's Law (1)",
    formula: "¬(P ∧ Q) ↔ (¬P ∨ ¬Q)",
    latex: "\\neg(P \\land Q) \\leftrightarrow (\\neg P \\lor \\neg Q)",
    category: "Equivalence",
    description: "The negation of a conjunction is equivalent to the disjunction of negations."
  },
  {
    name: "De Morgan's Law (2)",
    formula: "¬(P ∨ Q) ↔ (¬P ∧ ¬Q)",
    latex: "\\neg(P \\lor Q) \\leftrightarrow (\\neg P \\land \\neg Q)",
    category: "Equivalence",
    description: "The negation of a disjunction is equivalent to the conjunction of negations."
  },
  {
    name: "Contraposition",
    formula: "(P → Q) ↔ (¬Q → ¬P)",
    latex: "(P \\rightarrow Q) \\leftrightarrow (\\neg Q \\rightarrow \\neg P)",
    category: "Equivalence",
    description: "A conditional is equivalent to its contrapositive."
  },
  {
    name: "Material Conditional",
    formula: "(P → Q) ↔ (¬P ∨ Q)",
    latex: "(P \\rightarrow Q) \\leftrightarrow (\\neg P \\lor Q)",
    category: "Equivalence",
    description: "A conditional is equivalent to a disjunction."
  },
  {
    name: "Double Negation",
    formula: "P ↔ ¬¬P",
    latex: "P \\leftrightarrow \\neg\\neg P",
    category: "Equivalence",
    description: "A sentence is equivalent to its double negation."
  },
  {
    name: "Excluded Middle",
    formula: "P ∨ ¬P",
    latex: "P \\lor \\neg P",
    category: "Tautology",
    description: "A sentence or its negation is always true."
  },
  {
    name: "Non-Contradiction",
    formula: "¬(P ∧ ¬P)",
    latex: "\\neg(P \\land \\neg P)",
    category: "Tautology",
    description: "A sentence and its negation cannot both be true."
  },
  {
    name: "Quantifier Negation (1)",
    formula: "¬∀xF(x) ↔ ∃x¬F(x)",
    latex: "\\neg\\forall x F(x) \\leftrightarrow \\exists x \\neg F(x)",
    category: "FOL",
    description: "Not everything is F iff something is not F."
  },
  {
    name: "Quantifier Negation (2)",
    formula: "¬∃xF(x) ↔ ∀x¬F(x)",
    latex: "\\neg\\exists x F(x) \\leftrightarrow \\forall x \\neg F(x)",
    category: "FOL",
    description: "Nothing is F iff everything is not F."
  },
];

const symbols = {
  connectives: [
    { symbol: "¬", name: "Negation", meaning: "not", keys: "~, !, not" },
    { symbol: "∧", name: "Conjunction", meaning: "and", keys: "&, ^, and" },
    { symbol: "∨", name: "Disjunction", meaning: "or", keys: "|, v, or" },
    { symbol: "→", name: "Conditional", meaning: "if...then", keys: "->, =>" },
    { symbol: "↔", name: "Biconditional", meaning: "if and only if", keys: "<->, iff" },
  ],
  quantifiers: [
    { symbol: "∀", name: "Universal", meaning: "for all", keys: "A, All" },
    { symbol: "∃", name: "Existential", meaning: "there exists", keys: "E, Ex" },
  ],
  other: [
    { symbol: "⊤", name: "Tautology/True", meaning: "always true", keys: "T, 1" },
    { symbol: "⊥", name: "Contradiction/False", meaning: "always false", keys: "F, 0" },
    { symbol: "⊢", name: "Turnstile", meaning: "proves/derives", keys: "|-" },
    { symbol: "⊨", name: "Double Turnstile", meaning: "models/entails", keys: "|=" },
    { symbol: "=", name: "Identity", meaning: "is identical to", keys: "=" },
  ],
};

export default function DatabasePage() {
  const [activeTab, setActiveTab] = useState<TabType>('definitions');
  const [searchQuery, setSearchQuery] = useState('');
  const [copiedItem, setCopiedItem] = useState<string | null>(null);

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedItem(id);
    setTimeout(() => setCopiedItem(null), 2000);
  };

  const tabs = [
    { id: 'definitions', label: 'Definitions', icon: BookOpen },
    { id: 'rules', label: 'Inference Rules', icon: FileText },
    { id: 'formulas', label: 'Formulas & Laws', icon: Sigma },
    { id: 'symbols', label: 'Symbols', icon: Database },
  ];

  const filteredDefinitions = definitions.filter(d =>
    d.term.toLowerCase().includes(searchQuery.toLowerCase()) ||
    d.definition.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredRules = inferenceRules.filter(r =>
    r.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    r.abbreviation.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 text-sm font-medium mb-4">
            <Database className="w-4 h-4" />
            Logic Reference
          </div>
          <h1 className="text-3xl font-bold mb-2">Reference Database</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Comprehensive reference for definitions, inference rules, and logical formulas
          </p>
        </div>

        {/* Tabs */}
        <div className="flex flex-wrap justify-center gap-2 mb-6">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as TabType)}
              className={`
                flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all
                ${activeTab === tab.id
                  ? 'bg-primary-500 text-white shadow-lg'
                  : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'
                }
              `}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>

        {/* Search */}
        <div className="max-w-xl mx-auto mb-8">
          <div className="relative">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={`Search ${activeTab}...`}
              className="w-full pl-12 pr-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                       bg-white dark:bg-gray-800
                       focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>
        </div>

        {/* Content */}
        <div className="glass-card rounded-2xl p-6">
          {/* Definitions Tab */}
          {activeTab === 'definitions' && (
            <div className="space-y-4">
              {filteredDefinitions.map((def, index) => (
                <motion.div
                  key={def.term}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/50 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-lg">{def.term}</h3>
                      <span className="text-xs text-gray-500">{def.category} • {def.chapter}</span>
                    </div>
                  </div>
                  <p className="mt-2 text-gray-600 dark:text-gray-400">
                    {def.definition}
                  </p>
                  {def.related.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <span className="text-xs text-gray-500">Related:</span>
                      {def.related.map((rel) => (
                        <span
                          key={rel}
                          className="text-xs px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300"
                        >
                          {rel}
                        </span>
                      ))}
                    </div>
                  )}
                </motion.div>
              ))}
            </div>
          )}

          {/* Inference Rules Tab */}
          {activeTab === 'rules' && (
            <div className="space-y-4">
              {filteredRules.map((rule, index) => (
                <motion.div
                  key={rule.abbreviation}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/50"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <span className="px-3 py-1 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 font-mono font-bold">
                        {rule.abbreviation}
                      </span>
                      <div>
                        <h3 className="font-semibold">{rule.name}</h3>
                        <span className="text-xs text-gray-500">{rule.type}</span>
                      </div>
                    </div>
                    <button
                      onClick={() => copyToClipboard(rule.abbreviation, rule.abbreviation)}
                      className="p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                    >
                      {copiedItem === rule.abbreviation ? (
                        <Check className="w-4 h-4 text-success-500" />
                      ) : (
                        <Copy className="w-4 h-4 text-gray-500" />
                      )}
                    </button>
                  </div>

                  <p className="mt-2 text-gray-600 dark:text-gray-400 text-sm">
                    {rule.description}
                  </p>

                  <div className="mt-3 p-3 rounded-lg bg-white dark:bg-gray-900 font-mono text-sm">
                    <div className="text-gray-600 dark:text-gray-400">
                      <span className="font-semibold">Premises:</span> {rule.premises}
                    </div>
                    <div className="text-primary-600 dark:text-primary-400">
                      <span className="font-semibold">Conclusion:</span> {rule.conclusion}
                    </div>
                  </div>

                  <div className="mt-3 p-3 rounded-lg bg-primary-50 dark:bg-primary-900/20">
                    <div className="text-xs text-gray-500 mb-1">Example:</div>
                    <div className="font-logic">
                      {rule.example.premises.map((p, i) => (
                        <div key={i}>{i + 1}. {p}</div>
                      ))}
                      <div className="text-primary-600 dark:text-primary-400">
                        ∴ {rule.example.conclusion}
                      </div>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}

          {/* Formulas Tab */}
          {activeTab === 'formulas' && (
            <div className="space-y-4">
              {formulas.map((formula, index) => (
                <motion.div
                  key={formula.name}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/50"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold">{formula.name}</h3>
                      <span className="text-xs text-gray-500">{formula.category}</span>
                    </div>
                    <button
                      onClick={() => copyToClipboard(formula.formula, formula.name)}
                      className="p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                    >
                      {copiedItem === formula.name ? (
                        <Check className="w-4 h-4 text-success-500" />
                      ) : (
                        <Copy className="w-4 h-4 text-gray-500" />
                      )}
                    </button>
                  </div>

                  <div className="mt-3 p-4 rounded-lg bg-white dark:bg-gray-900 font-logic text-xl text-center">
                    {formula.formula}
                  </div>

                  <p className="mt-2 text-gray-600 dark:text-gray-400 text-sm">
                    {formula.description}
                  </p>
                </motion.div>
              ))}
            </div>
          )}

          {/* Symbols Tab */}
          {activeTab === 'symbols' && (
            <div className="space-y-8">
              {Object.entries(symbols).map(([category, items]) => (
                <div key={category}>
                  <h3 className="font-semibold text-lg mb-4 capitalize">{category}</h3>
                  <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    {items.map((item) => (
                      <motion.div
                        key={item.symbol}
                        whileHover={{ scale: 1.02 }}
                        className="p-4 rounded-xl bg-gray-50 dark:bg-gray-800/50 hover:bg-gray-100 dark:hover:bg-gray-800 transition-all cursor-pointer"
                        onClick={() => copyToClipboard(item.symbol, item.symbol)}
                      >
                        <div className="flex items-center gap-4">
                          <div className="w-14 h-14 rounded-xl bg-gradient-to-r from-primary-500 to-accent-500 flex items-center justify-center text-white text-2xl font-logic">
                            {item.symbol}
                          </div>
                          <div>
                            <div className="font-semibold">{item.name}</div>
                            <div className="text-sm text-gray-600 dark:text-gray-400">{item.meaning}</div>
                            <div className="text-xs text-gray-500 font-mono">{item.keys}</div>
                          </div>
                        </div>
                      </motion.div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
