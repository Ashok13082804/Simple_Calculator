"""
Knowledge Base — Loads JSON formula files and ingests into ChromaDB.
Also provides INLINE_KNOWLEDGE for keyword-fallback search.
"""

import os
import json
import logging

logger = logging.getLogger(__name__)

# ── Inline knowledge (always available, no dependencies) ─────────────────────

INLINE_KNOWLEDGE = [
    # Algebra
    {'id': 'alg_001', 'text': 'Quadratic formula: x = (-b ± √(b²-4ac)) / 2a. Solves ax²+bx+c=0. Discriminant Δ=b²-4ac: if Δ>0 two real roots, Δ=0 one root, Δ<0 complex roots.', 'tags': ['algebra', 'quadratic', 'roots', 'polynomial'], 'source': 'algebra.json', 'category': 'Algebra'},
    {'id': 'alg_002', 'text': 'Binomial theorem: (a+b)ⁿ = Σₖ C(n,k)·aⁿ⁻ᵏ·bᵏ. C(n,k)=n!/(k!(n-k)!). Example: (x+1)³ = x³+3x²+3x+1.', 'tags': ['algebra', 'binomial', 'expansion', 'combinatorics'], 'source': 'algebra.json', 'category': 'Algebra'},
    {'id': 'alg_003', 'text': 'Difference of squares: a²-b² = (a+b)(a-b). Sum of cubes: a³+b³=(a+b)(a²-ab+b²). Difference of cubes: a³-b³=(a-b)(a²+ab+b²).', 'tags': ['algebra', 'factoring', 'identities'], 'source': 'algebra.json', 'category': 'Algebra'},
    {'id': 'alg_004', 'text': 'Logarithm rules: log(ab)=log(a)+log(b), log(a/b)=log(a)-log(b), log(aⁿ)=n·log(a), log_b(x)=ln(x)/ln(b) (change of base).', 'tags': ['algebra', 'logarithm', 'log', 'rules'], 'source': 'algebra.json', 'category': 'Algebra'},
    {'id': 'alg_005', 'text': 'Arithmetic progression (AP): nth term aₙ=a+(n-1)d, sum Sₙ=n/2·(2a+(n-1)d). Geometric progression (GP): aₙ=a·rⁿ⁻¹, sum Sₙ=a(rⁿ-1)/(r-1).', 'tags': ['algebra', 'sequence', 'series', 'progression'], 'source': 'algebra.json', 'category': 'Algebra'},
    # Trigonometry
    {'id': 'trig_001', 'text': 'Pythagorean identity: sin²θ+cos²θ=1. Derived: tan²θ+1=sec²θ, 1+cot²θ=csc²θ. These hold for all angles θ.', 'tags': ['trigonometry', 'pythagorean', 'identity', 'sin', 'cos'], 'source': 'trigonometry.json', 'category': 'Trigonometry'},
    {'id': 'trig_002', 'text': 'Double angle formulas: sin(2θ)=2sin(θ)cos(θ), cos(2θ)=cos²θ-sin²θ=2cos²θ-1=1-2sin²θ, tan(2θ)=2tan(θ)/(1-tan²θ).', 'tags': ['trigonometry', 'double angle', 'identity'], 'source': 'trigonometry.json', 'category': 'Trigonometry'},
    {'id': 'trig_003', 'text': 'Angle addition: sin(A±B)=sinA·cosB±cosA·sinB. cos(A±B)=cosA·cosB∓sinA·sinB. tan(A+B)=(tanA+tanB)/(1-tanA·tanB).', 'tags': ['trigonometry', 'addition', 'angle', 'formula'], 'source': 'trigonometry.json', 'category': 'Trigonometry'},
    {'id': 'trig_004', 'text': 'Law of sines: a/sin(A)=b/sin(B)=c/sin(C)=2R. Law of cosines: c²=a²+b²-2ab·cos(C). Useful for non-right triangles.', 'tags': ['trigonometry', 'law of sines', 'law of cosines', 'triangle'], 'source': 'trigonometry.json', 'category': 'Trigonometry'},
    {'id': 'trig_005', 'text': 'Standard values: sin(0°)=0, sin(30°)=1/2, sin(45°)=√2/2, sin(60°)=√3/2, sin(90°)=1. cos is sin shifted by 90°.', 'tags': ['trigonometry', 'standard values', 'degrees', 'sin', 'cos'], 'source': 'trigonometry.json', 'category': 'Trigonometry'},
    # Calculus
    {'id': 'calc_001', 'text': 'Power rule: d/dx[xⁿ]=n·xⁿ⁻¹. Chain rule: d/dx[f(g(x))]=f\'(g(x))·g\'(x). Product rule: d/dx[uv]=u\'v+uv\'. Quotient rule: d/dx[u/v]=(u\'v-uv\')/v².', 'tags': ['calculus', 'derivative', 'differentiation', 'rules'], 'source': 'calculus.json', 'category': 'Calculus'},
    {'id': 'calc_002', 'text': 'Integration power rule: ∫xⁿdx=xⁿ⁺¹/(n+1)+C (n≠-1). ∫(1/x)dx=ln|x|+C. ∫eˣdx=eˣ+C. ∫sin(x)dx=-cos(x)+C. ∫cos(x)dx=sin(x)+C.', 'tags': ['calculus', 'integral', 'integration', 'antiderivative'], 'source': 'calculus.json', 'category': 'Calculus'},
    {'id': 'calc_003', 'text': 'Fundamental theorem of calculus: ∫ₐᵇ f(x)dx = F(b)-F(a) where F\'(x)=f(x). Connects differentiation and integration.', 'tags': ['calculus', 'fundamental theorem', 'definite integral'], 'source': 'calculus.json', 'category': 'Calculus'},
    {'id': 'calc_004', 'text': "L'Hôpital's rule: if lim f(x)/g(x) is 0/0 or ∞/∞, then lim f(x)/g(x) = lim f\'(x)/g\'(x). Useful for indeterminate forms.", 'tags': ['calculus', 'limit', "l'hopital", 'indeterminate'], 'source': 'calculus.json', 'category': 'Calculus'},
    {'id': 'calc_005', 'text': 'Taylor series: f(x) = f(a) + f\'(a)(x-a) + f\'\'(a)(x-a)²/2! + ... Maclaurin series (a=0): eˣ=1+x+x²/2!+..., sin(x)=x-x³/3!+...', 'tags': ['calculus', 'taylor series', 'maclaurin', 'series expansion'], 'source': 'calculus.json', 'category': 'Calculus'},
    # Statistics
    {'id': 'stat_001', 'text': 'Mean: μ=Σxᵢ/n. Median: middle value. Mode: most frequent. Variance: σ²=Σ(xᵢ-μ)²/n. Sample variance uses (n-1). Standard deviation σ=√variance.', 'tags': ['statistics', 'mean', 'median', 'mode', 'variance', 'std dev'], 'source': 'statistics.json', 'category': 'Statistics'},
    {'id': 'stat_002', 'text': 'Normal distribution: f(x)=(1/σ√2π)·e^(-(x-μ)²/2σ²). 68-95-99.7 rule: 68% within 1σ, 95% within 2σ, 99.7% within 3σ of mean.', 'tags': ['statistics', 'normal distribution', 'bell curve', 'probability'], 'source': 'statistics.json', 'category': 'Statistics'},
    {'id': 'stat_003', 'text': 'Pearson correlation: r=Σ(xᵢ-x̄)(yᵢ-ȳ)/√[Σ(xᵢ-x̄)²·Σ(yᵢ-ȳ)²]. r∈[-1,1]. r=1 perfect positive, r=-1 perfect negative, r=0 no linear correlation.', 'tags': ['statistics', 'correlation', 'pearson', 'regression'], 'source': 'statistics.json', 'category': 'Statistics'},
    {'id': 'stat_004', 'text': 'Binomial distribution: P(X=k)=C(n,k)·pᵏ·(1-p)ⁿ⁻ᵏ. Mean=np, Variance=np(1-p). Models number of successes in n independent trials.', 'tags': ['statistics', 'binomial', 'probability', 'distribution'], 'source': 'statistics.json', 'category': 'Statistics'},
    {'id': 'stat_005', 'text': 'Central limit theorem: sum/mean of many independent random variables approaches normal distribution regardless of the original distribution, as n→∞.', 'tags': ['statistics', 'central limit theorem', 'CLT', 'normal'], 'source': 'statistics.json', 'category': 'Statistics'},
    # Physics/Engineering
    {'id': 'phys_001', 'text': "Newton's laws: 1) Objects at rest stay at rest unless acted on. 2) F=ma (force=mass×acceleration). 3) Every action has equal and opposite reaction.", 'tags': ['physics', 'newton', 'force', 'mechanics'], 'source': 'formulas.json', 'category': 'Physics'},
    {'id': 'phys_002', 'text': "Ohm's law: V=IR (Voltage=Current×Resistance). Power: P=VI=I²R=V²/R. Kirchhoff's voltage law: sum of voltages in closed loop=0.", 'tags': ['physics', 'ohm', 'electrical', 'circuit', 'voltage'], 'source': 'formulas.json', 'category': 'Physics'},
    {'id': 'phys_003', 'text': 'Kinematic equations: v=u+at, s=ut+½at², v²=u²+2as, s=(u+v)t/2. Where u=initial velocity, v=final, a=acceleration, s=displacement, t=time.', 'tags': ['physics', 'kinematics', 'motion', 'velocity', 'acceleration'], 'source': 'formulas.json', 'category': 'Physics'},
    {'id': 'phys_004', 'text': 'Energy equations: KE=½mv² (kinetic), PE=mgh (gravitational potential), E=mc² (Einstein mass-energy), Power P=W/t=Fv.', 'tags': ['physics', 'energy', 'kinetic', 'potential', 'einstein'], 'source': 'formulas.json', 'category': 'Physics'},
    {'id': 'phys_005', 'text': 'Wave equation: v=fλ (velocity=frequency×wavelength). Period T=1/f. For sound in air v≈343m/s. For light c=3×10⁸m/s.', 'tags': ['physics', 'wave', 'frequency', 'wavelength', 'light', 'sound'], 'source': 'formulas.json', 'category': 'Physics'},
    # Financial
    {'id': 'fin_001', 'text': 'EMI formula: EMI=P·r(1+r)ⁿ/((1+r)ⁿ-1). P=principal, r=monthly rate (annual%/12/100), n=months. Total payment=EMI×n. Interest=Total-P.', 'tags': ['finance', 'emi', 'loan', 'mortgage'], 'source': 'formulas.json', 'category': 'Finance'},
    {'id': 'fin_002', 'text': 'Compound interest: A=P(1+r/n)^(nt). P=principal, r=annual rate, n=compounding frequency/year, t=years. CI=A-P.', 'tags': ['finance', 'compound interest', 'investment', 'growth'], 'source': 'formulas.json', 'category': 'Finance'},
    {'id': 'fin_003', 'text': 'Simple interest: SI=Prt. A=P+SI. Always less than compound interest for same rate and period (except first period).', 'tags': ['finance', 'simple interest', 'interest'], 'source': 'formulas.json', 'category': 'Finance'},
    {'id': 'fin_004', 'text': 'Rule of 72: approximate years to double money = 72/annual_rate%. E.g. at 8%, money doubles in ≈9 years.', 'tags': ['finance', 'rule of 72', 'doubling', 'investment'], 'source': 'formulas.json', 'category': 'Finance'},
    # Matrix
    {'id': 'mat_001', 'text': 'Matrix determinant 2×2: |A|=ad-bc for [[a,b],[c,d]]. For n×n: expand along any row/column. det(AB)=det(A)·det(B). det(Aᵀ)=det(A).', 'tags': ['matrix', 'determinant', 'linear algebra'], 'source': 'formulas.json', 'category': 'Linear Algebra'},
    {'id': 'mat_002', 'text': 'Matrix inverse: A⁻¹ exists iff det(A)≠0. A·A⁻¹=I. For 2×2: A⁻¹=(1/det)[[d,-b],[-c,a]]. Use Gauss-Jordan elimination for n×n.', 'tags': ['matrix', 'inverse', 'linear algebra', 'singular'], 'source': 'formulas.json', 'category': 'Linear Algebra'},
    {'id': 'mat_003', 'text': 'Eigenvalues: det(A-λI)=0. Eigenvectors satisfy (A-λI)v=0. Eigenvalues reveal principal axes of transformation, used in PCA, vibration analysis.', 'tags': ['matrix', 'eigenvalue', 'eigenvector', 'linear algebra'], 'source': 'formulas.json', 'category': 'Linear Algebra'},
    # Number theory
    {'id': 'num_001', 'text': "Euler's formula: e^(iπ)+1=0. e^(iθ)=cos(θ)+i·sin(θ). This connects five fundamental constants: e, i, π, 1, 0.", 'tags': ['complex', 'euler', 'number theory', 'beautiful equation'], 'source': 'formulas.json', 'category': 'Number Theory'},
    {'id': 'num_002', 'text': "Fundamental theorem of arithmetic: every integer >1 is either prime or uniquely factored into primes. GCD(a,b)=GCD(b, a mod b) (Euclidean algorithm).", 'tags': ['number theory', 'prime', 'gcd', 'factorization'], 'source': 'formulas.json', 'category': 'Number Theory'},
]


def initialize_knowledge_base():
    """Load knowledge base into ChromaDB if not already populated"""
    try:
        from backend.rag_engine import RAGEngine
        rag = RAGEngine()

        if not rag.is_ready():
            logger.info('[KB] RAG not ready — skipping vector ingestion.')
            return

        existing_count = rag.document_count()
        if existing_count >= len(INLINE_KNOWLEDGE):
            logger.info(f'[KB] Knowledge base already has {existing_count} docs — skipping.')
            return

        logger.info(f'[KB] Ingesting {len(INLINE_KNOWLEDGE)} knowledge base documents…')
        docs = [item['text'] for item in INLINE_KNOWLEDGE]
        ids  = [item['id']   for item in INLINE_KNOWLEDGE]
        metas = [{'source': item.get('source',''), 'category': item.get('category',''),
                  'tags': ','.join(item.get('tags',[]))} for item in INLINE_KNOWLEDGE]

        # Also load from JSON files if present
        kb_dir = os.path.join(os.path.dirname(__file__), '..', 'knowledge')
        extra_docs, extra_ids, extra_metas = [], [], []
        if os.path.isdir(kb_dir):
            for fname in os.listdir(kb_dir):
                if fname.endswith('.json'):
                    fpath = os.path.join(kb_dir, fname)
                    try:
                        with open(fpath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        for entry in data:
                            eid = entry.get('id', f'{fname}_{len(extra_ids)}')
                            if eid not in ids and eid not in extra_ids:
                                extra_docs.append(entry.get('text', ''))
                                extra_ids.append(eid)
                                extra_metas.append({
                                    'source': fname,
                                    'category': entry.get('category', ''),
                                    'tags': ','.join(entry.get('tags', []))
                                })
                    except Exception as fe:
                        logger.warning(f'[KB] Error loading {fname}: {fe}')

        all_docs   = docs   + extra_docs
        all_ids    = ids    + extra_ids
        all_metas  = metas  + extra_metas

        rag.add_documents(all_docs, all_ids, all_metas)
        logger.info(f'[KB] Ingested {len(all_docs)} documents into ChromaDB.')

    except Exception as e:
        logger.error(f'[KB] Initialization failed: {e}')
