# product_catalog.py - Product Catalog for Automation Marketplace
# Defines all products, pricing, and categories

from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

class ProductType(Enum):
    ONE_TIME = "one_time"
    SUBSCRIPTION = "subscription"
    BUNDLE = "bundle"

class Category(Enum):
    CAREER = "career"
    BUSINESS = "business"
    DATA = "data"
    PRODUCTIVITY = "productivity"
    DEVELOPER = "developer"
    EDUCATION = "education"
    WORKFLOW = "workflow"

@dataclass
class PricingTier:
    name: str
    price: float  # USD
    interval: Optional[str] = None  # "month", "year", or None for one-time
    features: List[str] = field(default_factory=list)
    stripe_price_id: Optional[str] = None  # For Stripe integration

@dataclass
class Product:
    id: str
    name: str
    tagline: str
    description: str
    category: Category
    product_type: ProductType
    pricing: List[PricingTier]
    features: List[str]
    icon: str = "📦"
    demo_url: Optional[str] = None
    download_url: Optional[str] = None
    is_featured: bool = False
    is_active: bool = True


# =============================================================================
# PRODUCT CATALOG
# =============================================================================

PRODUCTS = {
    # -------------------------------------------------------------------------
    # CAREER TOOLS
    # -------------------------------------------------------------------------
    "ats-resume-optimizer": Product(
        id="ats-resume-optimizer",
        name="ATS Resume Optimizer",
        tagline="Beat applicant tracking systems and land more interviews",
        description="""
        AI-powered resume optimization that analyzes your resume against job descriptions
        and provides actionable improvements. Uses advanced NLP to identify missing keywords,
        optimize formatting, and increase your ATS score.

        Perfect for job seekers who want to stand out in the automated screening process.
        """,
        category=Category.CAREER,
        product_type=ProductType.SUBSCRIPTION,
        icon="📄",
        is_featured=True,
        features=[
            "AI-powered resume analysis",
            "Keyword gap identification",
            "ATS score calculation",
            "Optimized content suggestions",
            "Professional PDF reports",
            "Multiple job description comparison",
            "Privacy-first (local AI option)",
        ],
        pricing=[
            PricingTier(
                name="Single Analysis",
                price=29.00,
                features=["1 resume analysis", "PDF report", "Optimization tips"]
            ),
            PricingTier(
                name="Job Seeker",
                price=19.00,
                interval="month",
                features=["Unlimited analyses", "PDF reports", "Priority processing"]
            ),
            PricingTier(
                name="Career Pro",
                price=49.00,
                interval="month",
                features=["Everything in Job Seeker", "API access", "White-label reports", "Bulk processing"]
            ),
        ]
    ),

    "job-application-tracker": Product(
        id="job-application-tracker",
        name="Job Application Tracker",
        tagline="Never lose track of your job search again",
        description="""
        Comprehensive job application tracking system. Log applications, set follow-up
        reminders, track interview stages, and analyze your job search performance.

        Integrates with your resume optimizer for a complete job search solution.
        """,
        category=Category.CAREER,
        product_type=ProductType.ONE_TIME,
        icon="📋",
        features=[
            "Application logging",
            "Follow-up reminders",
            "Interview stage tracking",
            "Performance analytics",
            "Export to Excel/CSV",
            "Email integration",
        ],
        pricing=[
            PricingTier(
                name="Lifetime",
                price=39.00,
                features=["Full application", "Free updates", "Email support"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # BUSINESS TOOLS
    # -------------------------------------------------------------------------
    "invoice-processor": Product(
        id="invoice-processor",
        name="Invoice & Receipt Processor",
        tagline="Automate your bookkeeping data entry",
        description="""
        Extract data from invoices and receipts automatically. Upload PDFs or images,
        and get structured data ready for your accounting software.

        Supports QuickBooks, Excel export, and custom formats. Save hours of manual
        data entry every week.
        """,
        category=Category.BUSINESS,
        product_type=ProductType.SUBSCRIPTION,
        icon="🧾",
        is_featured=True,
        features=[
            "PDF & image processing",
            "AI-powered data extraction",
            "QuickBooks integration",
            "Excel/CSV export",
            "Batch processing",
            "Receipt categorization",
            "Tax-ready reports",
        ],
        pricing=[
            PricingTier(
                name="Starter",
                price=29.00,
                interval="month",
                features=["200 documents/month", "Excel export", "Email support"]
            ),
            PricingTier(
                name="Professional",
                price=79.00,
                interval="month",
                features=["1,000 documents/month", "QuickBooks integration", "Priority support"]
            ),
            PricingTier(
                name="Business",
                price=199.00,
                interval="month",
                features=["Unlimited documents", "API access", "Custom integrations", "Dedicated support"]
            ),
        ]
    ),

    "email-list-cleaner": Product(
        id="email-list-cleaner",
        name="Email List Cleaner",
        tagline="Clean and validate your email lists instantly",
        description="""
        Remove duplicates, fix formatting issues, validate email syntax, and identify
        potentially invalid addresses. Essential for email marketers and sales teams.

        Upload your list, get a clean, validated list back in seconds.
        """,
        category=Category.BUSINESS,
        product_type=ProductType.ONE_TIME,
        icon="📧",
        features=[
            "Duplicate removal",
            "Syntax validation",
            "Domain verification",
            "Formatting fixes",
            "Bulk processing",
            "Export cleaned list",
        ],
        pricing=[
            PricingTier(
                name="Basic",
                price=19.00,
                features=["Up to 10,000 emails", "Duplicate removal", "Syntax check"]
            ),
            PricingTier(
                name="Pro",
                price=49.00,
                features=["Unlimited emails", "Domain verification", "Priority processing"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # DATA TOOLS
    # -------------------------------------------------------------------------
    "excel-csv-cleaner": Product(
        id="excel-csv-cleaner",
        name="Excel & CSV Data Cleaner",
        tagline="Clean messy spreadsheets in seconds",
        description="""
        Automatically clean and standardize your spreadsheet data. Remove duplicates,
        fix formatting, standardize dates/phone numbers, and identify outliers.

        Perfect for data analysts, researchers, and anyone working with messy data.
        """,
        category=Category.DATA,
        product_type=ProductType.ONE_TIME,
        icon="📊",
        is_featured=True,
        features=[
            "Duplicate detection & removal",
            "Date standardization",
            "Phone/address formatting",
            "Outlier identification",
            "Column type detection",
            "Batch processing",
            "Detailed cleaning report",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=29.00,
                features=["Desktop application", "All cleaning features", "Free updates"]
            ),
            PricingTier(
                name="Team",
                price=99.00,
                features=["5 user licenses", "Priority support", "Custom rules"]
            ),
        ]
    ),

    "data-scraper-toolkit": Product(
        id="data-scraper-toolkit",
        name="Data Scraper Toolkit",
        tagline="Extract data from any website",
        description="""
        A collection of Python scripts and tools for ethical web scraping. Extract
        product data, prices, reviews, and more from popular websites.

        Includes templates for common use cases and documentation on responsible scraping.
        """,
        category=Category.DATA,
        product_type=ProductType.ONE_TIME,
        icon="🕷️",
        features=[
            "10+ scraper templates",
            "Anti-detection techniques",
            "Rate limiting built-in",
            "Export to CSV/JSON",
            "Documentation & tutorials",
            "Legal guidelines included",
        ],
        pricing=[
            PricingTier(
                name="Toolkit",
                price=79.00,
                features=["All templates", "Documentation", "Email support"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # PRODUCTIVITY TOOLS
    # -------------------------------------------------------------------------
    "file-renamer-pro": Product(
        id="file-renamer-pro",
        name="File Renamer Pro",
        tagline="Bulk rename files with powerful patterns",
        description="""
        Rename hundreds of files in seconds using patterns, regex, or AI-suggested names.
        Perfect for photographers, content creators, and anyone managing large file collections.
        """,
        category=Category.PRODUCTIVITY,
        product_type=ProductType.ONE_TIME,
        icon="📁",
        features=[
            "Pattern-based renaming",
            "Regex support",
            "Preview before applying",
            "Undo functionality",
            "EXIF data extraction",
            "Batch processing",
        ],
        pricing=[
            PricingTier(
                name="Personal",
                price=15.00,
                features=["Full application", "All features", "Free updates"]
            ),
        ]
    ),

    "pdf-toolkit": Product(
        id="pdf-toolkit",
        name="PDF Toolkit",
        tagline="Merge, split, and manipulate PDFs",
        description="""
        All-in-one PDF manipulation tool. Merge multiple PDFs, split large documents,
        extract pages, compress file size, and convert between formats.
        """,
        category=Category.PRODUCTIVITY,
        product_type=ProductType.ONE_TIME,
        icon="📑",
        features=[
            "Merge PDFs",
            "Split documents",
            "Extract pages",
            "Compress files",
            "Convert formats",
            "Batch processing",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=19.00,
                features=["All features", "Desktop app", "Free updates"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # DEVELOPER TOOLS
    # -------------------------------------------------------------------------
    "python-automation-templates": Product(
        id="python-automation-templates",
        name="Python Automation Templates",
        tagline="50+ ready-to-use automation scripts",
        description="""
        A collection of battle-tested Python scripts for common automation tasks.
        File management, data processing, web scraping, API integration, and more.

        Well-documented, customizable, and ready to use in your projects.
        """,
        category=Category.DEVELOPER,
        product_type=ProductType.ONE_TIME,
        icon="🐍",
        features=[
            "50+ automation scripts",
            "Full documentation",
            "Example use cases",
            "Customization guide",
            "Regular updates",
            "Discord community access",
        ],
        pricing=[
            PricingTier(
                name="Complete Bundle",
                price=49.00,
                features=["All templates", "Documentation", "Community access", "Updates"]
            ),
        ]
    ),

    "api-starter-kit": Product(
        id="api-starter-kit",
        name="API Starter Kit",
        tagline="Build and deploy APIs in minutes",
        description="""
        Boilerplate code for building production-ready APIs with Python. Includes
        authentication, rate limiting, documentation, and deployment scripts.

        FastAPI + Docker + AWS/Vercel deployment templates included.
        """,
        category=Category.DEVELOPER,
        product_type=ProductType.ONE_TIME,
        icon="🚀",
        features=[
            "FastAPI boilerplate",
            "Authentication system",
            "Rate limiting",
            "Auto documentation",
            "Docker setup",
            "Deployment scripts",
        ],
        pricing=[
            PricingTier(
                name="Starter Kit",
                price=39.00,
                features=["Complete codebase", "Documentation", "Video tutorial"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # EDUCATION TOOLS
    # -------------------------------------------------------------------------
    "logic-learning-platform": Product(
        id="logic-learning-platform",
        name="Logic Learning Platform",
        tagline="Master formal logic through interactive proofs",
        description="""
        A comprehensive platform for learning propositional and predicate logic.
        Work through structured lessons, practice with interactive proof builders,
        and test your skills with hundreds of exercises.

        Based on the forallx textbook, covering truth-functional logic, proofs,
        and formal semantics. Perfect for students, philosophy majors, and anyone
        wanting to sharpen their logical thinking.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.SUBSCRIPTION,
        icon="🧠",
        is_featured=True,
        features=[
            "Interactive proof checker",
            "200+ practice problems",
            "Step-by-step solutions",
            "Progress tracking",
            "Spaced repetition review",
            "Logic keyboard for symbols",
            "Community forum",
            "Certificate of completion",
        ],
        pricing=[
            PricingTier(
                name="Student",
                price=9.00,
                interval="month",
                features=["Full platform access", "Progress tracking", "Forum access"]
            ),
            PricingTier(
                name="Lifetime",
                price=79.00,
                features=["Permanent access", "All future updates", "Priority support"]
            ),
            PricingTier(
                name="Institution",
                price=299.00,
                interval="year",
                features=["50 student seats", "Admin dashboard", "Progress reports", "Custom branding"]
            ),
        ]
    ),

    "regex-practice-lab": Product(
        id="regex-practice-lab",
        name="Regex Practice Lab",
        tagline="Master regular expressions through practice",
        description="""
        Interactive regex learning platform with 200+ challenges from beginner to expert.
        Real-time pattern matching, visual regex breakdown, and explanations for each component.

        Essential for developers and data analysts who need to master text pattern matching.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.ONE_TIME,
        icon="🔍",
        features=[
            "200+ practice challenges",
            "Real-time pattern matching",
            "Visual pattern breakdown",
            "Difficulty progression",
            "Cheat sheet included",
            "Common patterns library",
            "Custom test strings",
            "Progress tracking",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=29.00,
                features=["Full platform access", "All challenges", "Cheat sheet"]
            ),
            PricingTier(
                name="Team",
                price=99.00,
                features=["5 user licenses", "Team progress dashboard", "Priority support"]
            ),
        ]
    ),

    "sql-query-trainer": Product(
        id="sql-query-trainer",
        name="SQL Query Trainer",
        tagline="Learn SQL by writing real queries",
        description="""
        Practice SQL with a real database environment. 150+ challenges covering SELECT, JOIN,
        subqueries, window functions, and query optimization.

        Instant feedback, multiple solution approaches, and performance tips.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.ONE_TIME,
        icon="📊",
        features=[
            "Real database environment",
            "150+ challenges",
            "Instant query feedback",
            "Multiple difficulty levels",
            "Performance optimization tips",
            "Schema visualization",
            "Solution explanations",
            "Progress tracking",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=39.00,
                features=["All challenges", "Database access", "Progress tracking"]
            ),
            PricingTier(
                name="Pro",
                price=79.00,
                features=["Everything in Standard", "Advanced optimization module", "Real-world datasets", "Certificate"]
            ),
        ]
    ),

    "algorithm-visualizer": Product(
        id="algorithm-visualizer",
        name="Algorithm Visualizer",
        tagline="See algorithms in action",
        description="""
        Visual, step-by-step animations of 50+ algorithms. Sorting, searching, graph algorithms,
        and dynamic programming. Control speed, step through manually, and understand complexity.

        Perfect for CS students, interview prep, and anyone wanting to truly understand algorithms.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.ONE_TIME,
        icon="📈",
        features=[
            "50+ algorithms visualized",
            "Step-by-step mode",
            "Speed control",
            "Complexity analysis",
            "Code alongside visualization",
            "Custom input data",
            "Comparison mode",
            "Export animations",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=29.00,
                features=["All visualizations", "Custom inputs", "Export feature"]
            ),
        ]
    ),

    "git-simulation-trainer": Product(
        id="git-simulation-trainer",
        name="Git Simulation Trainer",
        tagline="Learn Git without breaking things",
        description="""
        Safe sandbox environment to practice Git commands. Visual commit graph, branch operations,
        merge conflicts, and rebasing. Make mistakes safely and understand what each command does.

        Perfect for developers who want to master Git without fear.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.ONE_TIME,
        icon="🌳",
        features=[
            "Safe sandbox environment",
            "Visual commit graph",
            "50+ exercises",
            "Merge conflict practice",
            "Rebase training",
            "Command explanations",
            "Undo any action",
            "Progress tracking",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=19.00,
                features=["Full sandbox access", "All exercises", "Visual tools"]
            ),
        ]
    ),

    "typing-speed-trainer": Product(
        id="typing-speed-trainer",
        name="Code Typing Trainer",
        tagline="Type code faster with programming-focused practice",
        description="""
        Typing practice designed for programmers. Practice typing code syntax, special characters,
        and common programming patterns. Track WPM for different languages and improve muscle memory.

        Stop hunting for brackets and symbols - build real coding speed.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.ONE_TIME,
        icon="⌨️",
        features=[
            "Programming-focused lessons",
            "Language-specific practice",
            "Special character drills",
            "WPM tracking",
            "Accuracy metrics",
            "Custom text practice",
            "Competitive mode",
            "Progress over time",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=12.00,
                features=["All languages", "Progress tracking", "Competitive mode"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # WORKFLOW OPTIMIZATION TOOLS
    # -------------------------------------------------------------------------
    "clipboard-history-manager": Product(
        id="clipboard-history-manager",
        name="Clipboard History Manager",
        tagline="Never lose copied text again",
        description="""
        A powerful clipboard manager that saves everything you copy. Search through clipboard history,
        pin frequently used snippets, and organize clips into categories.

        Essential for developers, writers, and anyone who copies/pastes frequently.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="📋",
        features=[
            "Unlimited clipboard history",
            "Search and filter clips",
            "Pin favorite snippets",
            "Category organization",
            "Hotkey access",
            "Rich text and image support",
            "Export clips",
            "Privacy mode",
        ],
        pricing=[
            PricingTier(
                name="Personal",
                price=15.00,
                features=["Full application", "All features", "Free updates"]
            ),
            PricingTier(
                name="Pro",
                price=29.00,
                features=["Everything in Personal", "Cloud sync", "Cross-device access"]
            ),
        ]
    ),

    "meeting-notes-automator": Product(
        id="meeting-notes-automator",
        name="Meeting Notes Automator",
        tagline="Turn meetings into actionable tasks automatically",
        description="""
        Record meetings, get automatic transcriptions, extract action items, and sync tasks
        to your project management tool. Never miss a follow-up again.

        Works with Zoom, Teams, and Google Meet recordings.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.SUBSCRIPTION,
        icon="🎙️",
        is_featured=True,
        features=[
            "Audio transcription",
            "Action item extraction",
            "Task sync to Todoist/Notion/Asana",
            "Meeting summary generation",
            "Searchable archive",
            "Speaker identification",
            "Export to multiple formats",
            "Team sharing",
        ],
        pricing=[
            PricingTier(
                name="Starter",
                price=19.00,
                interval="month",
                features=["10 hours/month", "Transcription", "Action items"]
            ),
            PricingTier(
                name="Professional",
                price=39.00,
                interval="month",
                features=["50 hours/month", "All integrations", "Team features"]
            ),
            PricingTier(
                name="Business",
                price=99.00,
                interval="month",
                features=["Unlimited hours", "API access", "Custom integrations", "Priority support"]
            ),
        ]
    ),

    "daily-workflow-logger": Product(
        id="daily-workflow-logger",
        name="Daily Workflow Logger",
        tagline="Track what you actually do all day",
        description="""
        Automatic activity tracking that shows where your time goes. Track active applications,
        browser tabs, and manual task entries. Generate weekly reports and identify time sinks.

        Understand your productivity patterns and optimize your workflow.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="📊",
        features=[
            "Automatic app tracking",
            "Manual time entries",
            "Category tagging",
            "Weekly reports",
            "Productivity scores",
            "Goal setting",
            "Distraction alerts",
            "Export timesheet",
        ],
        pricing=[
            PricingTier(
                name="Personal",
                price=19.00,
                features=["Full tracking", "Reports", "Export"]
            ),
            PricingTier(
                name="Team",
                price=59.00,
                features=["5 users", "Team dashboard", "Manager reports"]
            ),
        ]
    ),

    "smart-bookmark-manager": Product(
        id="smart-bookmark-manager",
        name="Smart Bookmark Manager",
        tagline="AI-powered bookmark organization",
        description="""
        Automatically categorize and tag bookmarks using AI. Search through bookmark content
        (not just titles), detect dead links, and get smart recommendations.

        Finally tame your bookmark chaos.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="🔖",
        features=[
            "Auto-categorization",
            "Full-text search",
            "Dead link detection",
            "Tag suggestions",
            "Cross-browser sync",
            "Bookmark sharing",
            "Reading list mode",
            "Export/import",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=15.00,
                features=["All features", "Browser extension", "Free updates"]
            ),
        ]
    ),

    "email-template-engine": Product(
        id="email-template-engine",
        name="Email Template Engine",
        tagline="Send personalized emails at scale",
        description="""
        Create email templates with smart variables, schedule sends, track opens, and manage
        follow-up sequences. Perfect for sales outreach, customer support, and marketing.

        Stop writing the same emails over and over.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="📨",
        features=[
            "Template library",
            "Variable insertion",
            "CSV import for bulk sends",
            "Schedule emails",
            "Follow-up sequences",
            "Open tracking",
            "Gmail/Outlook integration",
            "Analytics dashboard",
        ],
        pricing=[
            PricingTier(
                name="Starter",
                price=29.00,
                features=["Unlimited templates", "100 sends/month", "Basic tracking"]
            ),
            PricingTier(
                name="Professional",
                price=59.00,
                features=["Everything in Starter", "Unlimited sends", "Sequences", "Full analytics"]
            ),
        ]
    ),

    "screenshot-organizer": Product(
        id="screenshot-organizer",
        name="Screenshot Organizer",
        tagline="Auto-organize and search your screenshots",
        description="""
        Automatically organize screenshots by application, date, and content (using OCR).
        Search text within screenshots, add tags, and find that screenshot you took months ago.

        Never dig through a messy screenshots folder again.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="📸",
        features=[
            "Auto-organization",
            "OCR text search",
            "Tag system",
            "Quick preview",
            "Bulk operations",
            "Cloud backup",
            "Share links",
            "Annotation tools",
        ],
        pricing=[
            PricingTier(
                name="Standard",
                price=19.00,
                features=["All features", "Unlimited screenshots", "Free updates"]
            ),
        ]
    ),

    "personal-knowledge-base": Product(
        id="personal-knowledge-base",
        name="Personal Knowledge Base",
        tagline="Your second brain for notes and ideas",
        description="""
        Markdown-based knowledge management with bi-directional linking, tags, and full-text search.
        Connect ideas, build a personal wiki, and never lose a thought again.

        Your own private Wikipedia for everything you learn.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.ONE_TIME,
        icon="🧠",
        is_featured=True,
        features=[
            "Bi-directional links",
            "Tag system",
            "Full-text search",
            "Graph visualization",
            "Daily notes",
            "Templates",
            "Export to multiple formats",
            "Offline first",
        ],
        pricing=[
            PricingTier(
                name="Personal",
                price=29.00,
                features=["Full application", "Unlimited notes", "Export"]
            ),
            PricingTier(
                name="Pro",
                price=49.00,
                features=["Everything in Personal", "Cloud sync", "Mobile access", "Priority support"]
            ),
        ]
    ),

    # -------------------------------------------------------------------------
    # BUNDLES
    # -------------------------------------------------------------------------
    "career-bundle": Product(
        id="career-bundle",
        name="Career Accelerator Bundle",
        tagline="Everything you need for your job search",
        description="""
        Complete career toolkit including ATS Resume Optimizer, Job Application Tracker,
        and interview preparation resources. Save 40% compared to buying separately.
        """,
        category=Category.CAREER,
        product_type=ProductType.BUNDLE,
        icon="🎯",
        is_featured=True,
        features=[
            "ATS Resume Optimizer (3 months)",
            "Job Application Tracker",
            "Interview prep templates",
            "Cover letter generator",
            "Salary negotiation guide",
        ],
        pricing=[
            PricingTier(
                name="Bundle",
                price=79.00,
                features=["All included products", "$50+ savings", "Priority support"]
            ),
        ]
    ),

    "business-automation-bundle": Product(
        id="business-automation-bundle",
        name="Business Automation Bundle",
        tagline="Automate your small business operations",
        description="""
        Essential automation tools for small businesses. Invoice processing, email
        management, data cleaning, and productivity tools. Save hours every week.
        """,
        category=Category.BUSINESS,
        product_type=ProductType.BUNDLE,
        icon="💼",
        features=[
            "Invoice Processor (3 months)",
            "Email List Cleaner",
            "Excel/CSV Cleaner",
            "File Renamer Pro",
            "PDF Toolkit",
        ],
        pricing=[
            PricingTier(
                name="Bundle",
                price=149.00,
                features=["All included products", "$80+ savings", "Priority support"]
            ),
        ]
    ),

    "education-bundle": Product(
        id="education-bundle",
        name="Developer Education Bundle",
        tagline="Master essential developer skills",
        description="""
        Complete learning toolkit for developers. Regex, SQL, Git, algorithms, and
        coding speed - everything you need to level up your technical skills.

        Save 50% compared to buying separately.
        """,
        category=Category.EDUCATION,
        product_type=ProductType.BUNDLE,
        icon="🎓",
        is_featured=True,
        features=[
            "Regex Practice Lab",
            "SQL Query Trainer",
            "Git Simulation Trainer",
            "Algorithm Visualizer",
            "Code Typing Trainer",
            "Logic Learning Platform (3 months)",
        ],
        pricing=[
            PricingTier(
                name="Individual",
                price=99.00,
                features=["All 6 products", "$80+ savings", "Lifetime access to one-time products"]
            ),
            PricingTier(
                name="Team (5 users)",
                price=349.00,
                features=["5 licenses", "Team dashboard", "Admin controls", "Progress reports"]
            ),
            PricingTier(
                name="Classroom (25 users)",
                price=699.00,
                features=["25 licenses", "Instructor dashboard", "Assignment integration", "Bulk progress export"]
            ),
        ]
    ),

    "workflow-optimization-bundle": Product(
        id="workflow-optimization-bundle",
        name="Workflow Optimization Bundle",
        tagline="Maximize your daily productivity",
        description="""
        Complete toolkit for optimizing your personal workflow. Clipboard management,
        screenshot organization, knowledge base, and more.

        Everything you need to work smarter, not harder.
        """,
        category=Category.WORKFLOW,
        product_type=ProductType.BUNDLE,
        icon="⚡",
        features=[
            "Clipboard History Manager",
            "Screenshot Organizer",
            "Smart Bookmark Manager",
            "Personal Knowledge Base",
            "Daily Workflow Logger",
            "Email Template Engine",
        ],
        pricing=[
            PricingTier(
                name="Personal",
                price=79.00,
                features=["All 6 tools", "$60+ savings", "Lifetime access"]
            ),
            PricingTier(
                name="Professional",
                price=129.00,
                features=["Everything in Personal", "Cloud sync features", "Priority support"]
            ),
        ]
    ),

    "complete-toolkit-bundle": Product(
        id="complete-toolkit-bundle",
        name="Complete AutomateHub Toolkit",
        tagline="Every tool we make - one incredible price",
        description="""
        Get access to our entire catalog of 25+ tools. Career tools, business automation,
        data processing, education platforms, and workflow optimization.

        The ultimate toolkit for professionals who want to automate everything.
        """,
        category=Category.PRODUCTIVITY,
        product_type=ProductType.BUNDLE,
        icon="🏆",
        is_featured=True,
        features=[
            "All Career Tools",
            "All Business Tools",
            "All Data Tools",
            "All Education Platforms",
            "All Workflow Tools",
            "All Productivity Tools",
            "Future products included",
            "Priority support for life",
        ],
        pricing=[
            PricingTier(
                name="Lifetime Access",
                price=499.00,
                features=["25+ tools", "All future tools", "Priority support", "$1000+ value"]
            ),
        ]
    ),
}


# =============================================================================
# VOLUME LICENSING
# =============================================================================

@dataclass
class VolumeLicense:
    product_id: str
    tier_name: str
    min_seats: int
    max_seats: int
    discount_percent: float
    price_per_seat: float

VOLUME_LICENSES = [
    # Education products - great for institutions
    VolumeLicense("logic-learning-platform", "Institution", 10, 50, 30, 6.00),
    VolumeLicense("logic-learning-platform", "Institution", 51, 200, 40, 4.50),
    VolumeLicense("logic-learning-platform", "Institution", 201, 1000, 50, 3.50),

    VolumeLicense("regex-practice-lab", "Team", 5, 25, 20, 19.00),
    VolumeLicense("regex-practice-lab", "Team", 26, 100, 35, 14.00),

    VolumeLicense("sql-query-trainer", "Team", 5, 25, 20, 25.00),
    VolumeLicense("sql-query-trainer", "Team", 26, 100, 35, 19.00),

    VolumeLicense("git-simulation-trainer", "Team", 5, 50, 25, 12.00),
    VolumeLicense("git-simulation-trainer", "Team", 51, 200, 40, 9.00),

    # Workflow tools - great for teams
    VolumeLicense("daily-workflow-logger", "Team", 5, 25, 20, 12.00),
    VolumeLicense("daily-workflow-logger", "Team", 26, 100, 35, 9.00),

    VolumeLicense("meeting-notes-automator", "Business", 5, 25, 15, 70.00),
    VolumeLicense("meeting-notes-automator", "Business", 26, 100, 30, 55.00),

    # Bundles - bulk pricing
    VolumeLicense("education-bundle", "Classroom", 25, 100, 25, 20.00),
    VolumeLicense("education-bundle", "Classroom", 101, 500, 40, 15.00),

    VolumeLicense("complete-toolkit-bundle", "Enterprise", 10, 50, 20, 350.00),
    VolumeLicense("complete-toolkit-bundle", "Enterprise", 51, 200, 35, 275.00),
]


def get_volume_pricing(product_id: str, seats: int) -> Optional[dict]:
    """Calculate volume pricing for a product."""
    for license in VOLUME_LICENSES:
        if license.product_id == product_id and license.min_seats <= seats <= license.max_seats:
            total_price = license.price_per_seat * seats
            original_product = get_product_by_id(product_id)
            if original_product:
                original_price = original_product.pricing[0].price * seats
                savings = original_price - total_price
                return {
                    "product_id": product_id,
                    "seats": seats,
                    "tier": license.tier_name,
                    "price_per_seat": license.price_per_seat,
                    "total_price": total_price,
                    "discount_percent": license.discount_percent,
                    "savings": savings,
                }
    return None


def get_available_volume_tiers(product_id: str) -> List[dict]:
    """Get all available volume tiers for a product."""
    tiers = []
    for license in VOLUME_LICENSES:
        if license.product_id == product_id:
            tiers.append({
                "tier": license.tier_name,
                "min_seats": license.min_seats,
                "max_seats": license.max_seats,
                "discount_percent": license.discount_percent,
                "price_per_seat": license.price_per_seat,
            })
    return tiers


def get_all_products() -> List[Product]:
    """Get all active products."""
    return [p for p in PRODUCTS.values() if p.is_active]

def get_featured_products() -> List[Product]:
    """Get featured products for homepage."""
    return [p for p in PRODUCTS.values() if p.is_featured and p.is_active]

def get_products_by_category(category: Category) -> List[Product]:
    """Get products filtered by category."""
    return [p for p in PRODUCTS.values() if p.category == category and p.is_active]

def get_product_by_id(product_id: str) -> Optional[Product]:
    """Get a single product by ID."""
    return PRODUCTS.get(product_id)

def get_categories_with_counts() -> dict:
    """Get all categories with product counts."""
    counts = {}
    for cat in Category:
        count = len([p for p in PRODUCTS.values() if p.category == cat and p.is_active])
        if count > 0:
            counts[cat] = count
    return counts


# Calculate totals for display
def get_catalog_stats() -> dict:
    """Get catalog statistics."""
    active = [p for p in PRODUCTS.values() if p.is_active]
    return {
        "total_products": len(active),
        "one_time_products": len([p for p in active if p.product_type == ProductType.ONE_TIME]),
        "subscription_products": len([p for p in active if p.product_type == ProductType.SUBSCRIPTION]),
        "bundles": len([p for p in active if p.product_type == ProductType.BUNDLE]),
        "categories": len(get_categories_with_counts()),
    }


if __name__ == "__main__":
    stats = get_catalog_stats()
    print("=" * 50)
    print("  PRODUCT CATALOG SUMMARY")
    print("=" * 50)
    print(f"Total Products: {stats['total_products']}")
    print(f"  - One-time: {stats['one_time_products']}")
    print(f"  - Subscriptions: {stats['subscription_products']}")
    print(f"  - Bundles: {stats['bundles']}")
    print(f"Categories: {stats['categories']}")
    print()
    print("Featured Products:")
    for p in get_featured_products():
        print(f"  {p.icon} {p.name} - {p.tagline}")
