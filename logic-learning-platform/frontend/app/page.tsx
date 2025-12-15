'use client';

import Link from 'next/link';
import { motion } from 'framer-motion';
import {
  Calculator, Languages, BookOpen, MessageSquare,
  Users, Database, ArrowRight, Sparkles, CheckCircle,
  Lightbulb, Target, Zap
} from 'lucide-react';

const features = [
  {
    icon: Calculator,
    title: 'Proof Solver',
    description: 'Automatically solve proofs with step-by-step solutions. Support for TFL and FOL natural deduction.',
    href: '/proof-checker',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    icon: Sparkles,
    title: 'Truth Tables & Trees',
    description: 'Generate truth tables and semantic tableaux. Check validity and find counterexamples.',
    href: '/proof-checker',
    color: 'from-purple-500 to-pink-500',
  },
  {
    icon: Languages,
    title: 'Logic Translator',
    description: 'Translate between formal logic and natural English. Powered by AI for accurate translations.',
    href: '/translator',
    color: 'from-green-500 to-emerald-500',
  },
  {
    icon: MessageSquare,
    title: 'AI Tutor',
    description: 'Get personalized help from an AI tutor. Ask questions, get hints, and learn concepts.',
    href: '/chat',
    color: 'from-orange-500 to-red-500',
  },
  {
    icon: BookOpen,
    title: 'Learning Modules',
    description: 'Interactive lessons following forallx Cambridge. From basics to advanced topics.',
    href: '/learn',
    color: 'from-indigo-500 to-purple-500',
  },
  {
    icon: Users,
    title: 'Q&A Forum',
    description: 'Join the community. Ask questions, share solutions, and learn from others.',
    href: '/forum',
    color: 'from-pink-500 to-rose-500',
  },
];

const benefits = [
  { icon: Zap, text: 'Instant proof solutions' },
  { icon: Lightbulb, text: 'AI-powered explanations' },
  { icon: Target, text: 'forallx Cambridge aligned' },
  { icon: CheckCircle, text: 'Step-by-step feedback' },
];

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden py-20 lg:py-32">
        {/* Background gradient */}
        <div className="absolute inset-0 animated-gradient opacity-10" />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center"
          >
            {/* Badge */}
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 text-sm font-medium mb-8">
              <Sparkles className="w-4 h-4" />
              AI-Powered Logic Learning
            </div>

            {/* Main heading */}
            <h1 className="text-4xl sm:text-5xl lg:text-7xl font-bold mb-6">
              Master{' '}
              <span className="gradient-text">Formal Logic</span>
              <br />
              with AI Assistance
            </h1>

            {/* Subheading */}
            <p className="text-xl text-gray-600 dark:text-gray-300 max-w-3xl mx-auto mb-8">
              Solve proofs automatically, generate truth tables, translate between logic and English,
              and get personalized tutoring — all in one platform.
            </p>

            {/* CTA Buttons */}
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link
                href="/proof-checker"
                className="inline-flex items-center justify-center gap-2 px-8 py-4 rounded-xl bg-primary-500 text-white font-semibold hover:bg-primary-600 transition-all shadow-lg shadow-primary-500/25 hover:shadow-xl hover:shadow-primary-500/30"
              >
                Start Solving Proofs
                <ArrowRight className="w-5 h-5" />
              </Link>
              <Link
                href="/learn"
                className="inline-flex items-center justify-center gap-2 px-8 py-4 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 font-semibold hover:bg-gray-50 dark:hover:bg-gray-700 transition-all"
              >
                Explore Lessons
              </Link>
            </div>

            {/* Benefits */}
            <div className="flex flex-wrap justify-center gap-6 mt-12">
              {benefits.map((benefit, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.3 + i * 0.1 }}
                  className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400"
                >
                  <benefit.icon className="w-4 h-4 text-primary-500" />
                  {benefit.text}
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-20 bg-white/50 dark:bg-gray-900/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">
              Everything You Need to Learn Logic
            </h2>
            <p className="text-lg text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
              From solving proofs to understanding models, we have tools for every aspect
              of formal logic education.
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
              >
                <Link href={feature.href}>
                  <div className="group h-full p-6 rounded-2xl glass-card hover:shadow-xl transition-all duration-300 cursor-pointer">
                    <div className={`inline-flex p-3 rounded-xl bg-gradient-to-r ${feature.color} mb-4`}>
                      <feature.icon className="w-6 h-6 text-white" />
                    </div>
                    <h3 className="text-xl font-semibold mb-2 group-hover:text-primary-500 transition-colors">
                      {feature.title}
                    </h3>
                    <p className="text-gray-600 dark:text-gray-400">
                      {feature.description}
                    </p>
                    <div className="mt-4 flex items-center text-primary-500 text-sm font-medium">
                      Explore
                      <ArrowRight className="w-4 h-4 ml-1 group-hover:translate-x-1 transition-transform" />
                    </div>
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Logic Symbols Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold mb-4">Logical Notation Made Easy</h2>
            <p className="text-gray-600 dark:text-gray-400">
              Built-in keyboard for all logical symbols you need
            </p>
          </div>

          <div className="flex flex-wrap justify-center gap-4">
            {['¬', '∧', '∨', '→', '↔', '∀', '∃', '⊤', '⊥', '⊢', '⊨'].map((symbol) => (
              <div
                key={symbol}
                className="logic-key text-2xl"
              >
                {symbol}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-gradient-to-r from-primary-500 to-accent-500">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center text-white">
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            Ready to Master Logic?
          </h2>
          <p className="text-lg opacity-90 mb-8">
            Join thousands of students using AI to learn formal logic faster and better.
          </p>
          <Link
            href="/proof-checker"
            className="inline-flex items-center gap-2 px-8 py-4 rounded-xl bg-white text-primary-600 font-semibold hover:bg-gray-100 transition-all shadow-lg"
          >
            Get Started Free
            <ArrowRight className="w-5 h-5" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 border-t border-gray-200 dark:border-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row justify-between items-center gap-4">
            <div className="flex items-center gap-2 text-gray-600 dark:text-gray-400">
              <span className="font-logic text-xl">∀x</span>
              <span>Logic Learning Platform</span>
            </div>
            <div className="text-sm text-gray-500">
              Based on forallx: Cambridge
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
