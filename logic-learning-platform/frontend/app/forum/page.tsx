'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import Link from 'next/link';
import {
  MessageSquare, Search, Filter, Plus, ChevronUp, CheckCircle,
  Clock, User, Tag, ArrowRight, TrendingUp, Eye, MessageCircle
} from 'lucide-react';

interface ForumPost {
  id: number;
  title: string;
  content: string;
  author: string;
  tags: string[];
  upvotes: number;
  views: number;
  answers: number;
  isSolved: boolean;
  createdAt: string;
}

const mockPosts: ForumPost[] = [
  {
    id: 1,
    title: "How do I prove (P → Q) → (¬Q → ¬P)?",
    content: "I'm trying to prove the contrapositive but I'm stuck on setting up the subproof...",
    author: "logic_student",
    tags: ["TFL", "proof", "conditional"],
    upvotes: 12,
    views: 156,
    answers: 3,
    isSolved: true,
    createdAt: "2 hours ago"
  },
  {
    id: 2,
    title: "Understanding ∀E and ∃I in FOL proofs",
    content: "When can I use universal elimination vs existential introduction? The textbook examples are confusing...",
    author: "fol_beginner",
    tags: ["FOL", "quantifiers", "help"],
    upvotes: 8,
    views: 89,
    answers: 2,
    isSolved: false,
    createdAt: "5 hours ago"
  },
  {
    id: 3,
    title: "Truth table for (P ↔ Q) ↔ (Q ↔ P) - is this a tautology?",
    content: "I've been working on this truth table but getting confused with the biconditionals...",
    author: "truth_seeker",
    tags: ["TFL", "truth-table", "biconditional"],
    upvotes: 5,
    views: 67,
    answers: 1,
    isSolved: true,
    createdAt: "1 day ago"
  },
  {
    id: 4,
    title: "Difference between validity and soundness",
    content: "My professor keeps emphasizing this but I don't understand why a valid argument can have false premises...",
    author: "confused_101",
    tags: ["concepts", "validity", "soundness"],
    upvotes: 15,
    views: 234,
    answers: 4,
    isSolved: true,
    createdAt: "2 days ago"
  },
  {
    id: 5,
    title: "Need help with disjunction elimination (∨E)",
    content: "The subproof structure for ∨E is confusing me. Do I need two separate subproofs?",
    author: "proof_learner",
    tags: ["TFL", "proof", "disjunction"],
    upvotes: 7,
    views: 112,
    answers: 2,
    isSolved: false,
    createdAt: "3 days ago"
  }
];

const popularTags = [
  { name: "TFL", count: 234 },
  { name: "FOL", count: 156 },
  { name: "proof", count: 189 },
  { name: "truth-table", count: 78 },
  { name: "quantifiers", count: 67 },
  { name: "concepts", count: 123 },
  { name: "help", count: 345 },
  { name: "forallx", count: 89 }
];

export default function ForumPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<'recent' | 'popular' | 'unanswered'>('recent');
  const [showNewPost, setShowNewPost] = useState(false);
  const [newPostTitle, setNewPostTitle] = useState('');
  const [newPostContent, setNewPostContent] = useState('');
  const [newPostTags, setNewPostTags] = useState<string[]>([]);

  const filteredPosts = mockPosts.filter(post => {
    const matchesSearch = post.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         post.content.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesTag = !selectedTag || post.tags.includes(selectedTag);
    return matchesSearch && matchesTag;
  }).sort((a, b) => {
    if (sortBy === 'popular') return b.upvotes - a.upvotes;
    if (sortBy === 'unanswered') return a.answers - b.answers;
    return 0; // recent - already sorted
  });

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold mb-2">Q&A Forum</h1>
            <p className="text-gray-600 dark:text-gray-400">
              Ask questions, share knowledge, and learn from the community
            </p>
          </div>
          <button
            onClick={() => setShowNewPost(true)}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl
                     bg-gradient-to-r from-primary-500 to-accent-500 text-white font-semibold
                     hover:from-primary-600 hover:to-accent-600 transition-all
                     shadow-lg shadow-primary-500/25"
          >
            <Plus className="w-5 h-5" />
            Ask Question
          </button>
        </div>

        <div className="grid lg:grid-cols-4 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-3 space-y-6">
            {/* Search & Filter Bar */}
            <div className="glass-card rounded-2xl p-4">
              <div className="flex flex-col sm:flex-row gap-4">
                {/* Search */}
                <div className="flex-1 relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search questions..."
                    className="w-full pl-10 pr-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                             bg-white dark:bg-gray-800
                             focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>

                {/* Sort */}
                <div className="flex gap-2">
                  {(['recent', 'popular', 'unanswered'] as const).map((sort) => (
                    <button
                      key={sort}
                      onClick={() => setSortBy(sort)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors
                        ${sortBy === sort
                          ? 'bg-primary-500 text-white'
                          : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'
                        }`}
                    >
                      {sort.charAt(0).toUpperCase() + sort.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {/* Active filter */}
              {selectedTag && (
                <div className="mt-3 flex items-center gap-2">
                  <span className="text-sm text-gray-500">Filtered by:</span>
                  <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 text-sm">
                    {selectedTag}
                    <button onClick={() => setSelectedTag(null)} className="ml-1 hover:text-primary-900">×</button>
                  </span>
                </div>
              )}
            </div>

            {/* Posts List */}
            <div className="space-y-4">
              {filteredPosts.map((post) => (
                <motion.div
                  key={post.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="glass-card rounded-2xl p-6 hover:shadow-lg transition-all cursor-pointer"
                >
                  <div className="flex gap-4">
                    {/* Vote & Stats Column */}
                    <div className="flex-shrink-0 flex flex-col items-center gap-2 text-center">
                      <button className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-800">
                        <ChevronUp className="w-5 h-5" />
                      </button>
                      <span className="font-semibold">{post.upvotes}</span>
                      <div className="text-xs text-gray-500">votes</div>

                      <div className={`mt-2 px-2 py-1 rounded text-xs font-medium
                        ${post.isSolved
                          ? 'bg-success-500/10 text-success-600'
                          : 'bg-gray-100 dark:bg-gray-800 text-gray-600'
                        }`}>
                        {post.answers} {post.answers === 1 ? 'answer' : 'answers'}
                      </div>
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="text-lg font-semibold hover:text-primary-500 transition-colors">
                          {post.isSolved && (
                            <CheckCircle className="inline w-5 h-5 text-success-500 mr-2" />
                          )}
                          {post.title}
                        </h3>
                      </div>

                      <p className="mt-2 text-gray-600 dark:text-gray-400 text-sm line-clamp-2">
                        {post.content}
                      </p>

                      {/* Tags */}
                      <div className="mt-3 flex flex-wrap gap-2">
                        {post.tags.map((tag) => (
                          <button
                            key={tag}
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedTag(tag);
                            }}
                            className="px-2 py-1 rounded text-xs bg-gray-100 dark:bg-gray-800
                                     hover:bg-primary-100 dark:hover:bg-primary-900/30 transition-colors"
                          >
                            {tag}
                          </button>
                        ))}
                      </div>

                      {/* Meta */}
                      <div className="mt-3 flex items-center gap-4 text-xs text-gray-500">
                        <span className="flex items-center gap-1">
                          <User className="w-3 h-3" />
                          {post.author}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {post.createdAt}
                        </span>
                        <span className="flex items-center gap-1">
                          <Eye className="w-3 h-3" />
                          {post.views} views
                        </span>
                      </div>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Popular Tags */}
            <div className="glass-card rounded-2xl p-6">
              <h3 className="font-semibold mb-4 flex items-center gap-2">
                <Tag className="w-4 h-4" />
                Popular Tags
              </h3>
              <div className="flex flex-wrap gap-2">
                {popularTags.map((tag) => (
                  <button
                    key={tag.name}
                    onClick={() => setSelectedTag(tag.name)}
                    className={`px-3 py-1 rounded-full text-sm transition-colors
                      ${selectedTag === tag.name
                        ? 'bg-primary-500 text-white'
                        : 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'
                      }`}
                  >
                    {tag.name}
                    <span className="ml-1 text-xs opacity-70">×{tag.count}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Quick Stats */}
            <div className="glass-card rounded-2xl p-6">
              <h3 className="font-semibold mb-4 flex items-center gap-2">
                <TrendingUp className="w-4 h-4" />
                Community Stats
              </h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Total Questions</span>
                  <span className="font-semibold">1,234</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Answered</span>
                  <span className="font-semibold text-success-500">89%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Active Users</span>
                  <span className="font-semibold">456</span>
                </div>
              </div>
            </div>

            {/* Guidelines */}
            <div className="glass-card rounded-2xl p-6">
              <h3 className="font-semibold mb-4">Posting Guidelines</h3>
              <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                <li>• Use logical notation (¬ ∧ ∨ → ↔)</li>
                <li>• Show your work and where you're stuck</li>
                <li>• Tag your question appropriately</li>
                <li>• Search before asking</li>
                <li>• Accept helpful answers</li>
              </ul>
            </div>
          </div>
        </div>

        {/* New Post Modal */}
        <AnimatePresence>
          {showNewPost && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50"
              onClick={() => setShowNewPost(false)}
            >
              <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.95, opacity: 0 }}
                onClick={(e) => e.stopPropagation()}
                className="w-full max-w-2xl glass-card rounded-2xl p-6"
              >
                <h2 className="text-xl font-semibold mb-4">Ask a Question</h2>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium mb-2">Title</label>
                    <input
                      type="text"
                      value={newPostTitle}
                      onChange={(e) => setNewPostTitle(e.target.value)}
                      placeholder="What's your logic question?"
                      className="w-full px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                               bg-white dark:bg-gray-800
                               focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-2">Details</label>
                    <textarea
                      value={newPostContent}
                      onChange={(e) => setNewPostContent(e.target.value)}
                      placeholder="Describe your problem in detail. Include any formulas or proof attempts..."
                      rows={6}
                      className="w-full px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                               bg-white dark:bg-gray-800 resize-none
                               focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium mb-2">Tags</label>
                    <div className="flex flex-wrap gap-2">
                      {['TFL', 'FOL', 'proof', 'truth-table', 'concepts', 'help'].map((tag) => (
                        <button
                          key={tag}
                          onClick={() => {
                            if (newPostTags.includes(tag)) {
                              setNewPostTags(newPostTags.filter(t => t !== tag));
                            } else {
                              setNewPostTags([...newPostTags, tag]);
                            }
                          }}
                          className={`px-3 py-1 rounded-full text-sm transition-colors
                            ${newPostTags.includes(tag)
                              ? 'bg-primary-500 text-white'
                              : 'bg-gray-100 dark:bg-gray-800'
                            }`}
                        >
                          {tag}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="flex justify-end gap-3 mt-6">
                  <button
                    onClick={() => setShowNewPost(false)}
                    className="px-4 py-2 rounded-lg border border-gray-200 dark:border-gray-700
                             hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    className="px-6 py-2 rounded-lg bg-primary-500 text-white font-medium
                             hover:bg-primary-600 transition-colors"
                  >
                    Post Question
                  </button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
