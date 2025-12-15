# Logic Learning Platform

An AI-powered web application for learning formal logic, including Truth-Functional Logic (TFL) and First-Order Logic (FOL). Built for students studying from textbooks like *forallx: Cambridge*.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)
![Next.js](https://img.shields.io/badge/next.js-14-black.svg)

## Features

### Proof Solver
Automatically generate natural deduction proofs with step-by-step solutions.

```
Premises: P → Q, P
Conclusion: Q

Solution:
1. P → Q     Premise
2. P         Premise
3. Q         →E 1, 2
```

**24 Inference Rules Supported:**
- **Basic:** ∧I, ∧E, ∨I, ∨E, →I, →E, ↔I, ↔E, ¬I, ¬E, ⊥E
- **Derived:** MT, DN, DNI, DS, HS, CD
- **Replacement:** Comm, Assoc, DeM, MI, Trans, Exp

### Truth Tables
Generate truth tables for any TFL formula. Automatically identifies tautologies, contradictions, and contingent statements.

### Validity Checker
Check if arguments are valid using truth table analysis. Provides counterexamples for invalid arguments.

### Logic Keyboard
Built-in keyboard for entering logical symbols:
```
¬  ∧  ∨  →  ↔  ∀  ∃  ⊤  ⊥  ⊢  ⊨
```

### Learning Modules
Interactive lessons based on *forallx: Cambridge*, covering:
- Introduction to Arguments
- Sentential Logic (TFL)
- Truth Tables
- Natural Deduction for TFL
- First-Order Logic (FOL)
- Natural Deduction for FOL

### AI Tutor
Get personalized help powered by Claude AI. Ask questions, get hints, and understand concepts.

### Q&A Forum
Community-driven question and answer platform for logic students.

### Reference Database
Searchable database of:
- Definitions and terminology
- Inference rules with examples
- Important formulas and laws

## Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | PostgreSQL |
| AI | Claude API (Anthropic) |
| Styling | Tailwind CSS, Framer Motion |

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL (optional, for full features)

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/logic-learning-platform.git
cd logic-learning-platform
```

### 2. Backend Setup
```bash
cd backend

# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings (see Configuration section)

# Start the server
python test_server.py
```

The API will be available at `http://localhost:8000`

### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The app will be available at `http://localhost:3000`

## Configuration

### Backend (.env)
```env
# Database (optional - needed for user accounts, forum, progress tracking)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/logic_platform

# Authentication - Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
JWT_SECRET=your-secure-secret-key

# Claude AI - Get from https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-your-key-here

# CORS
CORS_ORIGINS=["http://localhost:3000"]

# Debug
DEBUG=true
```

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/solve` | POST | Solve a proof automatically |
| `/truth-table` | POST | Generate a truth table |
| `/validity` | POST | Check argument validity |
| `/parse` | POST | Parse a logical formula |
| `/health` | GET | Health check |

### Example: Solve a Proof
```bash
curl -X POST http://localhost:8000/solve \
  -H "Content-Type: application/json" \
  -d '{"premises": ["P -> Q", "P"], "conclusion": "Q"}'
```

Response:
```json
{
  "is_valid": true,
  "lines": [
    {"line_number": 1, "formula": "P → Q", "justification": "Premise"},
    {"line_number": 2, "formula": "P", "justification": "Premise"},
    {"line_number": 3, "formula": "Q", "justification": "→E 1, 2"}
  ]
}
```

## Project Structure

```
logic-learning-platform/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── config.py            # Configuration
│   │   ├── database.py          # Database connection
│   │   ├── models/              # SQLAlchemy models
│   │   ├── routers/             # API routes
│   │   ├── schemas/             # Pydantic schemas
│   │   └── services/
│   │       ├── proof_checker.py # Proof solving engine
│   │       ├── parser/          # TFL/FOL parsers
│   │       └── claude_service.py# AI integration
│   ├── scripts/
│   │   └── seed_database.py     # Database seeding
│   ├── requirements.txt
│   └── test_server.py           # Standalone test server
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx             # Landing page
│   │   ├── proof-checker/       # Proof solver UI
│   │   ├── chat/                # AI tutor
│   │   ├── translator/          # Logic translator
│   │   ├── learn/               # Learning modules
│   │   ├── forum/               # Q&A forum
│   │   └── database/            # Reference database
│   ├── components/
│   │   ├── logic-keyboard/      # Symbol input
│   │   └── ui/                  # UI components
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

## Supported Logic Notation

### Input Formats
The parser accepts multiple notation styles:

| Operator | Symbols Accepted |
|----------|-----------------|
| Negation | `~`, `!`, `¬`, `not` |
| Conjunction | `&`, `&&`, `∧`, `and` |
| Disjunction | `\|`, `\|\|`, `∨`, `or` |
| Conditional | `->`, `→`, `implies` |
| Biconditional | `<->`, `↔`, `iff` |

### Examples
```
P -> Q          # If P then Q
P & Q           # P and Q
P | Q           # P or Q
~P              # Not P
(P -> Q) & P    # Complex formula
```

## Docker Deployment

```bash
# Build and run all services
docker-compose up --build

# Or run individually
docker-compose up backend
docker-compose up frontend
```

## Testing

### Backend Tests
```bash
cd backend
python test_proof_checker.py  # Test proof engine
python test_simple.py         # Quick tests
```

### API Testing
```bash
# Health check
curl http://localhost:8000/health

# Solve proof
curl -X POST http://localhost:8000/solve \
  -H "Content-Type: application/json" \
  -d '{"premises": ["P -> Q", "~Q"], "conclusion": "~P"}'
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Acknowledgments

- Logic content based on [forallx: Cambridge](https://www.homepages.ucl.ac.uk/~uctytbu/OERs.html)
- AI powered by [Claude](https://www.anthropic.com/claude) from Anthropic

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

Built with help from [Claude Code](https://claude.ai/claude-code)
