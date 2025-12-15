'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  BookOpen, ChevronRight, CheckCircle, Circle, Lock,
  Clock, Target, Award, Play, FileText, Lightbulb
} from 'lucide-react';

interface Lesson {
  id: string;
  title: string;
  duration: string;
  completed: boolean;
}

interface Module {
  id: number;
  part: string;
  chapter: number;
  title: string;
  description: string;
  lessons: Lesson[];
  isLocked: boolean;
  progress: number;
}

const modules: Module[] = [
  {
    id: 1,
    part: "I",
    chapter: 1,
    title: "What is Logic?",
    description: "Introduction to arguments, validity, and the foundations of formal logic.",
    lessons: [
      { id: "1.1", title: "Arguments and Validity", duration: "15 min", completed: true },
      { id: "1.2", title: "Sentences and Propositions", duration: "12 min", completed: true },
      { id: "1.3", title: "Valid Arguments", duration: "18 min", completed: true },
      { id: "1.4", title: "Soundness", duration: "10 min", completed: false },
    ],
    isLocked: false,
    progress: 75
  },
  {
    id: 2,
    part: "II",
    chapter: 2,
    title: "Sentential Logic (TFL)",
    description: "Truth-functional logic: connectives, symbolization, and sentence structure.",
    lessons: [
      { id: "2.1", title: "Atomic Sentences", duration: "10 min", completed: true },
      { id: "2.2", title: "Negation (¬)", duration: "12 min", completed: true },
      { id: "2.3", title: "Conjunction (∧)", duration: "15 min", completed: false },
      { id: "2.4", title: "Disjunction (∨)", duration: "15 min", completed: false },
      { id: "2.5", title: "Conditional (→)", duration: "20 min", completed: false },
      { id: "2.6", title: "Biconditional (↔)", duration: "15 min", completed: false },
    ],
    isLocked: false,
    progress: 33
  },
  {
    id: 3,
    part: "II",
    chapter: 3,
    title: "Truth Tables",
    description: "Evaluating formulas with truth tables: tautologies, contradictions, and contingencies.",
    lessons: [
      { id: "3.1", title: "Building Truth Tables", duration: "20 min", completed: false },
      { id: "3.2", title: "Tautologies", duration: "15 min", completed: false },
      { id: "3.3", title: "Contradictions", duration: "12 min", completed: false },
      { id: "3.4", title: "Equivalence", duration: "18 min", completed: false },
      { id: "3.5", title: "Validity via Truth Tables", duration: "25 min", completed: false },
    ],
    isLocked: false,
    progress: 0
  },
  {
    id: 4,
    part: "II",
    chapter: 4,
    title: "Natural Deduction for TFL",
    description: "Proof techniques: introduction and elimination rules for all connectives.",
    lessons: [
      { id: "4.1", title: "The Idea of Proofs", duration: "15 min", completed: false },
      { id: "4.2", title: "Reiteration & Basic Rules", duration: "12 min", completed: false },
      { id: "4.3", title: "Conjunction Rules (∧I, ∧E)", duration: "18 min", completed: false },
      { id: "4.4", title: "Conditional Rules (→I, →E)", duration: "25 min", completed: false },
      { id: "4.5", title: "Disjunction Rules (∨I, ∨E)", duration: "30 min", completed: false },
      { id: "4.6", title: "Negation Rules (¬I, ¬E)", duration: "25 min", completed: false },
      { id: "4.7", title: "Biconditional Rules (↔I, ↔E)", duration: "20 min", completed: false },
      { id: "4.8", title: "Derived Rules (MT, DS, DN)", duration: "20 min", completed: false },
    ],
    isLocked: false,
    progress: 0
  },
  {
    id: 5,
    part: "III",
    chapter: 5,
    title: "First-Order Logic (FOL)",
    description: "Predicates, quantifiers, and the language of first-order logic.",
    lessons: [
      { id: "5.1", title: "Beyond TFL", duration: "12 min", completed: false },
      { id: "5.2", title: "Predicates and Names", duration: "18 min", completed: false },
      { id: "5.3", title: "Universal Quantifier (∀)", duration: "20 min", completed: false },
      { id: "5.4", title: "Existential Quantifier (∃)", duration: "20 min", completed: false },
      { id: "5.5", title: "Multiple Quantifiers", duration: "25 min", completed: false },
      { id: "5.6", title: "Identity (=)", duration: "18 min", completed: false },
    ],
    isLocked: true,
    progress: 0
  },
  {
    id: 6,
    part: "III",
    chapter: 6,
    title: "Natural Deduction for FOL",
    description: "Proof techniques for quantified logic: ∀I, ∀E, ∃I, ∃E.",
    lessons: [
      { id: "6.1", title: "Universal Elimination (∀E)", duration: "18 min", completed: false },
      { id: "6.2", title: "Existential Introduction (∃I)", duration: "15 min", completed: false },
      { id: "6.3", title: "Universal Introduction (∀I)", duration: "25 min", completed: false },
      { id: "6.4", title: "Existential Elimination (∃E)", duration: "30 min", completed: false },
      { id: "6.5", title: "Identity Rules (=I, =E)", duration: "20 min", completed: false },
    ],
    isLocked: true,
    progress: 0
  },
];

export default function LearnPage() {
  const [selectedModule, setSelectedModule] = useState<Module | null>(null);

  const totalProgress = Math.round(
    modules.filter(m => !m.isLocked).reduce((acc, m) => acc + m.progress, 0) /
    modules.filter(m => !m.isLocked).length
  );

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300 text-sm font-medium mb-4">
            <BookOpen className="w-4 h-4" />
            Based on forallx: Cambridge
          </div>
          <h1 className="text-3xl font-bold mb-2">Learning Modules</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Master formal logic from the basics to advanced topics
          </p>
        </div>

        {/* Progress Overview */}
        <div className="glass-card rounded-2xl p-6 mb-8">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold mb-1">Your Progress</h2>
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                Keep going! You're making great progress.
              </p>
            </div>
            <div className="flex items-center gap-6">
              <div className="text-center">
                <div className="text-3xl font-bold text-primary-500">{totalProgress}%</div>
                <div className="text-xs text-gray-500">Complete</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold">4</div>
                <div className="text-xs text-gray-500">Lessons Done</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold">2</div>
                <div className="text-xs text-gray-500">In Progress</div>
              </div>
            </div>
          </div>
          <div className="mt-4">
            <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-primary-500 to-accent-500 transition-all duration-500"
                style={{ width: `${totalProgress}%` }}
              />
            </div>
          </div>
        </div>

        {/* Modules Grid */}
        <div className="grid md:grid-cols-2 gap-6">
          {modules.map((module, index) => (
            <motion.div
              key={module.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              className={`
                glass-card rounded-2xl p-6 transition-all
                ${module.isLocked ? 'opacity-60' : 'hover:shadow-xl cursor-pointer'}
              `}
              onClick={() => !module.isLocked && setSelectedModule(module)}
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className={`
                    w-12 h-12 rounded-xl flex items-center justify-center text-white font-bold
                    ${module.isLocked
                      ? 'bg-gray-400'
                      : module.progress === 100
                        ? 'bg-success-500'
                        : 'bg-gradient-to-r from-primary-500 to-accent-500'
                    }
                  `}>
                    {module.isLocked ? (
                      <Lock className="w-5 h-5" />
                    ) : module.progress === 100 ? (
                      <CheckCircle className="w-5 h-5" />
                    ) : (
                      <span>{module.chapter}</span>
                    )}
                  </div>
                  <div>
                    <div className="text-xs text-gray-500 dark:text-gray-400">
                      Part {module.part} • Chapter {module.chapter}
                    </div>
                    <h3 className="font-semibold">{module.title}</h3>
                  </div>
                </div>
                {!module.isLocked && (
                  <ChevronRight className="w-5 h-5 text-gray-400" />
                )}
              </div>

              <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
                {module.description}
              </p>

              {/* Progress bar */}
              {!module.isLocked && (
                <div className="mb-3">
                  <div className="flex justify-between text-xs text-gray-500 mb-1">
                    <span>{module.lessons.filter(l => l.completed).length} / {module.lessons.length} lessons</span>
                    <span>{module.progress}%</span>
                  </div>
                  <div className="h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-primary-500 transition-all"
                      style={{ width: `${module.progress}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Lessons preview */}
              <div className="flex flex-wrap gap-1">
                {module.lessons.slice(0, 4).map((lesson) => (
                  <span
                    key={lesson.id}
                    className={`w-2 h-2 rounded-full ${
                      lesson.completed ? 'bg-success-500' : 'bg-gray-300 dark:bg-gray-600'
                    }`}
                  />
                ))}
                {module.lessons.length > 4 && (
                  <span className="text-xs text-gray-500">+{module.lessons.length - 4}</span>
                )}
              </div>
            </motion.div>
          ))}
        </div>

        {/* Module Detail Modal */}
        {selectedModule && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50"
            onClick={() => setSelectedModule(null)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-2xl glass-card rounded-2xl p-6 max-h-[80vh] overflow-y-auto"
            >
              <div className="flex items-center gap-4 mb-6">
                <div className="w-14 h-14 rounded-xl bg-gradient-to-r from-primary-500 to-accent-500
                              flex items-center justify-center text-white text-xl font-bold">
                  {selectedModule.chapter}
                </div>
                <div>
                  <div className="text-sm text-gray-500">
                    Part {selectedModule.part} • Chapter {selectedModule.chapter}
                  </div>
                  <h2 className="text-xl font-bold">{selectedModule.title}</h2>
                </div>
              </div>

              <p className="text-gray-600 dark:text-gray-400 mb-6">
                {selectedModule.description}
              </p>

              {/* Lessons list */}
              <h3 className="font-semibold mb-4">Lessons</h3>
              <div className="space-y-3">
                {selectedModule.lessons.map((lesson, index) => (
                  <div
                    key={lesson.id}
                    className={`
                      flex items-center gap-4 p-4 rounded-xl transition-colors
                      ${lesson.completed
                        ? 'bg-success-500/10'
                        : 'bg-gray-50 dark:bg-gray-800/50 hover:bg-gray-100 dark:hover:bg-gray-800'
                      }
                    `}
                  >
                    <div className={`
                      w-8 h-8 rounded-full flex items-center justify-center
                      ${lesson.completed
                        ? 'bg-success-500 text-white'
                        : 'bg-gray-200 dark:bg-gray-700'
                      }
                    `}>
                      {lesson.completed ? (
                        <CheckCircle className="w-4 h-4" />
                      ) : (
                        <span className="text-sm">{index + 1}</span>
                      )}
                    </div>
                    <div className="flex-1">
                      <div className="font-medium">{lesson.title}</div>
                      <div className="text-xs text-gray-500 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {lesson.duration}
                      </div>
                    </div>
                    <button className={`
                      px-4 py-2 rounded-lg text-sm font-medium transition-colors
                      ${lesson.completed
                        ? 'bg-gray-200 dark:bg-gray-700 text-gray-600'
                        : 'bg-primary-500 text-white hover:bg-primary-600'
                      }
                    `}>
                      {lesson.completed ? 'Review' : 'Start'}
                    </button>
                  </div>
                ))}
              </div>

              <div className="flex justify-end mt-6">
                <button
                  onClick={() => setSelectedModule(null)}
                  className="px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                           hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                >
                  Close
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
