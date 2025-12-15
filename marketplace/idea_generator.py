# idea_generator.py - Automatic Product Idea Generator
# Generates new product ideas for the AutomateHub marketplace

import random
import json
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from enum import Enum

# =============================================================================
# IDEA GENERATION ENGINE
# =============================================================================

class IdeaCategory(Enum):
    WORKFLOW = "workflow"
    EDUCATION = "education"
    PRODUCTIVITY = "productivity"
    DATA = "data"
    BUSINESS = "business"
    DEVELOPER = "developer"
    CAREER = "career"
    AUTOMATION = "automation"

class TargetAudience(Enum):
    STUDENTS = "students"
    PROFESSIONALS = "professionals"
    DEVELOPERS = "developers"
    SMALL_BUSINESS = "small_business"
    FREELANCERS = "freelancers"
    CONTENT_CREATORS = "content_creators"
    RESEARCHERS = "researchers"
    JOB_SEEKERS = "job_seekers"

@dataclass
class ProductIdea:
    id: str
    name: str
    tagline: str
    description: str
    category: IdeaCategory
    target_audience: List[TargetAudience]
    problem_solved: str
    key_features: List[str]
    suggested_price_range: tuple  # (min, max)
    complexity: str  # "simple", "medium", "complex"
    estimated_dev_hours: int
    revenue_potential: str  # "low", "medium", "high"
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    status: str = "new"  # "new", "approved", "in_development", "rejected"

# =============================================================================
# IDEA TEMPLATES & PATTERNS
# =============================================================================

# Problem patterns that tools can solve
PROBLEM_PATTERNS = {
    "workflow": [
        "spending too much time on {task}",
        "manually organizing {item} every day",
        "losing track of {item} across multiple {location}",
        "repetitive {task} eating up productive hours",
        "switching between {tool} and {tool} constantly",
        "no centralized way to manage {item}",
        "forgetting to {task} on schedule",
    ],
    "education": [
        "difficulty understanding {subject}",
        "no interactive way to practice {skill}",
        "boring traditional learning methods for {subject}",
        "lack of immediate feedback when learning {skill}",
        "no structured path to master {subject}",
        "forgetting {subject} concepts over time",
        "can't visualize {concept} clearly",
    ],
    "data": [
        "messy {data_type} that needs cleaning",
        "extracting {data_type} from {source}",
        "converting {format} to {format}",
        "analyzing patterns in {data_type}",
        "merging {data_type} from multiple sources",
    ],
    "automation": [
        "manually {task} that could be automated",
        "triggered actions when {event} happens",
        "scheduled {task} that runs unattended",
        "batch processing of {item}",
    ]
}

# Fill-in variables for templates
TEMPLATE_VARS = {
    "task": ["reporting", "data entry", "file organization", "email sorting", "scheduling",
             "tracking expenses", "updating spreadsheets", "backing up files", "logging activities",
             "generating documents", "sending reminders", "processing forms"],
    "item": ["files", "notes", "tasks", "projects", "contacts", "bookmarks", "passwords",
             "documents", "emails", "meetings", "deadlines", "ideas", "receipts"],
    "location": ["apps", "folders", "devices", "platforms", "accounts", "services"],
    "tool": ["Excel", "email", "calendar", "notes app", "browser", "file explorer"],
    "subject": ["programming", "mathematics", "logic", "statistics", "writing", "languages",
                "algorithms", "data structures", "design patterns", "system design"],
    "skill": ["coding", "problem-solving", "critical thinking", "debugging", "analysis"],
    "concept": ["data flows", "algorithms", "logic gates", "mathematical proofs", "relationships"],
    "data_type": ["CSV files", "JSON data", "spreadsheets", "database exports", "log files"],
    "source": ["PDFs", "websites", "emails", "documents", "images"],
    "format": ["CSV", "JSON", "Excel", "PDF", "Markdown"],
    "event": ["file changes", "new emails", "schedule triggers", "data updates"],
}

# Product name patterns
NAME_PATTERNS = {
    "workflow": [
        "{Action} {Item} Pro",
        "{Item} Flow Manager",
        "Auto{Action}",
        "{Item} Optimizer",
        "Smart {Item} Hub",
        "{Action} Wizard",
        "{Item} Sync Pro",
    ],
    "education": [
        "{Subject} Learner",
        "{Subject} Tutor Pro",
        "Learn {Subject} Interactive",
        "{Subject} Practice Lab",
        "{Subject} Master",
        "Visual {Subject}",
        "{Subject} Trainer",
    ],
    "productivity": [
        "{Item} Commander",
        "Quick {Action}",
        "{Action} Express",
        "{Item} Boost",
        "Power {Action}",
    ],
    "data": [
        "{Item} Cleaner Pro",
        "Data {Action} Tool",
        "{Format} Converter",
        "{Item} Extractor",
        "Smart {Action}",
    ]
}

NAME_VARS = {
    "Action": ["Organize", "Track", "Manage", "Process", "Clean", "Convert", "Extract",
               "Merge", "Sync", "Analyze", "Generate", "Automate", "Schedule"],
    "Item": ["File", "Task", "Note", "Document", "Data", "Report", "Workflow",
             "Project", "Time", "Expense", "Contact", "Meeting"],
    "Subject": ["Logic", "Math", "Coding", "Statistics", "Algorithm", "Database",
                "Python", "SQL", "Regex", "Git", "Terminal", "API"],
    "Format": ["CSV", "JSON", "PDF", "Excel", "Markdown"],
}

# Feature templates
FEATURE_TEMPLATES = {
    "workflow": [
        "Drag-and-drop interface",
        "Keyboard shortcuts for power users",
        "Custom automation rules",
        "Cloud sync across devices",
        "Export to multiple formats",
        "Undo/redo support",
        "Batch processing",
        "Search and filter",
        "Tags and categories",
        "Progress tracking",
        "Notifications and reminders",
        "Dark mode support",
        "Offline functionality",
        "API access for integrations",
    ],
    "education": [
        "Interactive exercises",
        "Progress tracking",
        "Spaced repetition",
        "Instant feedback",
        "Difficulty levels",
        "Achievement system",
        "Practice problems database",
        "Step-by-step solutions",
        "Visual explanations",
        "Quiz mode",
        "Performance analytics",
        "Custom learning paths",
        "Bookmark difficult concepts",
        "Export notes and progress",
    ],
    "data": [
        "Automatic format detection",
        "Preview before processing",
        "Batch file support",
        "Custom transformation rules",
        "Data validation",
        "Error reporting",
        "Export to multiple formats",
        "Processing history",
        "Undo changes",
        "Schedule automated runs",
    ],
    "productivity": [
        "One-click operation",
        "Customizable presets",
        "Batch processing",
        "Integration with popular tools",
        "Keyboard shortcuts",
        "Activity logging",
        "Scheduled automation",
        "Cloud backup",
    ]
}

# =============================================================================
# CURATED HIGH-VALUE IDEAS (Pre-defined quality ideas)
# =============================================================================

CURATED_IDEAS = [
    # WORKFLOW OPTIMIZATION TOOLS
    {
        "name": "Clipboard History Manager",
        "tagline": "Never lose copied text again",
        "category": "workflow",
        "description": "A powerful clipboard manager that saves everything you copy. Search through clipboard history, pin frequently used snippets, sync across devices, and organize clips into categories. Essential for developers, writers, and anyone who copies/pastes frequently.",
        "problem": "Losing important copied text when you copy something else",
        "features": ["Unlimited clipboard history", "Search and filter clips", "Pin favorite snippets", "Category organization", "Sync across devices", "Hotkey access", "Rich text and image support", "Export clips"],
        "audience": ["developers", "professionals", "content_creators"],
        "price_range": (15, 29),
        "complexity": "medium",
        "dev_hours": 40,
        "revenue": "medium"
    },
    {
        "name": "Meeting Notes Automator",
        "tagline": "Turn meetings into actionable tasks automatically",
        "category": "workflow",
        "description": "Record meetings, get automatic transcriptions, extract action items, and sync tasks to your project management tool. Never miss a follow-up again. Works with Zoom, Teams, Google Meet recordings.",
        "problem": "Losing track of action items and decisions from meetings",
        "features": ["Audio transcription", "Action item extraction", "Task sync to Todoist/Notion/Asana", "Meeting summary generation", "Searchable archive", "Speaker identification", "Export to multiple formats"],
        "audience": ["professionals", "small_business", "freelancers"],
        "price_range": (19, 49),
        "complexity": "complex",
        "dev_hours": 80,
        "revenue": "high"
    },
    {
        "name": "Daily Workflow Logger",
        "tagline": "Track what you actually do all day",
        "category": "workflow",
        "description": "Automatic activity tracking that shows where your time goes. Track active applications, browser tabs, and manual task entries. Generate weekly reports, identify time sinks, and optimize your workflow.",
        "problem": "Not knowing where your time goes during the workday",
        "features": ["Automatic app tracking", "Manual time entries", "Category tagging", "Weekly reports", "Productivity scores", "Goal setting", "Distraction alerts", "Export timesheet"],
        "audience": ["professionals", "freelancers", "developers"],
        "price_range": (12, 25),
        "complexity": "medium",
        "dev_hours": 50,
        "revenue": "medium"
    },
    {
        "name": "Smart Bookmark Manager",
        "tagline": "AI-powered bookmark organization",
        "category": "workflow",
        "description": "Automatically categorize and tag bookmarks using AI. Search through bookmark content (not just titles), detect dead links, and get smart recommendations. Sync across browsers.",
        "problem": "Messy, unsearchable bookmark folders with hundreds of links",
        "features": ["Auto-categorization", "Full-text search", "Dead link detection", "Tag suggestions", "Cross-browser sync", "Bookmark sharing", "Reading list mode", "Export/import"],
        "audience": ["developers", "researchers", "professionals"],
        "price_range": (9, 19),
        "complexity": "medium",
        "dev_hours": 45,
        "revenue": "medium"
    },
    {
        "name": "Email Template Engine",
        "tagline": "Send personalized emails at scale",
        "category": "workflow",
        "description": "Create email templates with smart variables, schedule sends, track opens, and manage follow-up sequences. Perfect for sales outreach, customer support, and marketing.",
        "problem": "Writing the same emails over and over with small variations",
        "features": ["Template library", "Variable insertion", "CSV import for bulk sends", "Schedule emails", "Follow-up sequences", "Open tracking", "A/B testing", "Gmail/Outlook integration"],
        "audience": ["small_business", "freelancers", "job_seekers"],
        "price_range": (19, 39),
        "complexity": "medium",
        "dev_hours": 55,
        "revenue": "high"
    },

    # EDUCATIONAL TOOLS
    {
        "name": "Regex Practice Lab",
        "tagline": "Master regular expressions through practice",
        "category": "education",
        "description": "Interactive regex learning platform with 200+ challenges from beginner to expert. Real-time pattern matching, visual regex breakdown, and explanations for each component. Essential for developers and data analysts.",
        "problem": "Regex is hard to learn and easy to forget",
        "features": ["200+ practice challenges", "Real-time matching", "Visual pattern breakdown", "Difficulty progression", "Cheat sheet included", "Common patterns library", "Custom test strings", "Progress tracking"],
        "audience": ["developers", "students", "researchers"],
        "price_range": (19, 39),
        "complexity": "medium",
        "dev_hours": 60,
        "revenue": "high"
    },
    {
        "name": "SQL Query Trainer",
        "tagline": "Learn SQL by writing real queries",
        "category": "education",
        "description": "Practice SQL with a real database environment. 150+ challenges covering SELECT, JOIN, subqueries, window functions, and optimization. Instant feedback and multiple solution approaches.",
        "problem": "Learning SQL syntax without real database practice",
        "features": ["Real database environment", "150+ challenges", "Instant query feedback", "Multiple difficulty levels", "Performance optimization tips", "Schema visualization", "Solution explanations", "Progress tracking"],
        "audience": ["developers", "students", "researchers"],
        "price_range": (29, 59),
        "complexity": "complex",
        "dev_hours": 80,
        "revenue": "high"
    },
    {
        "name": "Algorithm Visualizer",
        "tagline": "See algorithms in action",
        "category": "education",
        "description": "Visual, step-by-step animations of 50+ algorithms. Sorting, searching, graph algorithms, dynamic programming. Control speed, step through manually, and understand complexity.",
        "problem": "Difficulty understanding how algorithms work internally",
        "features": ["50+ algorithms visualized", "Step-by-step mode", "Speed control", "Complexity analysis", "Code alongside visualization", "Custom input data", "Comparison mode", "Export animations"],
        "audience": ["students", "developers"],
        "price_range": (19, 39),
        "complexity": "complex",
        "dev_hours": 70,
        "revenue": "medium"
    },
    {
        "name": "Git Simulation Trainer",
        "tagline": "Learn Git without breaking things",
        "category": "education",
        "description": "Safe sandbox environment to practice Git commands. Visual commit graph, branch operations, merge conflicts, and rebasing. Make mistakes safely and understand what each command does.",
        "problem": "Fear of using Git commands that might break things",
        "features": ["Safe sandbox environment", "Visual commit graph", "50+ exercises", "Merge conflict practice", "Rebase training", "Command explanations", "Undo any action", "Progress tracking"],
        "audience": ["developers", "students"],
        "price_range": (15, 29),
        "complexity": "medium",
        "dev_hours": 55,
        "revenue": "medium"
    },
    {
        "name": "Statistics Calculator & Tutor",
        "tagline": "Learn statistics while solving problems",
        "category": "education",
        "description": "Calculator that shows step-by-step solutions for statistical problems. Mean, median, standard deviation, hypothesis testing, regression analysis. Great for students and data analysts.",
        "problem": "Understanding the steps in statistical calculations",
        "features": ["Step-by-step solutions", "All common statistics", "Hypothesis testing", "Regression analysis", "Visual distributions", "Practice problems", "Formula reference", "Export calculations"],
        "audience": ["students", "researchers", "professionals"],
        "price_range": (19, 35),
        "complexity": "medium",
        "dev_hours": 50,
        "revenue": "medium"
    },
    {
        "name": "Typing Speed Trainer",
        "tagline": "Code faster with programming-focused typing",
        "category": "education",
        "description": "Typing practice designed for programmers. Practice typing code syntax, special characters, and common programming patterns. Track WPM for different languages and improve muscle memory.",
        "problem": "Slow typing speed especially with programming symbols",
        "features": ["Programming-focused lessons", "Language-specific practice (Python, JS, etc.)", "Special character drills", "WPM tracking", "Accuracy metrics", "Custom text practice", "Competitive mode", "Progress over time"],
        "audience": ["developers", "students"],
        "price_range": (9, 19),
        "complexity": "simple",
        "dev_hours": 30,
        "revenue": "medium"
    },

    # PRODUCTIVITY/DATA TOOLS
    {
        "name": "Screenshot Organizer",
        "tagline": "Auto-organize and search your screenshots",
        "category": "productivity",
        "description": "Automatically organize screenshots by application, date, and content (using OCR). Search text within screenshots, add tags, and find that screenshot you took months ago instantly.",
        "problem": "Cluttered screenshot folders with no organization",
        "features": ["Auto-organization", "OCR text search", "Tag system", "Quick preview", "Bulk operations", "Cloud backup", "Share links", "Annotation tools"],
        "audience": ["professionals", "developers", "content_creators"],
        "price_range": (15, 29),
        "complexity": "medium",
        "dev_hours": 45,
        "revenue": "medium"
    },
    {
        "name": "JSON/YAML Converter & Validator",
        "tagline": "Convert, validate, and format config files",
        "category": "data",
        "description": "Convert between JSON, YAML, TOML, and XML. Validate schemas, format/beautify, compare files, and generate sample data. Essential tool for developers working with configs.",
        "problem": "Manually converting and validating config file formats",
        "features": ["Multi-format conversion", "Schema validation", "Beautify/minify", "File comparison", "Sample data generator", "API for automation", "Batch processing", "Syntax highlighting"],
        "audience": ["developers"],
        "price_range": (15, 25),
        "complexity": "simple",
        "dev_hours": 35,
        "revenue": "medium"
    },
    {
        "name": "Personal Knowledge Base",
        "tagline": "Your second brain for notes and ideas",
        "category": "productivity",
        "description": "Markdown-based knowledge management with bi-directional linking, tags, and full-text search. Connect ideas, build a personal wiki, and never lose a thought again.",
        "problem": "Notes scattered across apps with no connections",
        "features": ["Bi-directional links", "Tag system", "Full-text search", "Graph visualization", "Daily notes", "Templates", "Export to multiple formats", "Offline first"],
        "audience": ["researchers", "professionals", "students"],
        "price_range": (19, 39),
        "complexity": "complex",
        "dev_hours": 90,
        "revenue": "high"
    },
    {
        "name": "Expense Tracker CLI",
        "tagline": "Track expenses from your terminal",
        "category": "productivity",
        "description": "Command-line expense tracker for developers. Quick entry, category tags, monthly reports, and CSV export. Syncs with a simple text file for ultimate portability.",
        "problem": "Expense apps are overkill for simple tracking needs",
        "features": ["CLI interface", "Quick entry syntax", "Category tags", "Monthly/yearly reports", "CSV export", "Plain text storage", "Budget alerts", "Multi-currency support"],
        "audience": ["developers", "freelancers"],
        "price_range": (9, 15),
        "complexity": "simple",
        "dev_hours": 25,
        "revenue": "low"
    },
    {
        "name": "API Response Mocker",
        "tagline": "Mock API responses for testing",
        "category": "developer",
        "description": "Create mock API endpoints instantly. Define response schemas, add delays, simulate errors, and test your frontend without a backend. Essential for frontend developers.",
        "problem": "Waiting for backend APIs during frontend development",
        "features": ["Instant mock endpoints", "Custom response schemas", "Delay simulation", "Error responses", "Request logging", "Share mock configs", "OpenAPI import", "Webhook testing"],
        "audience": ["developers"],
        "price_range": (19, 35),
        "complexity": "medium",
        "dev_hours": 50,
        "revenue": "medium"
    },
]

# =============================================================================
# IDEA GENERATOR CLASS
# =============================================================================

class IdeaGenerator:
    def __init__(self):
        self.generated_ideas: List[ProductIdea] = []
        self.idea_counter = 0

    def _generate_id(self) -> str:
        self.idea_counter += 1
        return f"idea-{self.idea_counter:04d}"

    def _fill_template(self, template: str, category: str) -> str:
        """Fill in a template string with random variables."""
        result = template
        for var, options in TEMPLATE_VARS.items():
            placeholder = "{" + var + "}"
            while placeholder in result:
                result = result.replace(placeholder, random.choice(options), 1)
        return result

    def _generate_name(self, category: str) -> str:
        """Generate a product name."""
        cat_key = category if category in NAME_PATTERNS else "productivity"
        pattern = random.choice(NAME_PATTERNS[cat_key])

        result = pattern
        for var, options in NAME_VARS.items():
            placeholder = "{" + var + "}"
            if placeholder in result:
                result = result.replace(placeholder, random.choice(options))
        return result

    def _generate_features(self, category: str, count: int = 6) -> List[str]:
        """Generate a list of features."""
        cat_key = category if category in FEATURE_TEMPLATES else "productivity"
        all_features = FEATURE_TEMPLATES[cat_key]
        return random.sample(all_features, min(count, len(all_features)))

    def generate_random_idea(self, category: Optional[str] = None) -> ProductIdea:
        """Generate a completely random idea."""
        if category is None:
            category = random.choice(list(IdeaCategory)).value

        cat_key = category if category in PROBLEM_PATTERNS else "workflow"
        problem_template = random.choice(PROBLEM_PATTERNS[cat_key])
        problem = self._fill_template(problem_template, category)

        name = self._generate_name(category)
        features = self._generate_features(category)

        # Generate pricing based on complexity
        complexity = random.choice(["simple", "medium", "complex"])
        price_ranges = {
            "simple": (9, 25),
            "medium": (19, 49),
            "complex": (39, 99)
        }
        dev_hours = {"simple": 30, "medium": 55, "complex": 85}

        idea = ProductIdea(
            id=self._generate_id(),
            name=name,
            tagline=f"Solve {problem}",
            description=f"A tool designed to help with {problem}. Streamline your workflow and save hours every week with this powerful automation solution.",
            category=IdeaCategory(category),
            target_audience=[random.choice(list(TargetAudience)) for _ in range(2)],
            problem_solved=problem,
            key_features=features,
            suggested_price_range=price_ranges[complexity],
            complexity=complexity,
            estimated_dev_hours=dev_hours[complexity],
            revenue_potential=random.choice(["low", "medium", "high"])
        )

        self.generated_ideas.append(idea)
        return idea

    def generate_curated_idea(self) -> Optional[ProductIdea]:
        """Return a high-quality curated idea."""
        if not CURATED_IDEAS:
            return None

        idea_data = random.choice(CURATED_IDEAS)

        audience_map = {
            "students": TargetAudience.STUDENTS,
            "professionals": TargetAudience.PROFESSIONALS,
            "developers": TargetAudience.DEVELOPERS,
            "small_business": TargetAudience.SMALL_BUSINESS,
            "freelancers": TargetAudience.FREELANCERS,
            "content_creators": TargetAudience.CONTENT_CREATORS,
            "researchers": TargetAudience.RESEARCHERS,
            "job_seekers": TargetAudience.JOB_SEEKERS,
        }

        category_map = {
            "workflow": IdeaCategory.WORKFLOW,
            "education": IdeaCategory.EDUCATION,
            "productivity": IdeaCategory.PRODUCTIVITY,
            "data": IdeaCategory.DATA,
            "developer": IdeaCategory.DEVELOPER,
        }

        idea = ProductIdea(
            id=self._generate_id(),
            name=idea_data["name"],
            tagline=idea_data["tagline"],
            description=idea_data["description"],
            category=category_map.get(idea_data["category"], IdeaCategory.PRODUCTIVITY),
            target_audience=[audience_map[a] for a in idea_data["audience"]],
            problem_solved=idea_data["problem"],
            key_features=idea_data["features"],
            suggested_price_range=idea_data["price_range"],
            complexity=idea_data["complexity"],
            estimated_dev_hours=idea_data["dev_hours"],
            revenue_potential=idea_data["revenue"]
        )

        self.generated_ideas.append(idea)
        return idea

    def generate_batch(self, count: int = 5, category: Optional[str] = None,
                       include_curated: bool = True) -> List[ProductIdea]:
        """Generate multiple ideas at once."""
        ideas = []

        # Mix curated and random ideas
        curated_count = count // 2 if include_curated else 0
        random_count = count - curated_count

        for _ in range(curated_count):
            idea = self.generate_curated_idea()
            if idea:
                ideas.append(idea)

        for _ in range(random_count):
            ideas.append(self.generate_random_idea(category))

        random.shuffle(ideas)
        return ideas

    def export_ideas(self, filename: str = "generated_ideas.json"):
        """Export all generated ideas to JSON."""
        ideas_data = []
        for idea in self.generated_ideas:
            idea_dict = asdict(idea)
            idea_dict['category'] = idea.category.value
            idea_dict['target_audience'] = [a.value for a in idea.target_audience]
            ideas_data.append(idea_dict)

        with open(filename, 'w') as f:
            json.dump(ideas_data, f, indent=2)

        return filename

    def get_idea_summary(self, idea: ProductIdea) -> str:
        """Get a formatted summary of an idea."""
        return f"""
{'='*60}
{idea.name}
{'='*60}
Tagline: {idea.tagline}
Category: {idea.category.value.upper()}
Complexity: {idea.complexity} | Dev Hours: ~{idea.estimated_dev_hours}
Price Range: ${idea.suggested_price_range[0]} - ${idea.suggested_price_range[1]}
Revenue Potential: {idea.revenue_potential.upper()}

PROBLEM SOLVED:
{idea.problem_solved}

DESCRIPTION:
{idea.description}

KEY FEATURES:
{chr(10).join(f'  - {f}' for f in idea.key_features)}

TARGET AUDIENCE:
{', '.join(a.value.replace('_', ' ').title() for a in idea.target_audience)}
{'='*60}
"""

# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    generator = IdeaGenerator()

    print("\n" + "="*60)
    print("  AUTOMATEHUB PRODUCT IDEA GENERATOR")
    print("="*60)

    while True:
        print("\nOptions:")
        print("  1. Generate curated idea (high quality)")
        print("  2. Generate random idea")
        print("  3. Generate batch (5 ideas)")
        print("  4. Generate by category")
        print("  5. Export all ideas to JSON")
        print("  6. Show all generated ideas")
        print("  7. Exit")

        choice = input("\nChoice (1-7): ").strip()

        if choice == "1":
            idea = generator.generate_curated_idea()
            if idea:
                print(generator.get_idea_summary(idea))
            else:
                print("No curated ideas available.")

        elif choice == "2":
            idea = generator.generate_random_idea()
            print(generator.get_idea_summary(idea))

        elif choice == "3":
            ideas = generator.generate_batch(5)
            for idea in ideas:
                print(generator.get_idea_summary(idea))

        elif choice == "4":
            print("\nCategories:")
            for cat in IdeaCategory:
                print(f"  - {cat.value}")
            cat_choice = input("Enter category: ").strip().lower()
            if cat_choice in [c.value for c in IdeaCategory]:
                idea = generator.generate_random_idea(cat_choice)
                print(generator.get_idea_summary(idea))
            else:
                print("Invalid category.")

        elif choice == "5":
            if generator.generated_ideas:
                filename = generator.export_ideas()
                print(f"\nExported {len(generator.generated_ideas)} ideas to {filename}")
            else:
                print("No ideas generated yet.")

        elif choice == "6":
            if generator.generated_ideas:
                print(f"\nTotal ideas generated: {len(generator.generated_ideas)}")
                for idea in generator.generated_ideas:
                    print(f"  [{idea.id}] {idea.name} ({idea.category.value})")
            else:
                print("No ideas generated yet.")

        elif choice == "7":
            print("\nGoodbye! Happy building!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
