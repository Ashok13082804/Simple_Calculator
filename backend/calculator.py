"""
Core Math Engine — Handles ALL calculator modes
SymPy (symbolic) + NumPy/SciPy (numerical)
"""

import math
import cmath
import numpy as np
from scipy import stats as scipy_stats
from scipy.integrate import quad
import sympy as sp
from sympy import (
    symbols, solve, simplify, expand, factor, diff, integrate,
    Matrix, latex, sympify, pi, E, I, oo,
    sin, cos, tan, asin, acos, atan, sinh, cosh, tanh,
    log, exp, sqrt, factorial, gcd, lcm, limit, series,
    Symbol, ceiling, floor, Abs, Mod, Rational,
    re as sp_re, im as sp_im
)
from sympy.solvers.ode import dsolve
from sympy.abc import x, y, z, t, n


class Calculator:
    def __init__(self):
        self.x = symbols('x')
        self.y = symbols('y')
        self.z = symbols('z')
        self.t = symbols('t')
        self.n = symbols('n')

        # Safe math namespace for sympify
        self._ns = {
            '__builtins__': {},
            'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan,
            'asin': sp.asin, 'acos': sp.acos, 'atan': sp.atan, 'atan2': sp.atan2,
            'sinh': sp.sinh, 'cosh': sp.cosh, 'tanh': sp.tanh,
            'asinh': sp.asinh, 'acosh': sp.acosh, 'atanh': sp.atanh,
            'log': sp.log, 'ln': sp.log, 'log10': lambda v: sp.log(v, 10),
            'log2': lambda v: sp.log(v, 2),
            'exp': sp.exp, 'sqrt': sp.sqrt, 'cbrt': lambda v: v ** sp.Rational(1, 3),
            'abs': sp.Abs, 'Abs': sp.Abs, 'factorial': sp.factorial,
            'gcd': sp.gcd, 'lcm': sp.lcm, 'floor': sp.floor, 'ceil': sp.ceiling,
            'pi': sp.pi, 'e': sp.E, 'E': sp.E, 'inf': sp.oo, 'oo': sp.oo,
            'x': self.x, 'y': self.y, 'z': self.z, 't': self.t, 'n': self.n,
            'I': sp.I, 'j': sp.I,
            'Rational': sp.Rational, 'mod': sp.Mod,
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _eval(self, expr: str):
        """Safely parse and evaluate a math expression using SymPy"""
        # Normalise common notation
        expr = expr.replace('^', '**').replace('×', '*').replace('÷', '/')
        expr = expr.replace('√', 'sqrt').replace('π', 'pi').replace('∞', 'oo')
        return sympify(expr, locals=self._ns)

    def _fmt(self, n) -> str:
        """Format number for clean display"""
        try:
            f = float(n)
            if abs(f) > 1e14 or (abs(f) < 1e-6 and f != 0):
                return f'{f:.6e}'
            if f == int(f) and abs(f) < 1e12:
                return str(int(f))
            return f'{f:.10g}'
        except Exception:
            return str(n)

    # ── Main Dispatcher ───────────────────────────────────────────────────────

    def calculate(self, expression: str, mode: str = 'basic', options: dict = None) -> dict:
        options = options or {}
        try:
            dispatch = {
                'basic':      self._basic,
                'scientific': self._scientific,
                'symbolic':   self._symbolic,
                'complex':    self._complex_num,
                'percentage': lambda e: self._percentage(e, options),
            }
            fn = dispatch.get(mode, self._basic)
            return fn(expression)
        except (sp.SympifyError, SyntaxError) as e:
            return {'success': False, 'error': f'Invalid expression: {e}'}
        except ZeroDivisionError:
            return {'success': False, 'error': 'Division by zero'}
        except OverflowError:
            return {'success': False, 'error': 'Result too large to compute'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ── Basic Arithmetic ──────────────────────────────────────────────────────

    def _basic(self, expr: str) -> dict:
        sym = self._eval(expr)
        num = float(sym.evalf())
        simp = simplify(sym)
        steps = [
            {'step': 1, 'desc': 'Input expression',  'value': expr},
            {'step': 2, 'desc': 'Evaluated result',  'value': self._fmt(num)},
        ]
        if str(simp) != expr:
            steps.append({'step': 3, 'desc': 'Simplified exact form', 'value': str(simp)})
        return {
            'success': True, 'result': self._fmt(num),
            'exact': str(simp), 'latex': latex(simp),
            'steps': steps, 'type': 'number'
        }

    # ── Scientific ────────────────────────────────────────────────────────────

    def _scientific(self, expr: str) -> dict:
        sym = self._eval(expr)
        evaled = sym.evalf(15)
        try:
            c = complex(evaled)
            display = (f'{self._fmt(c.real)} + {self._fmt(c.imag)}i'
                       if c.imag != 0 else self._fmt(c.real))
        except Exception:
            display = str(evaled)
        steps = [
            {'step': 1, 'desc': 'Expression', 'value': expr},
            {'step': 2, 'desc': 'Symbolic form', 'value': str(sym)},
            {'step': 3, 'desc': 'Numerical result (15 sig. figs)', 'value': display},
        ]
        return {
            'success': True, 'result': display,
            'exact': str(sym), 'latex': latex(sym),
            'steps': steps, 'type': 'scientific'
        }

    # ── Symbolic ─────────────────────────────────────────────────────────────

    def _symbolic(self, expr: str) -> dict:
        sym = self._eval(expr)
        simp = simplify(sym)
        expnd = expand(sym)
        try:
            factored = factor(sym)
        except Exception:
            factored = sym
        deriv = diff(sym, self.x)
        try:
            intgr = integrate(sym, self.x)
            intgr_str = str(intgr) + ' + C'
        except Exception:
            intgr_str = 'Cannot compute'

        steps = [
            {'step': 1, 'desc': 'Original',    'value': str(sym)},
            {'step': 2, 'desc': 'Simplified',  'value': str(simp)},
            {'step': 3, 'desc': 'Expanded',    'value': str(expnd)},
            {'step': 4, 'desc': 'Factored',    'value': str(factored)},
            {'step': 5, 'desc': '∂/∂x (derivative)', 'value': str(deriv)},
            {'step': 6, 'desc': '∫ dx (integral)',    'value': intgr_str},
        ]
        return {
            'success': True, 'result': str(simp),
            'simplified': str(simp), 'expanded': str(expnd),
            'factored': str(factored), 'derivative': str(deriv),
            'integral': intgr_str, 'latex': latex(simp),
            'steps': steps, 'type': 'symbolic'
        }

    # ── Complex Numbers ───────────────────────────────────────────────────────

    def _complex_num(self, expr: str) -> dict:
        sym = self._eval(expr)
        evaled = sym.evalf()
        re_p = float(sp_re(evaled))
        im_p = float(sp_im(evaled))
        mod = math.sqrt(re_p**2 + im_p**2)
        arg = math.atan2(im_p, re_p)
        conj = complex(re_p, -im_p)
        steps = [
            {'step': 1, 'desc': 'Expression',       'value': str(sym)},
            {'step': 2, 'desc': 'Real part Re(z)',   'value': self._fmt(re_p)},
            {'step': 3, 'desc': 'Imaginary Im(z)',   'value': self._fmt(im_p)},
            {'step': 4, 'desc': 'Modulus |z|',       'value': self._fmt(mod)},
            {'step': 5, 'desc': 'Argument arg(z)',   'value': f'{self._fmt(arg)} rad = {self._fmt(math.degrees(arg))}°'},
            {'step': 6, 'desc': 'Conjugate z̄',       'value': f'{self._fmt(re_p)} - {self._fmt(abs(im_p))}i'},
            {'step': 7, 'desc': 'Polar form',        'value': f'{self._fmt(mod)}·e^(i·{self._fmt(arg)})'},
        ]
        return {
            'success': True,
            'result': f'{self._fmt(re_p)} + {self._fmt(im_p)}i',
            'real': self._fmt(re_p), 'imaginary': self._fmt(im_p),
            'modulus': self._fmt(mod), 'argument': self._fmt(arg),
            'argument_deg': self._fmt(math.degrees(arg)),
            'conjugate': f'{self._fmt(re_p)} - {self._fmt(abs(im_p))}i',
            'polar': f'{self._fmt(mod)}∠{self._fmt(math.degrees(arg))}°',
            'latex': latex(evaled), 'steps': steps, 'type': 'complex'
        }

    # ── Percentage ────────────────────────────────────────────────────────────

    def _percentage(self, expr: str, opts: dict) -> dict:
        calc_type = opts.get('type', 'percent_of')
        a = float(opts.get('a', 0))
        b = float(opts.get('b', 100))

        if calc_type == 'percent_of':
            res = (a / 100) * b
            steps = [
                {'step': 1, 'desc': f'{a}% of {b}', 'value': f'({a}/100) × {b} = {self._fmt(res)}'}
            ]
        elif calc_type == 'percent_change':
            res = ((b - a) / a) * 100 if a != 0 else 0
            steps = [
                {'step': 1, 'desc': '% Change formula', 'value': '((new−old)/old)×100'},
                {'step': 2, 'desc': 'Result', 'value': f'{self._fmt(res)}%'}
            ]
        elif calc_type == 'what_percent':
            res = (a / b) * 100 if b != 0 else 0
            steps = [{'step': 1, 'desc': f'{a} is what % of {b}?', 'value': f'{self._fmt(res)}%'}]
        elif calc_type == 'add_percent':
            res = a + (a * b / 100)
            steps = [{'step': 1, 'desc': f'Add {b}% to {a}', 'value': f'{self._fmt(res)}'}]
        elif calc_type == 'remove_percent':
            res = a - (a * b / 100)
            steps = [{'step': 1, 'desc': f'Remove {b}% from {a}', 'value': f'{self._fmt(res)}'}]
        else:
            res = float(self._eval(expr).evalf())
            steps = [{'step': 1, 'desc': 'Result', 'value': self._fmt(res)}]

        return {
            'success': True, 'result': self._fmt(res),
            'steps': steps, 'type': 'percentage'
        }

    # ── Equation Solver ───────────────────────────────────────────────────────

    def solve_equation(self, equation: str, solver_type: str, variables: list) -> dict:
        try:
            var_syms = [symbols(v) for v in (variables or ['x'])[:4]]
            prim = var_syms[0]

            if '=' in equation:
                parts = equation.split('=', 1)
                expr = self._eval(parts[0].strip()) - self._eval(parts[1].strip())
            else:
                expr = self._eval(equation)

            if solver_type == 'system':
                eqs_str = [e.strip() for e in equation.split(';')]
                eqs = []
                for eq_s in eqs_str:
                    if '=' in eq_s:
                        p = eq_s.split('=', 1)
                        eqs.append(self._eval(p[0]) - self._eval(p[1]))
                    else:
                        eqs.append(self._eval(eq_s))
                solutions = solve(eqs, var_syms)
                steps = [
                    {'step': 1, 'desc': 'System of equations', 'value': equation},
                    {'step': 2, 'desc': 'Variables', 'value': str(var_syms)},
                    {'step': 3, 'desc': 'Solutions', 'value': str(solutions)},
                ]
            elif solver_type == 'differential':
                f = sp.Function('f')
                t_sym = symbols('t')
                try:
                    eq_str = equation.replace("y''", "f(t).diff(t,2)") \
                                     .replace("y'",  "f(t).diff(t)") \
                                     .replace("y",   "f(t)")
                    ode = self._eval(eq_str)
                    solutions = dsolve(ode, f(t_sym))
                    steps = [{'step': 1, 'desc': 'ODE Solution', 'value': str(solutions)}]
                except Exception as e2:
                    solutions = f'Could not solve: {e2}'
                    steps = [{'step': 1, 'desc': 'Note', 'value': 'Requires numerical method or initial conditions'}]
            else:
                solutions = solve(expr, prim)
                steps = self._solve_steps(equation, expr, solutions, prim)

            # Format solutions
            if isinstance(solutions, dict):
                sol_list = [f'{k} = {v}' for k, v in solutions.items()]
            elif isinstance(solutions, (list, tuple)):
                sol_list = [str(s) for s in solutions]
            else:
                sol_list = [str(solutions)]

            return {
                'success': True, 'solutions': sol_list,
                'result': ', '.join(sol_list) if sol_list else 'No solution',
                'steps': steps, 'type': 'equation'
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def _solve_steps(self, original, expr, solutions, var) -> list:
        steps = [
            {'step': 1, 'desc': 'Equation', 'value': original},
            {'step': 2, 'desc': 'Rearranged: f(x) = 0', 'value': str(expr) + ' = 0'},
        ]
        try:
            poly = sp.Poly(expr, var)
            deg = poly.degree()
            if deg == 1:
                steps.append({'step': 3, 'desc': 'Linear: isolate variable', 'value': ''})
            elif deg == 2:
                a, b, c = poly.all_coeffs()
                disc = b**2 - 4*a*c
                steps += [
                    {'step': 3, 'desc': 'Quadratic formula: x = (−b ± √Δ) / 2a', 'value': ''},
                    {'step': 4, 'desc': f'a={a}, b={b}, c={c} → Δ = {disc}', 'value': ''},
                ]
            elif deg >= 3:
                steps.append({'step': 3, 'desc': f'Degree-{deg} polynomial — applying numerical roots', 'value': ''})
        except Exception:
            pass
        steps.append({'step': len(steps)+1, 'desc': 'Solutions', 'value': str(solutions)})
        return steps

    # ── Matrix Operations ─────────────────────────────────────────────────────

    def matrix_operation(self, operation: str, matrices: list) -> dict:
        try:
            mats = [Matrix([[self._eval(str(v)) for v in row] for row in m]) for m in matrices]
            steps = [{'step': 1, 'desc': f'Operation: {operation}', 'value': ''}]

            op_map = {
                'add':       lambda: mats[0] + mats[1],
                'subtract':  lambda: mats[0] - mats[1],
                'multiply':  lambda: mats[0] * mats[1],
                'det':       lambda: mats[0].det(),
                'inverse':   lambda: mats[0].inv(),
                'transpose': lambda: mats[0].T,
                'rank':      lambda: mats[0].rank(),
                'trace':     lambda: mats[0].trace(),
                'rref':      lambda: mats[0].rref(),
                'eigenvalues':  lambda: mats[0].eigenvals(),
                'eigenvectors': lambda: mats[0].eigenvects(),
            }

            if operation == 'inverse' and mats[0].det() == 0:
                return {'success': False, 'error': 'Singular matrix — inverse does not exist (det = 0)'}

            fn = op_map.get(operation)
            if not fn:
                return {'success': False, 'error': f'Unknown operation: {operation}'}

            result = fn()
            if operation == 'rref':
                rref_mat, pivots = result
                steps.append({'step': 2, 'desc': 'RREF', 'value': str(rref_mat)})
                steps.append({'step': 3, 'desc': 'Pivot columns', 'value': str(pivots)})
                result_str = str(rref_mat)
                result_latex = latex(rref_mat)
                result_list = rref_mat.tolist()
            elif isinstance(result, Matrix):
                steps.append({'step': 2, 'desc': 'Result', 'value': str(result)})
                result_str = str(result)
                result_latex = latex(result)
                result_list = [[str(v) for v in row] for row in result.tolist()]
            else:
                steps.append({'step': 2, 'desc': 'Result', 'value': str(result)})
                result_str = str(result)
                result_latex = latex(result) if hasattr(result, '_sympy_') else str(result)
                result_list = str(result)

            return {
                'success': True, 'result': result_str,
                'result_list': result_list, 'latex': result_latex,
                'steps': steps, 'type': 'matrix'
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ── Statistical Analysis ──────────────────────────────────────────────────

    def statistical_analysis(self, data: list, operation: str) -> dict:
        try:
            arr = np.array([float(v) for v in data], dtype=np.float64)
            n_pts = len(arr)
            if n_pts == 0:
                return {'success': False, 'error': 'Empty dataset'}

            if operation in ('summary', 'all'):
                mn    = float(np.mean(arr))
                med   = float(np.median(arr))
                mode_r = scipy_stats.mode(arr, keepdims=True)
                mode_v = float(mode_r.mode[0])
                var   = float(np.var(arr, ddof=1)) if n_pts > 1 else 0.0
                std   = float(np.std(arr, ddof=1)) if n_pts > 1 else 0.0
                q1    = float(np.percentile(arr, 25))
                q3    = float(np.percentile(arr, 75))
                skew  = float(scipy_stats.skew(arr))
                kurt  = float(scipy_stats.kurtosis(arr))

                stats_dict = {
                    'n': n_pts, 'mean': round(mn, 6), 'median': round(med, 6),
                    'mode': round(mode_v, 6), 'variance': round(var, 6),
                    'std_dev': round(std, 6), 'min': float(np.min(arr)),
                    'max': float(np.max(arr)), 'range': float(np.ptp(arr)),
                    'sum': float(np.sum(arr)), 'q1': round(q1, 6),
                    'q3': round(q3, 6), 'iqr': round(q3-q1, 6),
                    'skewness': round(skew, 6), 'kurtosis': round(kurt, 6),
                    'cv_percent': round(std/mn*100, 4) if mn != 0 else 0
                }
                steps = [
                    {'step': 1, 'desc': f'Dataset (n={n_pts})', 'value': str(arr.tolist())},
                    {'step': 2, 'desc': 'Mean μ = Σx/n',           'value': self._fmt(mn)},
                    {'step': 3, 'desc': 'Median',                   'value': self._fmt(med)},
                    {'step': 4, 'desc': 'Variance s² = Σ(x-μ)²/(n-1)', 'value': self._fmt(var)},
                    {'step': 5, 'desc': 'Std Dev σ',                'value': self._fmt(std)},
                    {'step': 6, 'desc': 'Q1, Q3, IQR',              'value': f'{q1:.4f}, {q3:.4f}, {q3-q1:.4f}'},
                    {'step': 7, 'desc': 'Skewness / Kurtosis',      'value': f'{skew:.4f} / {kurt:.4f}'},
                ]
                return {'success': True, 'result': self._fmt(mn), 'statistics': stats_dict, 'steps': steps, 'type': 'statistics'}

            elif operation == 'regression':
                if n_pts < 2:
                    return {'success': False, 'error': 'Need at least 2 data points for regression'}
                xi = np.arange(n_pts, dtype=float)
                slope, intercept, r, p, se = scipy_stats.linregress(xi, arr)
                y_pred = slope * xi + intercept
                residuals = arr - y_pred
                stats_dict = {
                    'slope': round(slope, 6), 'intercept': round(intercept, 6),
                    'r': round(r, 6), 'r_squared': round(r**2, 6),
                    'p_value': round(p, 8), 'std_err': round(se, 6),
                    'equation': f'y = {slope:.4f}x + {intercept:.4f}',
                    'residuals': residuals.tolist(), 'y_predicted': y_pred.tolist()
                }
                steps = [
                    {'step': 1, 'desc': 'Linear Regression: y = mx + b', 'value': ''},
                    {'step': 2, 'desc': 'Slope m',    'value': self._fmt(slope)},
                    {'step': 3, 'desc': 'Intercept b', 'value': self._fmt(intercept)},
                    {'step': 4, 'desc': 'R² (fit)',   'value': self._fmt(r**2)},
                    {'step': 5, 'desc': 'Equation',   'value': stats_dict['equation']},
                ]
                return {'success': True, 'result': stats_dict['equation'], 'statistics': stats_dict, 'steps': steps, 'type': 'regression'}

            elif operation == 'distribution':
                mn, std = float(np.mean(arr)), float(np.std(arr, ddof=1)) if n_pts > 1 else 1
                x_line = np.linspace(mn - 4*std, mn + 4*std, 200)
                y_line = scipy_stats.norm.pdf(x_line, mn, std)
                hist_counts, hist_bins = np.histogram(arr, bins='auto')
                return {
                    'success': True, 'result': f'μ={mn:.4f}, σ={std:.4f}',
                    'statistics': {
                        'mean': mn, 'std': std,
                        'pdf_x': x_line.tolist(), 'pdf_y': y_line.tolist(),
                        'hist_counts': hist_counts.tolist(),
                        'hist_bins': hist_bins.tolist()
                    },
                    'steps': [{'step': 1, 'desc': 'Normal distribution fitted', 'value': f'μ={mn:.4f}, σ={std:.4f}'}],
                    'type': 'distribution'
                }

            elif operation == 'correlation':
                if n_pts % 2 != 0:
                    return {'success': False, 'error': 'Need paired data (even count). x1,x2,...,y1,y2,...'}
                half = n_pts // 2
                x_d, y_d = arr[:half], arr[half:]
                r, p = scipy_stats.pearsonr(x_d, y_d)
                return {
                    'success': True, 'result': self._fmt(r),
                    'statistics': {'pearson_r': round(r, 6), 'p_value': round(p, 8), 'n_pairs': half},
                    'steps': [
                        {'step': 1, 'desc': 'Pearson Correlation r', 'value': self._fmt(r)},
                        {'step': 2, 'desc': 'p-value', 'value': self._fmt(p)},
                        {'step': 3, 'desc': 'Interpretation', 'value': (
                            'Strong positive' if r > 0.7 else
                            'Moderate positive' if r > 0.4 else
                            'Weak positive' if r > 0 else
                            'Weak negative' if r > -0.4 else
                            'Moderate negative' if r > -0.7 else 'Strong negative'
                        )},
                    ],
                    'type': 'correlation'
                }

            return {'success': False, 'error': f'Unknown operation: {operation}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ── Financial Calculator ──────────────────────────────────────────────────

    def financial_calculate(self, calc_type: str, params: dict) -> dict:
        try:
            steps, data = [], {}

            if calc_type == 'emi':
                P = float(params.get('principal', 0))
                r = float(params.get('annual_rate', 0)) / 100 / 12
                n = int(params.get('months', 12))
                emi = P * r * (1+r)**n / ((1+r)**n - 1) if r else P / n
                total, interest = emi * n, emi * n - P
                schedule = []
                bal = P
                for i in range(1, n+1):
                    int_pay = bal * r if r else 0
                    prin_pay = emi - int_pay
                    bal -= prin_pay
                    schedule.append({'month': i, 'emi': round(emi,2),
                                     'interest': round(int_pay,2), 'principal': round(prin_pay,2),
                                     'balance': round(max(bal,0),2)})
                data = {'emi': round(emi,2), 'total': round(total,2),
                        'interest': round(interest,2), 'principal': P,
                        'months': n, 'schedule': schedule[:12]}
                steps = [
                    {'step': 1, 'desc': 'EMI = P·r·(1+r)ⁿ / ((1+r)ⁿ−1)', 'value': ''},
                    {'step': 2, 'desc': f'P={P:,.0f}, r={r*100:.4f}%/mo, n={n} months', 'value': ''},
                    {'step': 3, 'desc': 'Monthly EMI',   'value': f'{emi:,.2f}'},
                    {'step': 4, 'desc': 'Total Payment', 'value': f'{total:,.2f}'},
                    {'step': 5, 'desc': 'Total Interest','value': f'{interest:,.2f}'},
                ]

            elif calc_type == 'compound_interest':
                P = float(params.get('principal', 0))
                r = float(params.get('rate', 0)) / 100
                n = float(params.get('compound_freq', 12))
                t = float(params.get('years', 1))
                A = P * (1 + r/n) ** (n*t)
                interest = A - P
                # Yearly growth table
                growth = [{'year': i, 'amount': round(P*(1+r/n)**(n*i), 2)} for i in range(int(t)+1)]
                data = {'final_amount': round(A,2), 'interest': round(interest,2),
                        'principal': P, 'growth': growth}
                steps = [
                    {'step': 1, 'desc': 'A = P(1+r/n)^(n·t)', 'value': ''},
                    {'step': 2, 'desc': f'P={P}, r={r*100}%, n={n}/yr, t={t}yr', 'value': ''},
                    {'step': 3, 'desc': 'Amount A', 'value': f'{A:,.2f}'},
                    {'step': 4, 'desc': 'CI = A − P', 'value': f'{interest:,.2f}'},
                ]

            elif calc_type == 'simple_interest':
                P = float(params.get('principal', 0))
                r = float(params.get('rate', 0)) / 100
                t = float(params.get('years', 1))
                si = P * r * t
                data = {'interest': round(si,2), 'final_amount': round(P+si,2), 'principal': P}
                steps = [
                    {'step': 1, 'desc': 'SI = P·r·t',                  'value': ''},
                    {'step': 2, 'desc': f'{P} × {r*100}% × {t}',       'value': f'{si:,.2f}'},
                    {'step': 3, 'desc': 'Total A = P + SI',             'value': f'{P+si:,.2f}'},
                ]

            elif calc_type == 'investment':
                initial = float(params.get('initial', 0))
                monthly = float(params.get('monthly', 0))
                r = float(params.get('annual_rate', 0)) / 100 / 12
                yrs = float(params.get('years', 1))
                nm = int(yrs * 12)
                if r > 0:
                    fv = initial*(1+r)**nm + monthly*((1+r)**nm - 1)/r
                else:
                    fv = initial + monthly*nm
                invested = initial + monthly*nm
                yearly = []
                for yr in range(1, int(yrs)+1):
                    nm_t = yr*12
                    fv_t = initial*(1+r)**nm_t + monthly*((1+r)**nm_t-1)/r if r else initial+monthly*nm_t
                    yearly.append({'year': yr, 'value': round(fv_t,2)})
                data = {'future_value': round(fv,2), 'total_invested': round(invested,2),
                        'returns': round(fv-invested,2), 'yearly': yearly}
                steps = [
                    {'step': 1, 'desc': 'FV of lump sum + SIP', 'value': ''},
                    {'step': 2, 'desc': 'Total Invested',        'value': f'{invested:,.2f}'},
                    {'step': 3, 'desc': 'Future Value',          'value': f'{fv:,.2f}'},
                    {'step': 4, 'desc': 'Total Returns',         'value': f'{fv-invested:,.2f}'},
                ]

            elif calc_type == 'inflation':
                val = float(params.get('value', 0))
                rate = float(params.get('rate', 0)) / 100
                yrs = float(params.get('years', 1))
                fv = val * (1+rate)**yrs
                data = {'future_value': round(fv,2), 'original': val,
                        'rate': rate*100, 'years': yrs, 'loss_of_purchasing_power': round(fv-val,2)}
                steps = [
                    {'step': 1, 'desc': 'FV = PV × (1+r)^t', 'value': ''},
                    {'step': 2, 'desc': 'Inflation-adjusted value', 'value': f'{fv:,.2f}'},
                ]

            elif calc_type == 'profit_loss':
                cost = float(params.get('cost', 0))
                sell = float(params.get('selling', 0))
                pnl  = sell - cost
                pct  = (pnl/cost)*100 if cost else 0
                data = {'profit_loss': round(pnl,2), 'percentage': round(pct,2),
                        'label': 'Profit' if pnl >= 0 else 'Loss'}
                steps = [
                    {'step': 1, 'desc': 'P/L = SP − CP', 'value': f'{pnl:,.2f}'},
                    {'step': 2, 'desc': '% = (P/L / CP)×100', 'value': f'{pct:.2f}%'},
                ]

            elif calc_type == 'tax':
                income = float(params.get('income', 0))
                rate   = float(params.get('tax_rate', 30)) / 100
                deduct = float(params.get('deductions', 0))
                taxable = max(0, income - deduct)
                tax = taxable * rate
                data = {'tax': round(tax,2), 'taxable_income': round(taxable,2),
                        'net_income': round(income-tax,2)}
                steps = [
                    {'step': 1, 'desc': 'Taxable = Income − Deductions', 'value': f'{taxable:,.2f}'},
                    {'step': 2, 'desc': f'Tax = {rate*100}% of {taxable:,.2f}', 'value': f'{tax:,.2f}'},
                    {'step': 3, 'desc': 'Net Income', 'value': f'{income-tax:,.2f}'},
                ]

            else:
                return {'success': False, 'error': f'Unknown type: {calc_type}'}

            return {
                'success': True,
                'result': str(list(data.values())[0]) if data else '0',
                'data': data, 'steps': steps, 'type': 'financial'
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ── Unit Conversion ───────────────────────────────────────────────────────

    UNITS = {
        'length': {
            'nm':1e-9,'μm':1e-6,'mm':0.001,'cm':0.01,'m':1,'km':1000,
            'in':0.0254,'ft':0.3048,'yd':0.9144,'mi':1609.344,
            'AU':1.496e11,'ly':9.461e15
        },
        'weight': {
            'μg':1e-9,'mg':1e-6,'g':0.001,'kg':1,'t':1000,
            'oz':0.0283495,'lb':0.453592,'st':6.35029,'ton_us':907.185
        },
        'area': {
            'mm2':1e-6,'cm2':1e-4,'m2':1,'km2':1e6,
            'in2':6.4516e-4,'ft2':0.092903,'yd2':0.836127,
            'acre':4046.86,'ha':10000,'mi2':2.59e6
        },
        'volume': {
            'ml':1e-6,'cl':1e-5,'dl':1e-4,'l':0.001,'m3':1,
            'in3':1.6387e-5,'ft3':0.028317,'fl_oz':2.957e-5,
            'cup':2.366e-4,'pint':4.732e-4,'quart':9.464e-4,'gallon':0.003785
        },
        'speed': {
            'mps':1,'kph':0.277778,'mph':0.44704,'fps':0.3048,
            'knot':0.514444,'mach':343
        },
        'pressure': {
            'Pa':1,'kPa':1000,'MPa':1e6,'GPa':1e9,'bar':1e5,'mbar':100,
            'psi':6894.76,'atm':101325,'mmHg':133.322,'torr':133.322
        },
        'energy': {
            'J':1,'kJ':1000,'MJ':1e6,'cal':4.184,'kcal':4184,
            'Wh':3600,'kWh':3.6e6,'MWh':3.6e9,'BTU':1055.06,'eV':1.602e-19
        },
        'time': {
            'ns':1e-9,'μs':1e-6,'ms':0.001,'s':1,'min':60,
            'hr':3600,'day':86400,'week':604800,'month':2.628e6,'year':3.156e7
        },
        'data': {
            'bit':1,'byte':8,'KB':8192,'MB':8388608,
            'GB':8589934592,'TB':8796093022208,
            'Kbit':1024,'Mbit':1048576,'Gbit':1073741824
        },
        'power': {
            'W':1,'kW':1000,'MW':1e6,'GW':1e9,
            'hp':745.7,'BTUhr':0.29307,'cal_s':4.184
        },
        'frequency': {
            'Hz':1,'kHz':1000,'MHz':1e6,'GHz':1e9,'THz':1e12,'rpm':1/60
        },
    }

    def unit_convert(self, value: float, from_unit: str, to_unit: str, category: str = '') -> dict:
        # Temperature special case
        if category == 'temperature' or from_unit in ('C','F','K','R'):
            res = self._temp_convert(value, from_unit, to_unit)
            return {
                'success': True, 'result': self._fmt(res),
                'from': f'{value} °{from_unit}', 'to': f'{res:.4f} °{to_unit}',
                'category': 'temperature',
                'steps': [{'step': 1, 'desc': f'{from_unit} → {to_unit}',
                           'value': f'{value} {from_unit} = {res:.4f} {to_unit}'}],
                'type': 'unit_conversion'
            }

        # Find table
        table = self.UNITS.get(category) if category in self.UNITS else None
        if not table:
            for cat, tbl in self.UNITS.items():
                if from_unit in tbl:
                    table, category = tbl, cat
                    break

        if not table:
            return {'success': False, 'error': f'Category not found for unit "{from_unit}"'}
        if from_unit not in table:
            return {'success': False, 'error': f'Unit "{from_unit}" not found'}
        if to_unit not in table:
            return {'success': False, 'error': f'Unit "{to_unit}" not found'}

        base = value * table[from_unit]
        result = base / table[to_unit]
        return {
            'success': True, 'result': self._fmt(result),
            'from': f'{value} {from_unit}', 'to': f'{result:.6g} {to_unit}',
            'category': category,
            'steps': [
                {'step': 1, 'desc': f'→ base: {value} × {table[from_unit]}', 'value': self._fmt(base)},
                {'step': 2, 'desc': f'→ {to_unit}: ÷ {table[to_unit]}', 'value': self._fmt(result)},
            ],
            'type': 'unit_conversion'
        }

    def _temp_convert(self, v: float, frm: str, to: str) -> float:
        to_c = {'C': v, 'F': (v-32)*5/9, 'K': v-273.15, 'R': (v-491.67)*5/9}
        from_c = {'C': lambda c: c, 'F': lambda c: c*9/5+32,
                  'K': lambda c: c+273.15, 'R': lambda c: (c+273.15)*9/5}
        c = to_c.get(frm, v)
        return from_c.get(to, lambda c: c)(c)

    # ── Graph Data ────────────────────────────────────────────────────────────

    def generate_graph_data(self, functions: list, x_range: list, graph_type: str = '2d') -> dict:
        try:
            traces = []
            if graph_type == '2d':
                x_min, x_max = float(x_range[0]), float(x_range[1])
                xs = np.linspace(x_min, x_max, 600)
                for fn_str in functions[:6]:
                    try:
                        sym = self._eval(str(fn_str))
                        fn = sp.lambdify(self.x, sym, modules=['numpy'])
                        with np.errstate(divide='ignore', invalid='ignore'):
                            ys = fn(xs)
                            ys = np.where(np.isfinite(ys), ys, None)
                        traces.append({
                            'x': xs.tolist(),
                            'y': [None if (v is None or (isinstance(v, float) and math.isnan(v))) else float(v) for v in ys],
                            'name': fn_str, 'type': 'scatter', 'mode': 'lines'
                        })
                    except Exception as e:
                        traces.append({'name': fn_str, 'error': str(e)})

            elif graph_type == '3d':
                x_min, x_max = float(x_range[0]), float(x_range[1])
                xs = np.linspace(x_min, x_max, 60)
                ys_arr = np.linspace(x_min, x_max, 60)
                X, Y = np.meshgrid(xs, ys_arr)
                for fn_str in functions[:2]:
                    try:
                        sym = self._eval(str(fn_str))
                        fn = sp.lambdify([self.x, self.y], sym, modules=['numpy'])
                        Z = fn(X, Y)
                        Z = np.where(np.isfinite(Z), Z, 0)
                        traces.append({
                            'x': xs.tolist(), 'y': ys_arr.tolist(),
                            'z': Z.tolist(), 'name': fn_str, 'type': 'surface'
                        })
                    except Exception as e:
                        traces.append({'name': fn_str, 'error': str(e)})

            elif graph_type == 'polar':
                theta = np.linspace(0, 2*math.pi, 600)
                for fn_str in functions[:4]:
                    try:
                        sym = self._eval(fn_str.replace('theta', 't'))
                        fn = sp.lambdify(self.t, sym, modules=['numpy'])
                        r = fn(theta)
                        r = np.where(np.isfinite(r), r, 0)
                        traces.append({
                            'x': (r*np.cos(theta)).tolist(),
                            'y': (r*np.sin(theta)).tolist(),
                            'name': fn_str, 'type': 'scatter', 'mode': 'lines'
                        })
                    except Exception as e:
                        traces.append({'name': fn_str, 'error': str(e)})

            elif graph_type == 'parametric':
                t_min = float(x_range[0]) if len(x_range) > 0 else 0
                t_max = float(x_range[1]) if len(x_range) > 1 else 2*math.pi
                ts = np.linspace(t_min, t_max, 600)
                # functions: ['x_expr', 'y_expr']
                if len(functions) >= 2:
                    try:
                        fx = sp.lambdify(self.t, self._eval(functions[0]), modules=['numpy'])
                        fy = sp.lambdify(self.t, self._eval(functions[1]), modules=['numpy'])
                        xs = fx(ts); ys = fy(ts)
                        traces.append({
                            'x': np.where(np.isfinite(xs), xs, 0).tolist(),
                            'y': np.where(np.isfinite(ys), ys, 0).tolist(),
                            'name': f'({functions[0]}, {functions[1]})',
                            'type': 'scatter', 'mode': 'lines'
                        })
                    except Exception as e:
                        traces.append({'error': str(e)})

            return {'success': True, 'traces': traces, 'type': graph_type, 'x_range': x_range}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ── Base Conversion ───────────────────────────────────────────────────────

    def base_convert(self, value: str, from_base: int) -> dict:
        try:
            value = value.strip().upper()
            dec = int(value, from_base)
            result = {
                'decimal':     str(dec),
                'binary':      bin(dec)[2:],
                'octal':       oct(dec)[2:],
                'hexadecimal': hex(dec)[2:].upper(),
                'base32':      self._to_base(dec, 32),
                'base64_num':  self._to_base(dec, 64),
                'original':    value,
                'from_base':   from_base
            }
            steps = [
                {'step': 1, 'desc': f'Input: {value} (base {from_base})', 'value': ''},
                {'step': 2, 'desc': 'Decimal  (10)', 'value': result['decimal']},
                {'step': 3, 'desc': 'Binary    (2)', 'value': result['binary']},
                {'step': 4, 'desc': 'Octal     (8)', 'value': result['octal']},
                {'step': 5, 'desc': 'Hex      (16)', 'value': result['hexadecimal']},
            ]
            return {'success': True, 'result': result['decimal'], 'conversions': result, 'steps': steps, 'type': 'base'}
        except ValueError:
            return {'success': False, 'error': f'Invalid "{value}" for base {from_base}'}

    def _to_base(self, n: int, base: int) -> str:
        if n == 0: return '0'
        digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+/'
        s = ''
        while n:
            s = digits[n % base] + s
            n //= base
        return s
