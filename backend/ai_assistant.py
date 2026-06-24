"""
AI Assistant — Step-by-step explanations, formula suggestions, and chat.
Works 100% offline using SymPy + knowledge base. Optionally uses Ollama.
"""

import re
import json
import os
import requests
import sympy as sp
from sympy import symbols, solve, simplify, diff, integrate, latex, sympify


OLLAMA_URL = os.environ.get('OLLAMA_URL', 'http://localhost:11434')
OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL', 'llama3')


# ── Formula Knowledge (built-in fallback) ─────────────────────────────────────

FORMULA_HINTS = {
    'quadratic': {
        'name': 'Quadratic Formula',
        'formula': 'x = (-b ± √(b²-4ac)) / 2a',
        'description': 'Solves any quadratic equation ax²+bx+c=0',
        'example': 'For x²-5x+6=0: a=1,b=-5,c=6 → x=3 or x=2'
    },
    'pythagoras': {
        'name': "Pythagorean Theorem",
        'formula': 'a² + b² = c²',
        'description': 'Relates the three sides of a right triangle',
        'example': 'If a=3, b=4 → c = √(9+16) = 5'
    },
    'derivative': {
        'name': 'Power Rule (Derivative)',
        'formula': 'd/dx[xⁿ] = n·xⁿ⁻¹',
        'description': 'Differentiate a power function',
        'example': 'd/dx[x³] = 3x²'
    },
    'integral': {
        'name': 'Power Rule (Integral)',
        'formula': '∫xⁿ dx = xⁿ⁺¹/(n+1) + C',
        'description': 'Integrate a power function',
        'example': '∫x² dx = x³/3 + C'
    },
    'compound_interest': {
        'name': 'Compound Interest',
        'formula': 'A = P(1 + r/n)^(nt)',
        'description': 'Calculate amount with compound interest',
        'example': 'P=1000, r=5%, n=12, t=2 → A=1104.94'
    },
    'emi': {
        'name': 'EMI Formula',
        'formula': 'EMI = P·r·(1+r)ⁿ / ((1+r)ⁿ-1)',
        'description': 'Monthly loan instalment',
        'example': 'Loan 100000, 8% pa, 24 months'
    },
    'normal_distribution': {
        'name': 'Normal Distribution PDF',
        'formula': 'f(x) = (1/σ√2π) · e^(−(x−μ)²/2σ²)',
        'description': 'Bell curve probability density function',
        'example': 'μ=0, σ=1 is the standard normal'
    },
    'newtons_law': {
        'name': "Newton's Second Law",
        'formula': 'F = ma',
        'description': 'Net force equals mass times acceleration',
        'example': 'm=5kg, a=3m/s² → F=15N'
    },
    'ohms_law': {
        'name': "Ohm's Law",
        'formula': 'V = IR',
        'description': 'Voltage = Current × Resistance',
        'example': 'I=2A, R=5Ω → V=10V'
    },
    'kinetic_energy': {
        'name': 'Kinetic Energy',
        'formula': 'KE = ½mv²',
        'description': 'Energy of a moving object',
        'example': 'm=2kg, v=3m/s → KE=9J'
    },
    'mean': {
        'name': 'Arithmetic Mean',
        'formula': 'μ = (x₁+x₂+…+xₙ) / n',
        'description': 'Average of a dataset',
        'example': '[1,2,3,4,5] → μ = 3'
    },
    'std_dev': {
        'name': 'Standard Deviation',
        'formula': 'σ = √[Σ(xᵢ−μ)²/n]',
        'description': 'Measure of spread in a dataset',
        'example': 'Higher σ = more spread out'
    },
    'binomial': {
        'name': 'Binomial Theorem',
        'formula': '(a+b)ⁿ = Σ C(n,k)·aⁿ⁻ᵏ·bᵏ',
        'description': 'Expand a binomial raised to a power',
        'example': '(x+1)² = x²+2x+1'
    },
    'logarithm': {
        'name': 'Logarithm Properties',
        'formula': 'log(ab)=log(a)+log(b), log(aⁿ)=n·log(a)',
        'description': 'Key logarithm identities',
        'example': 'log₁₀(100) = 2'
    },
    'eulers_formula': {
        'name': "Euler's Formula",
        'formula': 'e^(iθ) = cos(θ) + i·sin(θ)',
        'description': 'Connects exponential with trigonometry',
        'example': 'e^(iπ) + 1 = 0 (Euler\'s identity)'
    },
}

# ── Keyword → formula mappings ────────────────────────────────────────────────

KEYWORD_MAP = {
    'quadratic':          'quadratic',
    'ax2':                'quadratic',
    'pythagor':           'pythagoras',
    'right triangle':     'pythagoras',
    'hypotenuse':         'pythagoras',
    'derivative':         'derivative',
    'differentiat':       'derivative',
    'integral':           'integral',
    'integrat':           'integral',
    'compound interest':  'compound_interest',
    'emi':                'emi',
    'loan':               'emi',
    'normal dist':        'normal_distribution',
    'bell curve':         'normal_distribution',
    'newton':             'newtons_law',
    'force':              'newtons_law',
    'ohm':                'ohms_law',
    'voltage':            'ohms_law',
    'kinetic':            'kinetic_energy',
    'mean':               'mean',
    'average':            'mean',
    'std dev':            'std_dev',
    'standard deviation': 'std_dev',
    'binomial':           'binomial',
    'logarithm':          'logarithm',
    'log':                'logarithm',
    'euler':              'eulers_formula',
}


class AIAssistant:
    def __init__(self):
        self._ollama_available = None   # lazy-checked on first use
        self._x = symbols('x')
        self._ns = {
            'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan,
            'log': sp.log, 'ln': sp.log, 'exp': sp.exp,
            'sqrt': sp.sqrt, 'abs': sp.Abs, 'factorial': sp.factorial,
            'pi': sp.pi, 'e': sp.E, 'x': self._x,
        }

    # ── Ollama connectivity ───────────────────────────────────────────────────

    def _check_ollama(self) -> bool:
        if self._ollama_available is not None:
            return self._ollama_available
        try:
            r = requests.get(f'{OLLAMA_URL}/api/tags', timeout=2)
            self._ollama_available = r.status_code == 200
        except Exception:
            self._ollama_available = False
        return self._ollama_available

    def _ollama_generate(self, prompt: str) -> str:
        """Call Ollama local LLM — returns empty string on failure"""
        try:
            r = requests.post(
                f'{OLLAMA_URL}/api/generate',
                json={'model': OLLAMA_MODEL, 'prompt': prompt, 'stream': False},
                timeout=60
            )
            if r.status_code == 200:
                return r.json().get('response', '')
        except Exception:
            pass
        return ''

    # ── Step-by-step Explanation ──────────────────────────────────────────────

    def explain_calculation(self, expression: str, result: str, mode: str) -> dict:
        """Generate a human-readable step-by-step explanation"""
        steps = []
        explanation = ''
        tips = []

        try:
            sym = sympify(expression, locals=self._ns)

            if mode in ('basic', 'scientific'):
                # SymPy breakdown
                args = sym.args
                if args:
                    steps.append({'step': 1, 'desc': 'Parse expression', 'value': str(sym)})
                    for i, arg in enumerate(args[:6], 2):
                        steps.append({'step': i, 'desc': f'Sub-expression {i-1}', 'value': str(arg.evalf(6))})
                else:
                    steps.append({'step': 1, 'desc': 'Direct computation', 'value': expression})
                steps.append({'step': len(steps)+1, 'desc': 'Final result', 'value': result})
                explanation = self._rule_based_explain(expression, sym)
                tips = self._get_tips(expression)

            elif mode == 'symbolic':
                simp = simplify(sym)
                deriv = diff(sym, self._x)
                steps = [
                    {'step': 1, 'desc': 'Original expression', 'value': str(sym)},
                    {'step': 2, 'desc': 'Apply simplification rules', 'value': str(simp)},
                    {'step': 3, 'desc': 'Check derivative d/dx', 'value': str(deriv)},
                ]
                explanation = f'The expression {expression} simplifies to {simp}. Its derivative with respect to x is {deriv}.'
                tips = ['Use expand() to see full polynomial form', 'Use factor() to find roots']

            elif mode == 'equation':
                steps = [
                    {'step': 1, 'desc': 'Identify equation type', 'value': self._detect_type(expression)},
                    {'step': 2, 'desc': 'Rearrange to f(x)=0', 'value': ''},
                    {'step': 3, 'desc': 'Apply appropriate solver', 'value': ''},
                    {'step': 4, 'desc': 'Solutions', 'value': result},
                ]
                explanation = f'The equation {expression} was solved symbolically. Solutions: {result}'

            # Try Ollama for richer explanation
            if self._check_ollama():
                prompt = (
                    f"Explain this math calculation step by step in simple English:\n"
                    f"Expression: {expression}\nResult: {result}\nMode: {mode}\n"
                    f"Keep it concise and educational (max 150 words)."
                )
                llm_resp = self._ollama_generate(prompt)
                if llm_resp:
                    explanation = llm_resp

        except Exception as e:
            steps = [{'step': 1, 'desc': 'Computation', 'value': f'{expression} = {result}'}]
            explanation = f'The calculation {expression} gives {result}.'

        return {
            'success': True,
            'steps': steps,
            'explanation': explanation,
            'tips': tips,
            'llm_used': self._check_ollama()
        }

    def _rule_based_explain(self, expr: str, sym) -> str:
        """Generate explanation using pattern matching"""
        expr_low = expr.lower()
        if 'sin' in expr_low or 'cos' in expr_low or 'tan' in expr_low:
            return (f'{expr} is a trigonometric expression. '
                    f'It evaluates using the unit circle: sin measures the y-coordinate, '
                    f'cos measures x-coordinate for a given angle.')
        elif 'log' in expr_low or 'ln' in expr_low:
            return (f'{expr} is a logarithmic expression. '
                    f'log(x) asks: "to what power must the base be raised to get x?"')
        elif 'sqrt' in expr_low or '**0.5' in expr:
            return (f'{expr} involves a square root. '
                    f'√x finds the number that, when squared, gives x.')
        elif 'factorial' in expr_low or '!' in expr:
            return f'{expr} uses factorial: n! = n × (n-1) × … × 1'
        elif '**' in expr or '^' in expr:
            return f'{expr} is an exponentiation. Computed as repeated multiplication.'
        else:
            return f'The expression {expr} is computed by following standard arithmetic order (PEMDAS).'

    def _detect_type(self, expr: str) -> str:
        try:
            x = symbols('x')
            sym = sympify(expr.replace('=','-(').split('=')[0] if '=' in expr else expr,
                         locals=self._ns)
            poly = sp.Poly(sym, x)
            deg = poly.degree()
            return {1: 'Linear equation', 2: 'Quadratic equation',
                    3: 'Cubic equation'}.get(deg, f'Polynomial (degree {deg})')
        except Exception:
            return 'Algebraic equation'

    def _get_tips(self, expr: str) -> list:
        tips = []
        expr_low = expr.lower()
        if '/' in expr:
            tips.append('Tip: Check for division by zero before evaluating fractions.')
        if 'sin' in expr_low or 'cos' in expr_low:
            tips.append('Tip: Ensure angles are in radians. Use deg_to_rad = angle × π/180.')
        if 'log' in expr_low:
            tips.append('Tip: Logarithm is undefined for non-positive numbers.')
        if '**' in expr or '^' in expr:
            tips.append('Tip: a^b = exp(b·ln(a)) for non-integer exponents.')
        if not tips:
            tips = ['Tip: Use scientific mode for functions like sin, log, sqrt, factorial.']
        return tips

    # ── Chat Interface ────────────────────────────────────────────────────────

    def chat(self, message: str, history: list) -> dict:
        """Handle AI chat with context memory"""
        msg_low = message.lower().strip()

        # 1. Try formula lookup
        formula_resp = self._formula_lookup(msg_low)
        if formula_resp:
            return {
                'success': True,
                'response': formula_resp['explanation'],
                'formula': formula_resp.get('formula'),
                'type': 'formula_lookup',
                'source': 'knowledge_base'
            }

        # 2. Try to detect and evaluate math expression
        math_resp = self._try_eval_from_message(message)
        if math_resp:
            return {
                'success': True,
                'response': math_resp,
                'type': 'calculation',
                'source': 'sympy'
            }

        # 3. Try Ollama
        if self._check_ollama():
            # Build context from history
            context = ''
            for h in history[-6:]:
                role = h.get('role', 'user')
                content = h.get('content', '')
                context += f'{role.capitalize()}: {content}\n'
            context += f'User: {message}\nAssistant:'

            prompt = (
                f"You are a mathematical assistant. Answer concisely and accurately.\n"
                f"If the user asks a math question, solve it step by step.\n\n"
                f"{context}"
            )
            resp = self._ollama_generate(prompt)
            if resp:
                return {'success': True, 'response': resp, 'type': 'llm', 'source': 'ollama'}

        # 4. Rule-based fallback
        fallback = self._rule_based_chat(msg_low)
        return {'success': True, 'response': fallback, 'type': 'rule_based', 'source': 'built_in'}

    def _formula_lookup(self, msg: str) -> dict | None:
        for keyword, key in KEYWORD_MAP.items():
            if keyword in msg:
                f = FORMULA_HINTS.get(key)
                if f:
                    return {
                        'explanation': (
                            f"**{f['name']}**\n\n"
                            f"Formula: `{f['formula']}`\n\n"
                            f"{f['description']}\n\n"
                            f"Example: {f['example']}"
                        ),
                        'formula': f['formula'],
                        'name': f['name']
                    }
        return None

    def _try_eval_from_message(self, msg: str) -> str | None:
        """Try to extract and evaluate a math expression from natural language"""
        # Strip common words
        cleaned = re.sub(r'\b(what is|calculate|compute|solve|evaluate|find|equals?|=)\b', '', msg, flags=re.I)
        cleaned = cleaned.strip().rstrip('?').strip()
        if not cleaned:
            return None
        try:
            sym = sympify(cleaned, locals=self._ns)
            result = float(sym.evalf())
            return f'**Result:** `{cleaned}` = **{result:.6g}**\n\nComputed using SymPy symbolic math engine.'
        except Exception:
            return None

    def _rule_based_chat(self, msg: str) -> str:
        if any(w in msg for w in ['hello', 'hi', 'hey']):
            return ('Hello! I\'m your AI Math Assistant. I can explain calculations, '
                    'look up formulas, solve equations, and answer math questions. '
                    'Try asking: "What is the quadratic formula?" or "Calculate sin(pi/6)"')
        if 'what can you' in msg or 'help' in msg:
            return ('I can help you with:\n'
                    '• **Formula explanations** — ask about any math formula\n'
                    '• **Step-by-step solutions** — explain any calculation\n'
                    '• **Equation solving** — linear, quadratic, polynomial\n'
                    '• **Statistics** — mean, variance, regression\n'
                    '• **Financial math** — EMI, compound interest\n'
                    '• **Unit conversions** — length, weight, temperature\n\n'
                    'For local LLM (Ollama), install Ollama and run: `ollama pull llama3`')
        if 'pi' in msg or 'π' in msg:
            return f'π (pi) ≈ **3.14159265358979...**\n\nIt\'s the ratio of a circle\'s circumference to its diameter.\nFun fact: π is irrational — it never terminates or repeats!'
        if 'prime' in msg:
            return ('Prime numbers are numbers > 1 divisible only by 1 and themselves.\n'
                    'First primes: 2, 3, 5, 7, 11, 13, 17, 19, 23...\n'
                    'The number 2 is the only even prime!')
        if 'fibonacci' in msg:
            fib = [0, 1]
            while len(fib) < 12:
                fib.append(fib[-1]+fib[-2])
            return f'**Fibonacci Sequence:** {fib}\n\nRule: F(n) = F(n-1) + F(n-2)\nThe golden ratio φ = 1.618... is the limit of consecutive Fibonacci ratios.'
        if 'infinity' in msg or '∞' in msg:
            return ('∞ (Infinity) is not a number — it\'s a concept representing something unbounded.\n'
                    'In calculus: lim(x→∞) of 1/x = 0\n'
                    'Georg Cantor showed there are different "sizes" of infinity!')
        return ('I\'m not sure how to answer that yet. Try:\n'
                '• Asking about a specific formula (e.g., "What is the quadratic formula?")\n'
                '• Typing a math expression (e.g., "What is sin(45)?")\n'
                '• For richer AI responses, install Ollama: https://ollama.ai')

    # ── Formula Suggestions ───────────────────────────────────────────────────

    def suggest_formulas(self, context: str) -> dict:
        """Suggest relevant formulas based on context"""
        context_low = context.lower()
        suggestions = []
        for keyword, key in KEYWORD_MAP.items():
            if keyword in context_low:
                f = FORMULA_HINTS.get(key)
                if f and f not in suggestions:
                    suggestions.append({
                        'key': key,
                        'name': f['name'],
                        'formula': f['formula'],
                        'description': f['description'],
                        'example': f['example']
                    })

        if not suggestions:
            # Default suggestions
            for key in list(FORMULA_HINTS.keys())[:4]:
                f = FORMULA_HINTS[key]
                suggestions.append({
                    'key': key,
                    'name': f['name'],
                    'formula': f['formula'],
                    'description': f['description'],
                    'example': f['example']
                })

        return {'success': True, 'suggestions': suggestions[:8]}
